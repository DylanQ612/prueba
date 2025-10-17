from flask import Flask, request, jsonify, render_template, redirect, url_for, session, flash
from flask_cors import CORS
from datetime import datetime, timedelta
import pyodbc
import traceback
import math
import json
from typing import Dict, List, Tuple, Optional
import logging
from functools import wraps
import hashlib

app = Flask(__name__)
CORS(app)
app.secret_key = 'credito_sistema_secreto_2025'  # Cambiar en producción

# Configuración de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Usuarios predefinidos
USUARIOS = {
    'sergio': {'password': hashlib.sha256('sergio123'.encode()).hexdigest(), 'nombre': 'Sergio Millán', 'role': 'admin'},
    'francis': {'password': hashlib.sha256('francis456'.encode()).hexdigest(), 'nombre': 'Francis Gastelum', 'role': 'analista'},
    'ejecutivo': {'password': hashlib.sha256('ejec789'.encode()).hexdigest(), 'nombre': 'Ejecutivo Crédito', 'role': 'ejecutivo'},
    'admin': {'password': hashlib.sha256('admin2025'.encode()).hexdigest(), 'nombre': 'Administrador', 'role': 'admin'},
    'analista': {'password': hashlib.sha256('analis2025'.encode()).hexdigest(), 'nombre': 'Analista Crédito', 'role': 'analista'}
}

def login_required(f):
    """Decorator para rutas que requieren autenticación"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'usuario' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Configuración de base de datos
conn_str = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=52.167.231.145,51433;"
    "DATABASE=CreditoYCobranza;"
    "UID=credito;"
    "PWD=Cr3d$.23xme"
)

def test_connection():
    """Prueba la conexión a la base de datos"""
    try:
        with pyodbc.connect(conn_str, timeout=10) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            return True
    except Exception as e:
        logger.error(f"Error de conexión a la base de datos: {e}")
        return False

class CreditoAnalyzer:
    """Clase para análisis avanzado de crédito"""
    
    def __init__(self):
        self.score_weights = {
            'score_ponderado': 0.40,
            'facturas_liquidadas': 0.20,
            'monto_liquidado': 0.20,
            'inhabilitacion': 0.15,
            'clasificacion_apvap': 0.05
        }
        
    def calcular_score_avanzado(self, cliente: Dict) -> Dict:
        """Calcula score crediticio avanzado con nuevos factores específicos"""
        try:
            # Datos base
            id_cliente = cliente.get("ID_CLIENTE")
            score_ponderado = to_float(cliente.get("ScorePonderado", 5))
            facturas_liquidadas = to_int(cliente.get("Facturas_Liquidadas", 0))
            tf_liquidadas = to_float(cliente.get("TF_Liquidadas", 0))
            
            # Factores de análisis
            factores = {}
            
            # 1. Score Ponderado (40%) - MENOR es MEJOR
            if score_ponderado <= 2:
                factores['score_ponderado'] = 100  # Excelente
            elif score_ponderado <= 3:
                factores['score_ponderado'] = 85   # Bueno
            elif score_ponderado <= 4:
                factores['score_ponderado'] = 70   # Regular
            elif score_ponderado <= 5:
                factores['score_ponderado'] = 55   # Riesgoso
            else:
                factores['score_ponderado'] = 25   # Muy malo
                
            # 2. Número de facturas liquidadas (20%) - MÁS es MEJOR
            if facturas_liquidadas >= 10:
                factores['facturas_liquidadas'] = 100
            elif facturas_liquidadas >= 7:
                factores['facturas_liquidadas'] = 85
            elif facturas_liquidadas >= 5:
                factores['facturas_liquidadas'] = 70
            elif facturas_liquidadas >= 3:
                factores['facturas_liquidadas'] = 55
            elif facturas_liquidadas >= 2:
                factores['facturas_liquidadas'] = 40
            elif facturas_liquidadas >= 1:
                factores['facturas_liquidadas'] = 25
            else:
                factores['facturas_liquidadas'] = 10
                
            # 3. Monto liquidado (20%) - MÁS es MEJOR
            if tf_liquidadas >= 90000:
                factores['monto_liquidado'] = 100  # Nivel más alto
            elif tf_liquidadas >= 50000:
                factores['monto_liquidado'] = 85   # Segundo nivel más alto
            elif tf_liquidadas >= 25000:
                factores['monto_liquidado'] = 70
            elif tf_liquidadas >= 15000:
                factores['monto_liquidado'] = 55
            elif tf_liquidadas >= 10000:
                factores['monto_liquidado'] = 40
            elif tf_liquidadas >= 5000:
                factores['monto_liquidado'] = 25
            elif tf_liquidadas >= 1000:
                factores['monto_liquidado'] = 15
            else:
                factores['monto_liquidado'] = 10
                
            # 4. Verificar inhabilitación (15%)
            factores['inhabilitacion'] = self._verificar_inhabilitacion(id_cliente)
            
            # 5. Clasificación AP/VAP (5%)
            factores['clasificacion_apvap'] = self._evaluar_clasificacion_apvap(id_cliente)
            
            # Cálculo del score final
            score_final = sum(factores[k] * self.score_weights[k] for k in factores)
            
            # Clasificación del riesgo
            if score_final >= 85:
                clasificacion = "Excelente"
                color = "success"
                emoji = "😊"
            elif score_final >= 70:
                clasificacion = "Bueno"
                color = "primary"
                emoji = "🙂"
            elif score_final >= 55:
                clasificacion = "Regular"
                color = "warning"
                emoji = "😐"
            elif score_final >= 40:
                clasificacion = "Riesgoso"
                color = "danger"
                emoji = "⚠️"
            else:
                clasificacion = "Muy Riesgoso"
                color = "danger"
                emoji = "🚨"
                
            return {
                'score_final': round(score_final, 1),
                'clasificacion': clasificacion,
                'color': color,
                'emoji': emoji,
                'factores': factores,
                'recomendaciones': self._generar_recomendaciones_nuevas(factores, score_final)
            }
            
        except Exception as e:
            logger.error(f"Error en cálculo de score: {e}")
            return {
                'score_final': 50,
                'clasificacion': "Error",
                'color': "secondary",
                'emoji': "❓",
                'factores': {},
                'recomendaciones': []
            }
    
    def _generar_recomendaciones(self, factores: Dict, score_final: float) -> List[str]:
        """Genera recomendaciones basadas en los factores de riesgo"""
        recomendaciones = []
        
        if factores.get('historial_pagos', 0) < 60:
            recomendaciones.append("Mejorar historial de pagos - considerar seguimiento más cercano")
            
        if factores.get('utilizacion_credito', 0) < 50:
            recomendaciones.append("Alta utilización de crédito - evaluar reducción de límite")
            
        if factores.get('liquidacion_anticipada', 0) < 60:
            recomendaciones.append("Pocas liquidaciones anticipadas - implementar incentivos")
            
        if factores.get('facturas_activas', 0) < 60:
            recomendaciones.append("Muchas facturas activas - revisar capacidad de pago")
            
        if factores.get('comportamiento_reciente', 0) < 60:
            recomendaciones.append("Comportamiento reciente irregular - activar alertas")
            
        if score_final < 55:
            recomendaciones.append("Score bajo - considerar verificación domiciliaria")
            
        return recomendaciones
    
    def _verificar_inhabilitacion(self, id_cliente: str) -> float:
        """Verifica si el cliente está en la tabla de inhabilitados y aplica penalización"""
        try:
            if not id_cliente:
                return 100  # Sin penalización si no hay ID
                
            query_inhabilitados = """
                SELECT COUNT(*) as existe 
                FROM clientes_inhabilitados 
                WHERE ID_CLIENTE = ?
            """
            
            with pyodbc.connect(conn_str, timeout=10) as conn:
                cursor = conn.cursor()
                cursor.execute(query_inhabilitados, id_cliente)
                result = cursor.fetchone()
                
                if result and result[0] > 0:
                    logger.info(f"Cliente {id_cliente} encontrado en tabla inhabilitados")
                    return 0  # Penalización máxima
                else:
                    return 100  # Sin penalización
                    
        except Exception as e:
            logger.error(f"Error verificando inhabilitación para cliente {id_cliente}: {e}")
            return 100  # En caso de error, no penalizar
    
    def _evaluar_clasificacion_apvap(self, id_cliente: str) -> float:
        """Evalúa las clasificaciones AP/VAP del cliente en Tabla_U6M"""
        try:
            if not id_cliente:
                return 100  # Sin penalización si no hay ID
                
            query_u6m = """
                SELECT AP_VAP_FACTURA_1M, AP_VAP_FACTURA_2M, AP_VAP_FACTURA_3M,
                       AP_VAP_FACTURA_4M, AP_VAP_FACTURA_5M, AP_VAP_FACTURA_6M
                FROM TABLA_U6M 
                WHERE SapIdCliente = ?
            """
            
            with pyodbc.connect(conn_str, timeout=10) as conn:
                cursor = conn.cursor()
                cursor.execute(query_u6m, id_cliente)
                results = cursor.fetchall()
                
                if not results:
                    return 100  # Sin penalización si no hay datos
                
                score_total = 100
                total_registros = 0
                penalizaciones = 0
                
                for row in results:
                    for ap_vap_value in row:
                        if ap_vap_value:
                            total_registros += 1
                            penalizacion = self._calcular_penalizacion_apvap(str(ap_vap_value).upper())
                            if penalizacion > 0:
                                penalizaciones += penalizacion
                
                if total_registros > 0:
                    # Aplicar penalizaciones como promedio
                    penalizacion_promedio = penalizaciones / total_registros
                    score_final = max(0, 100 - penalizacion_promedio)
                    logger.info(f"Cliente {id_cliente}: {total_registros} registros, penalización promedio: {penalizacion_promedio}")
                    return score_final
                
                return 100
                
        except Exception as e:
            logger.error(f"Error evaluando AP/VAP para cliente {id_cliente}: {e}")
            return 100  # En caso de error, no penalizar
    
    def _calcular_penalizacion_apvap(self, clasificacion: str) -> float:
        """Calcula la penalización específica para una clasificación AP/VAP"""
        clasificacion = clasificacion.strip()
        
        # VAP (Vencidas) - Cualquier VAP es malo
        if clasificacion.startswith('VAP'):
            try:
                numero = int(clasificacion[3:]) if len(clasificacion) > 3 and clasificacion[3:].isdigit() else 1
                return min(50 + numero * 2, 80)  # VAP1=52, VAP2=54, etc., máx 80
            except:
                return 50  # Penalización base para VAP sin número
        
        # AP (Al Día con números)
        if clasificacion.startswith('AP'):
            try:
                if clasificacion == 'AP0':
                    return 0  # AP0 es la mejor clasificación
                
                numero = int(clasificacion[2:]) if len(clasificacion) > 2 and clasificacion[2:].isdigit() else 0
                if numero <= 2:
                    return numero * 2  # AP1=2, AP2=4
                elif numero <= 5:
                    return 5 + (numero - 2) * 3  # AP3=8, AP4=11, AP5=14
                elif numero <= 10:
                    return 15 + (numero - 5) * 4  # AP6=19, ..., AP10=35
                else:
                    return min(35 + (numero - 10) * 5, 70)  # AP11+, máx 70
                    
            except:
                return 10  # Penalización base para AP sin número válido
        
        return 0  # Sin penalización para clasificaciones no reconocidas
    
    def _generar_recomendaciones_nuevas(self, factores: Dict, score_final: float) -> List[str]:
        """Genera recomendaciones basadas en los nuevos factores de riesgo"""
        recomendaciones = []
        
        if factores.get('score_ponderado', 0) < 60:
            recomendaciones.append("Score ponderado alto - mejorar historial de pagos")
            
        if factores.get('facturas_liquidadas', 0) < 60:
            recomendaciones.append("Pocas facturas liquidadas - incrementar actividad crediticia")
            
        if factores.get('monto_liquidado', 0) < 60:
            recomendaciones.append("Monto liquidado bajo - evaluar capacidad financiera")
            
        if factores.get('inhabilitacion', 0) < 50:
            recomendaciones.append("ALERTA: Cliente en lista de inhabilitados")
            
        if factores.get('clasificacion_apvap', 0) < 70:
            recomendaciones.append("Clasificaciones AP/VAP problemáticas - revisar historial")
            
        if score_final < 55:
            recomendaciones.append("Score general bajo - considerar verificación adicional")
            
        return recomendaciones

    def calcular_limite_credito_avanzado(self, cliente: Dict) -> Dict:
        """Calcula límite de crédito con nuevos factores específicos"""
        try:
            # Datos base con conversión segura
            score_final = to_float(cliente.get("score_final", 50))
            facturas_liquidadas = to_int(cliente.get("Facturas_Liquidadas", 0))
            tf_liquidadas = to_float(cliente.get("TF_Liquidadas", 0))
            lc_actual = to_float(cliente.get("LC_Actual", 0))
            lc_utilizado = to_float(cliente.get("LC_Utilizado", 0))
            dias_atraso = to_int(cliente.get("Dias_Atraso", 0))
            clasificacion_cliente = cliente.get("CC_Actual", "").strip()
            
            # Pesos para cálculo de límite
            peso_calificacion = 0.40
            peso_facturas = 0.20
            peso_monto = 0.15
            peso_utilizacion = 0.15
            peso_clasificacion = 0.10
            
            # 1. Factor de calificación calculada (40%)
            factor_calificacion = self._evaluar_calificacion_credito(score_final)
            
            # 2. Factor de facturas liquidadas (20%)
            factor_facturas = self._evaluar_facturas_liquidadas_limite(facturas_liquidadas)
            
            # 3. Factor de monto liquidado (15%)
            factor_monto = self._evaluar_monto_liquidado_limite(tf_liquidadas)
            
            # 4. Factor de utilización de crédito (15%) - DEPENDE DE DÍAS ATRASO
            factor_utilizacion = self._evaluar_utilizacion_credito(lc_actual, lc_utilizado, dias_atraso)
            
            # 5. Factor de clasificación de cliente (10%)
            factor_clasificacion_cliente = self._evaluar_clasificacion_cliente(clasificacion_cliente)
            
            # Cálculo del multiplicador final
            multiplicador = (
                factor_calificacion * peso_calificacion +
                factor_facturas * peso_facturas +
                factor_monto * peso_monto +
                factor_utilizacion * peso_utilizacion +
                factor_clasificacion_cliente * peso_clasificacion
            ) / 100
            
            # Debug logging
            logger.info(f"Cálculo límite para cliente: calificacion={factor_calificacion}, facturas={factor_facturas}, monto={factor_monto}, utilizacion={factor_utilizacion}, clasificacion={factor_clasificacion_cliente}, multiplicador={multiplicador}")
            
            # Determinación del tipo de cambio
            if multiplicador >= 1.5:
                # Aumento máximo - 50% del límite actual
                aumento = lc_actual * 0.5
                nuevo_limite = lc_actual + aumento
                tipo_cambio = 'aumento'
                confianza = 'alta'
                razon = f'Perfil crediticio excepcional (mult: {multiplicador:.2f})'
            elif multiplicador >= 1.2:
                # Aumento significativo - 30% del límite actual
                aumento = lc_actual * 0.3
                nuevo_limite = lc_actual + aumento
                tipo_cambio = 'aumento'
                confianza = 'alta'
                razon = f'Excelente perfil crediticio (mult: {multiplicador:.2f})'
            elif multiplicador >= 1.0:
                # Aumento moderado - 15% del límite actual
                aumento = lc_actual * 0.15
                nuevo_limite = lc_actual + aumento
                tipo_cambio = 'aumento'
                confianza = 'media'
                razon = f'Buen perfil crediticio (mult: {multiplicador:.2f})'
            elif multiplicador >= 0.8:
                # Aumento leve - 10% del límite actual
                aumento = lc_actual * 0.1
                nuevo_limite = lc_actual + aumento
                tipo_cambio = 'aumento'
                confianza = 'media'
                razon = f'Perfil crediticio aceptable (mult: {multiplicador:.2f})'
            elif multiplicador >= 0.65:
                # Aumento mínimo - 5% del límite actual
                aumento = lc_actual * 0.05
                nuevo_limite = lc_actual + aumento
                tipo_cambio = 'aumento'
                confianza = 'baja'
                razon = f'Perfil con potencial (mult: {multiplicador:.2f})'
            elif multiplicador >= 0.6:
                # Mantener límite actual
                nuevo_limite = lc_actual
                tipo_cambio = 'no_aplica'
                confianza = 'media'
                razon = f'Perfil regular - mantener límite (mult: {multiplicador:.2f})'
            elif multiplicador >= 0.5:
                # Reducción leve
                reduccion = lc_actual * (0.7 - multiplicador) * 0.3
                nuevo_limite = max(lc_actual - reduccion, lc_actual * 0.8)
                tipo_cambio = 'reduccion'
                confianza = 'media'
                razon = f'Perfil con riesgo - reducción leve (mult: {multiplicador:.2f})'
            else:
                # Reducción significativa solo para casos muy malos
                reduccion = lc_actual * (0.5 - multiplicador) * 0.4
                nuevo_limite = max(lc_actual - reduccion, tf_liquidadas * 0.1)
                tipo_cambio = 'reduccion'
                confianza = 'alta'
                razon = f'Perfil muy riesgoso - reducir límite (mult: {multiplicador:.2f})'
                
            return {
                'nuevo_limite': round(nuevo_limite, 2),
                'tipo_cambio': tipo_cambio,
                'razon': razon,
                'confianza': confianza,
                'factores': {
                    'calificacion': factor_calificacion,
                    'facturas': factor_facturas,
                    'monto': factor_monto,
                    'utilizacion': factor_utilizacion,
                    'clasificacion_cliente': factor_clasificacion_cliente,
                    'multiplicador': multiplicador
                }
            }
            
        except Exception as e:
            logger.error(f"Error en cálculo de límite: {e}")
            return {
                'nuevo_limite': lc_actual if 'lc_actual' in locals() else 0,
                'tipo_cambio': 'error',
                'razon': f'Error en cálculo: {e}',
                'confianza': 'baja'
            }
    
    def _evaluar_calificacion_credito(self, score_final: float) -> float:
        """Evalúa la calificación crediticia calculada"""
        if score_final >= 85:
            return 100  # Excelente
        elif score_final >= 70:
            return 85   # Bueno
        elif score_final >= 55:
            return 70   # Regular
        elif score_final >= 40:
            return 50   # Riesgoso
        else:
            return 25   # Muy riesgoso
    
    def _evaluar_facturas_liquidadas_limite(self, facturas: int) -> float:
        """Evalúa facturas liquidadas para límite de crédito"""
        if facturas >= 10:
            return 100
        elif facturas >= 7:
            return 90
        elif facturas >= 5:
            return 80
        elif facturas >= 3:
            return 70
        elif facturas >= 2:
            return 65
        elif facturas >= 1:
            return 60  # 1 factura liquidada es decent
        else:
            return 40   # Sin facturas liquidadas
    
    def _evaluar_monto_liquidado_limite(self, monto: float) -> float:
        """Evalúa monto liquidado para límite de crédito"""
        if monto >= 90000:
            return 100
        elif monto >= 50000:
            return 90
        elif monto >= 25000:
            return 80
        elif monto >= 15000:
            return 70
        elif monto >= 10000:
            return 65  # 9442 entraría aquí con 65 puntos 
        elif monto >= 5000:
            return 55
        elif monto >= 1000:
            return 45
        else:
            return 30
    
    def _evaluar_utilizacion_credito(self, lc_actual: float, lc_utilizado: float, dias_atraso: int) -> float:
        """Evalúa utilización de crédito considerando días de atraso"""
        if lc_actual <= 0:
            return 50  # Sin crédito disponible
        
        utilizacion_pct = lc_utilizado / lc_actual
        
        # Si no tiene días de atraso (al día)
        if dias_atraso == 0:
            # Alto uso de crédito es BUENO cuando está al día
            if utilizacion_pct >= 0.8:
                return 100  # Excelente uso del crédito
            elif utilizacion_pct >= 0.6:
                return 85
            elif utilizacion_pct >= 0.4:
                return 70
            elif utilizacion_pct >= 0.2:
                return 55
            else:
                return 40   # Poco uso del crédito
        else:
            # Con días de atraso, alto uso es MALO
            penalizacion_atraso = min(dias_atraso / 30, 5)  # Máx 5x penalización
            
            if utilizacion_pct >= 0.8:
                return max(20 - (penalizacion_atraso * 10), 5)  # Muy malo con atraso
            elif utilizacion_pct >= 0.6:
                return max(40 - (penalizacion_atraso * 8), 10)
            elif utilizacion_pct >= 0.4:
                return max(60 - (penalizacion_atraso * 6), 15)
            elif utilizacion_pct >= 0.2:
                return max(75 - (penalizacion_atraso * 4), 20)
            else:
                return max(85 - (penalizacion_atraso * 2), 25)  # Poco uso es mejor con atraso
    
    def _evaluar_clasificacion_cliente(self, clasificacion: str) -> float:
        """Evalúa la clasificación del cliente"""
        clasificacion_upper = clasificacion.upper()
        
        if 'DISTINGUIDO' in clasificacion_upper:
            return 100  # Mejor clasificación
        elif 'PREFERENTE' in clasificacion_upper:
            return 85
        elif 'ESENCIAL' in clasificacion_upper:
            return 70
        elif 'NO POTENCIAL' in clasificacion_upper:
            return 40
        elif 'NUEVO' in clasificacion_upper:
            return 55   # Nuevo cliente tiene potencial
        else:
            return 50   # Clasificación desconocida
    
    def evaluar_verificacion_domiciliaria(self, cliente: Dict) -> Dict:
        """Evaluación simplificada de verificación domiciliaria con condiciones especiales"""
        try:
            # Obtener datos necesarios
            score_final = to_float(cliente.get("score_final", 50))
            id_cliente = cliente.get("ID_CLIENTE")
            fecha_ultima_compra = cliente.get("FechaUltimaCompra")
            
            # CONDICIÓN PRIORITARIA: Más de 1 año sin compras = NECESARIA
            if fecha_ultima_compra:
                try:
                    if isinstance(fecha_ultima_compra, str):
                        fecha_ultima_dt = datetime.strptime(fecha_ultima_compra[:10], "%Y-%m-%d")
                    else:
                        fecha_ultima_dt = fecha_ultima_compra
                    
                    dias_sin_compra = (datetime.now() - fecha_ultima_dt).days
                    
                    if dias_sin_compra > 365:  # Más de 1 año
                        return {
                            'resultado': "🚨 NECESARIA",
                            'color': "danger",
                            'prioridad': "alta",
                            'puntaje': 100,
                            'criterios': {
                                'tiempo_sin_compras': {
                                    'score': dias_sin_compra,
                                    'descripcion': f'Sin compras hace {dias_sin_compra} días (>1 año)'
                                }
                            },
                            'recomendaciones': [
                                f"Cliente inactivo - sin compras hace {dias_sin_compra} días",
                                "PRIORIDAD ALTA - Verificación obligatoria inmediata",
                                "Confirmar continuidad del negocio"
                            ]
                        }
                except:
                    pass  # Si hay error en fecha, continuar con lógica normal
            
            # CONDICIÓN ESPECIAL: Todos AP0 = NO NECESARIA
            todos_ap0 = self._verificar_todos_ap0(id_cliente)
            if todos_ap0:
                return {
                    'resultado': "✅ NO NECESARIA",
                    'color': "success",
                    'prioridad': "ninguna",
                    'puntaje': 0,
                    'criterios': {
                        'clasificacion_ap0': {
                            'score': 0,
                            'descripcion': 'Todas las facturas en clasificación AP0 (excelente)'
                        }
                    },
                    'recomendaciones': [
                        "Cliente con clasificación AP0 en todas sus facturas",
                        "Excelente comportamiento crediticio - no requiere verificación",
                        "Continuar monitoreo regular"
                    ]
                }
            
            # LÓGICA NORMAL basada en calificación
            if score_final < 50:
                # Calificación baja - NECESARIA
                resultado = "🚨 NECESARIA"
                color = "danger"
                prioridad = "alta"
                recomendaciones = [
                    "Calificación crediticia baja - verificación obligatoria",
                    "Programar verificación inmediata",
                    "Revisar capacidad de pago actual"
                ]
            elif score_final < 75:
                # Calificación media - RECOMENDADA
                resultado = "⚠️ RECOMENDADA"
                color = "warning"
                prioridad = "media"
                recomendaciones = [
                    "Calificación crediticia regular - verificación recomendada",
                    "Considerar verificación en próximas 2-4 semanas",
                    "Monitorear comportamiento crediticio"
                ]
            else:
                # Calificación alta - NO NECESARIA
                resultado = "✅ NO NECESARIA"
                color = "success"
                prioridad = "ninguna"
                recomendaciones = [
                    "Excelente calificación crediticia",
                    "Cliente con buen comportamiento - no requiere verificación",
                    "Continuar monitoreo regular"
                ]
            
            # Información adicional para contexto
            criterios = {
                'calificacion_base': {
                    'score': score_final,
                    'descripción': f'Calificación crediticia: {score_final}%'
                }
            }
            
            return {
                'resultado': resultado,
                'color': color,
                'prioridad': prioridad,
                'puntaje': round(100 - score_final, 2),
                'criterios': criterios,
                'recomendaciones': recomendaciones
            }
            
        except Exception as e:
            logger.error(f"Error en evaluación de verificación: {e}")
            return {
                'resultado': "❓ ERROR",
                'color': "secondary",
                'prioridad': "revisar",
                'puntaje': 0,
                'criterios': {},
                'recomendaciones': ["Error en evaluación - revisar manualmente"]
            }
    
    def _verificar_todos_ap0(self, id_cliente: str) -> bool:
        """Verifica si todas las facturas del cliente tienen AP0 o vacío en el mes más reciente (t)"""
        try:
            if not id_cliente:
                return False
                
            # Solo revisar la columna más reciente (AP_VAP_FACTURA_1M que corresponde a 't')
            query_u6m = """
                SELECT AP_VAP_FACTURA_1M
                FROM TABLA_U6M 
                WHERE SapIdCliente = ?
            """
            
            with pyodbc.connect(conn_str, timeout=10) as conn:
                cursor = conn.cursor()
                cursor.execute(query_u6m, id_cliente)
                results = cursor.fetchall()
                
                if not results:
                    return False  # Sin datos no podemos determinar
                
                # Verificar que TODAS las facturas del mes más reciente sean AP0 o vacías
                todas_ap0_o_vacias = True
                total_facturas = 0
                
                for row in results:
                    ap_vap_value = row[0]  # Solo la primera columna (más reciente)
                    if ap_vap_value is not None:  # Si hay registro
                        valor_str = str(ap_vap_value).strip().upper()
                        total_facturas += 1
                        # Válido solo: AP0 o vacío
                        if valor_str != '' and valor_str != 'AP0':
                            todas_ap0_o_vacias = False
                            break
                
                # Retornar True si hay facturas Y todas son AP0 o vacías en el mes más reciente
                if total_facturas > 0 and todas_ap0_o_vacias:
                    logger.info(f"Cliente {id_cliente}: Todas las {total_facturas} facturas del mes más reciente son AP0 o vacías")
                    return True
                
                return False
                
        except Exception as e:
            logger.error(f"Error verificando AP0 para cliente {id_cliente}: {e}")
            return False
    
    def _generar_recomendaciones_verificacion(self, criterios: Dict, puntaje: int) -> List[str]:
        """Genera recomendaciones para verificación domiciliaria"""
        recomendaciones = []
        
        if criterios.get('tiempo_sin_compras', {}).get('score', 0) >= 15:
            recomendaciones.append("Cliente inactivo - verificar continuidad del negocio")
            
        if criterios.get('limites_credito', {}).get('score', 0) >= 15:
            recomendaciones.append("Límites de crédito consistentemente bajos - evaluar situación financiera")
            
        if criterios.get('score_crediticio', {}).get('score', 0) >= 15:
            recomendaciones.append("Score crediticio deteriorado - verificar estabilidad")
            
        if criterios.get('comportamiento_pago', {}).get('score', 0) >= 10:
            recomendaciones.append("Retrasos en pagos - confirmar capacidad de pago")
            
        if puntaje >= 60:
            recomendaciones.append("ALTA PRIORIDAD - Programar verificación inmediata")
        elif puntaje >= 40:
            recomendaciones.append("Programar verificación en próximas 2 semanas")
        elif puntaje >= 20:
            recomendaciones.append("Considerar verificación en próximo mes")
            
        return recomendaciones

# Instancia del analizador
analyzer = CreditoAnalyzer()

def to_float(value):
    """Conversión segura a float"""
    if value is None:
        return 0.0
    try:
        return float(value)
    except (ValueError, TypeError):
        return 0.0

def to_int(value):
    """Conversión segura a int"""
    if value is None:
        return 0
    try:
        return int(value)
    except (ValueError, TypeError):
        return 0

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Página de login"""
    if request.method == 'POST':
        usuario = request.form.get('usuario')
        password = request.form.get('password')
        
        if usuario and password:
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            
            if usuario in USUARIOS and USUARIOS[usuario]['password'] == password_hash:
                session['usuario'] = usuario
                session['nombre'] = USUARIOS[usuario]['nombre']
                session['role'] = USUARIOS[usuario]['role']
                flash(f'Bienvenido {USUARIOS[usuario]["nombre"]}', 'success')
                return redirect(url_for('index'))
            else:
                flash('Usuario o contraseña incorrectos', 'danger')
        else:
            flash('Por favor complete todos los campos', 'warning')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """Cerrar sesión"""
    session.clear()
    flash('Sesión cerrada correctamente', 'info')
    return redirect(url_for('login'))

@app.route('/')
@login_required
def index():
    """Página principal sin datos"""
    return render_template('index_prueba.html', 
                         tabla_u6m=[], 
                         master_tablos=[], 
                         id_cliente='', 
                         nombre_cliente='',
                         aumento_solicitado='',
                         evaluacion_aumento=None,
                         db_connected=test_connection())

@app.route('/buscar', methods=['POST'])
@login_required
def buscar():
    """Búsqueda de cliente"""
    tabla_u6m = []
    master_tablos = []
    id_cliente = request.form.get('idCliente', '').strip()
    nombre_cliente = request.form.get('nombreCliente', '').strip()
    aumento_solicitado = request.form.get('aumentoSolicitado', '').strip()
    evaluacion_aumento = None
    
    if not id_cliente and not nombre_cliente:
        return render_template('index_prueba.html', 
                             error="Debe proporcionar ID o nombre del cliente",
                             tabla_u6m=[], 
                             master_tablos=[], 
                             id_cliente=id_cliente, 
                             nombre_cliente=nombre_cliente,
                             aumento_solicitado=aumento_solicitado,
                             evaluacion_aumento=evaluacion_aumento,
                             db_connected=test_connection())
    
    try:
        # Queries
        query1 = """
            SELECT SapIdCliente,
                   Folio,
                   Fecha_Compra,
                   AP_VAP_FACTURA_1M AS [Ultimo mes factura (t)],
                   AP_VAP_FACTURA_2M AS [t-1],
                   AP_VAP_FACTURA_3M AS [t-2],
                   AP_VAP_FACTURA_4M AS [t-3],
                   AP_VAP_FACTURA_5M AS [t-4],
                   AP_VAP_FACTURA_6M AS [t-5],
                   Liquidacion_Anticipada
            FROM TABLA_U6M
            WHERE SapIdCliente = ?
            ORDER BY SapIdCliente DESC
        """
        
        query2_id = """
            SELECT 
                mt.ID_CLIENTE,
                R.NOMBRECLIENTE,
                mt.Facturas_Liquidadas,
                mt.Facturas_Activas,
                mt.TF_Liquidadas,
                mt.MesesAntiguedad,
                mt.Num_Fact_Contado,
                mt.FechaUltimaCompra,
                mt.FechaPrimeraCompra,
                mt.LC_Actual,
                mt.LC_Disponible,
                mt.LC_Utilizado,
                mt.CC_Actual,
                mt.[%LA],
                mt.LC_Enero_2025,
                mt.LC_Febrero_2025,
                mt.LC_Marzo_2025,
                mt.LC_Abril_2025,
                mt.LC_Mayo_2025,
                mt.ScorePonderado,
                mt.Dias_Atraso,
                mt.TotalMoratorioPagado,
                mt.TicketPromedio,
                'AP ejemplo' as peor_apvap
            FROM MASTER_TABLOS mt
            INNER JOIN rpventa r ON r.cliente = mt.ID_CLIENTE
            WHERE mt.ID_CLIENTE = ?
            GROUP BY mt.ID_CLIENTE, R.NOMBRECLIENTE, mt.Facturas_Liquidadas,
                    mt.Facturas_Activas, mt.TF_Liquidadas, mt.MesesAntiguedad,
                    mt.Num_Fact_Contado, mt.FechaUltimaCompra, mt.FechaPrimeraCompra,
                    mt.LC_Actual, mt.LC_Disponible, mt.LC_Utilizado, mt.ScorePonderado,
                    mt.CC_Actual, mt.[%LA], mt.LC_Enero_2025, mt.LC_Febrero_2025,
                    mt.LC_Marzo_2025, mt.LC_Abril_2025, mt.LC_Mayo_2025,
                    mt.Dias_Atraso, mt.TotalMoratorioPagado, mt.TicketPromedio
        """
        
        query2_nombre = """
            SELECT TOP 5 
                mt.ID_CLIENTE,
                R.NOMBRECLIENTE,
                mt.Facturas_Liquidadas,
                mt.Facturas_Activas,
                mt.TF_Liquidadas,
                mt.MesesAntiguedad,
                mt.Num_Fact_Contado,
                mt.FechaUltimaCompra,
                mt.FechaPrimeraCompra,
                mt.CC_Actual,
                mt.[%LA],
                mt.LC_Enero_2025,
                mt.LC_Febrero_2025,
                mt.LC_Marzo_2025,
                mt.LC_Abril_2025,
                mt.LC_Mayo_2025,
                mt.LC_Actual,
                mt.LC_Disponible,
                mt.LC_Utilizado,
                mt.ScorePonderado,
                mt.Dias_Atraso,
                mt.TotalMoratorioPagado,
                mt.TicketPromedio,
                'AP ejemplo' as peor_apvap
            FROM MASTER_TABLOS mt
            INNER JOIN rpventa r ON r.cliente = mt.ID_CLIENTE
            WHERE UPPER(R.NOMBRECLIENTE) LIKE ?
            GROUP BY mt.ID_CLIENTE, R.NOMBRECLIENTE, mt.Facturas_Liquidadas,
                    mt.Facturas_Activas, mt.TF_Liquidadas, mt.MesesAntiguedad,
                    mt.Num_Fact_Contado, mt.FechaUltimaCompra, mt.FechaPrimeraCompra,
                    mt.LC_Actual, mt.LC_Disponible, mt.LC_Utilizado, mt.ScorePonderado,
                    mt.CC_Actual, mt.[%LA], mt.LC_Enero_2025, mt.LC_Febrero_2025,
                    mt.LC_Marzo_2025, mt.LC_Abril_2025, mt.LC_Mayo_2025,
                    mt.Dias_Atraso, mt.TotalMoratorioPagado, mt.TicketPromedio
        """
        
        with pyodbc.connect(conn_str, timeout=30) as conn:
            cursor = conn.cursor()
            
            # TABLA_U6M
            if id_cliente:
                cursor.execute(query1, id_cliente)
                columns = [column[0] for column in cursor.description]
                tabla_u6m = [dict(zip(columns, row)) for row in cursor.fetchall()]
            
            # MASTER_TABLOS
            if id_cliente:
                cursor.execute(query2_id, id_cliente)
            elif nombre_cliente:
                cursor.execute(query2_nombre, f"%{nombre_cliente.upper()}%")
            
            columns2 = [col[0] for col in cursor.description]
            master_tablos = [dict(zip(columns2, row)) for row in cursor.fetchall()]
            
            if master_tablos:
                cliente = master_tablos[0]
                
                # Análisis avanzado de score
                analisis_score = analyzer.calcular_score_avanzado(cliente)
                cliente.update(analisis_score)
                
                # Cálculo avanzado de límite de crédito
                analisis_limite = analyzer.calcular_limite_credito_avanzado(cliente)
                cliente.update(analisis_limite)
                
                # Evaluación avanzada de verificación domiciliaria
                evaluacion_verificacion = analyzer.evaluar_verificacion_domiciliaria(cliente)
                cliente.update(evaluacion_verificacion)
                
                # Evaluación de aumento solicitado si se proporcionó
                if aumento_solicitado:
                    try:
                        aumento_valor = float(aumento_solicitado)
                        evaluacion_aumento = evaluar_aumento_solicitado(cliente, aumento_valor)
                    except ValueError:
                        evaluacion_aumento = {
                            'resultado': '❌ ERROR',
                            'color': 'danger',
                            'confianza': 'error',
                            'puntaje': 0,
                            'criterios': [],
                            'recomendaciones': ['Valor de aumento inválido']
                        }
                        
    except pyodbc.Error as e:
        error_details = f"Error de base de datos: {str(e)}"
        logger.error(error_details)
        return render_template('index_prueba.html', 
                             error=error_details,
                             tabla_u6m=[], 
                             master_tablos=[], 
                             id_cliente=id_cliente, 
                             nombre_cliente=nombre_cliente,
                             aumento_solicitado=aumento_solicitado,
                             evaluacion_aumento=evaluacion_aumento,
                             db_connected=False)
    except Exception as e:
        error_details = f"Error inesperado: {str(e)}"
        logger.error(error_details)
        return render_template('index_prueba.html', 
                             error=error_details,
                             tabla_u6m=[], 
                             master_tablos=[], 
                             id_cliente=id_cliente, 
                             nombre_cliente=nombre_cliente,
                             aumento_solicitado=aumento_solicitado,
                             evaluacion_aumento=evaluacion_aumento,
                             db_connected=False)
    
    return render_template('index_prueba.html',
                         tabla_u6m=tabla_u6m,
                         master_tablos=master_tablos,
                         id_cliente=id_cliente,
                         nombre_cliente=nombre_cliente,
                         aumento_solicitado=aumento_solicitado,
                         evaluacion_aumento=evaluacion_aumento,
                         db_connected=test_connection())

def evaluar_aumento_solicitado(cliente: Dict, aumento_solicitado: float) -> Dict:
    """Evaluación simplificada y permisiva para negociaciones"""
    try:
        lc_actual = to_float(cliente.get("LC_Actual", 0))
        nuevo_limite = to_float(cliente.get("nuevo_limite", lc_actual))
        score_final = to_float(cliente.get("score_final", 50))
        
        lc_solicitado = lc_actual + aumento_solicitado
        
        # Cálculo del porcentaje de aumento solicitado
        porcentaje_solicitado = (aumento_solicitado / lc_actual) * 100 if lc_actual > 0 else 0
        
        # Cálculo del porcentaje que el sistema recomendó
        porcentaje_recomendado = ((nuevo_limite - lc_actual) / lc_actual) * 100 if lc_actual > 0 and nuevo_limite > lc_actual else 0
        
        # Lógica simplificada y más permisiva para negociaciones
        criterios_evaluacion = []
        puntaje_total = 0
        
        # 1. Comparación flexible con límite calculado (60%)
        if porcentaje_solicitado <= porcentaje_recomendado * 1.5:  # Hasta 50% más de lo calculado
            criterios_evaluacion.append({"criterio": "Dentro de rango permisivo", "puntaje": 60, "estado": "✅"})
            puntaje_total += 60
        elif porcentaje_solicitado <= porcentaje_recomendado * 2.0:  # Hasta 100% más de lo calculado
            criterios_evaluacion.append({"criterio": "Aumento elevado pero negociable", "puntaje": 40, "estado": "⚠️"})
            puntaje_total += 40
        elif porcentaje_solicitado <= porcentaje_recomendado * 3.0:  # Hasta 200% más de lo calculado
            criterios_evaluacion.append({"criterio": "Aumento muy alto", "puntaje": 20, "estado": "⚠️"})
            puntaje_total += 20
        else:
            criterios_evaluacion.append({"criterio": "Aumento excesivo", "puntaje": 0, "estado": "❌"})
        
        # 2. Score crediticio básico (40%) - Más permisivo
        if score_final >= 70:
            criterios_evaluacion.append({"criterio": "Score crediticio", "puntaje": 40, "estado": "✅"})
            puntaje_total += 40
        elif score_final >= 55:
            criterios_evaluacion.append({"criterio": "Score crediticio", "puntaje": 30, "estado": "⚠️"})
            puntaje_total += 30
        elif score_final >= 40:
            criterios_evaluacion.append({"criterio": "Score crediticio", "puntaje": 20, "estado": "⚠️"})
            puntaje_total += 20
        else:
            criterios_evaluacion.append({"criterio": "Score crediticio", "puntaje": 10, "estado": "❌"})
            puntaje_total += 10
        
        # Redondear puntaje total a 2 decimales
        puntaje_total = round(puntaje_total, 2)
        
        # Determinación del resultado - MÁS PERMISIVA
        if puntaje_total >= 70:
            resultado = "✅ APROBADO"
            color = "success"
            confianza = "alta"
        elif puntaje_total >= 50:
            resultado = "⚠️ APROBADO CON CONDICIONES"
            color = "warning"
            confianza = "media"
        elif puntaje_total >= 30:
            resultado = "🔍 REQUIERE REVISIÓN"
            color = "info"
            confianza = "baja"
        else:
            resultado = "❌ RECHAZADO"
            color = "danger"
            confianza = "alta"
        
        return {
            'resultado': resultado,
            'color': color,
            'confianza': confianza,
            'puntaje': puntaje_total,
            'criterios': criterios_evaluacion,
            'limite_calculado': nuevo_limite,
            'limite_solicitado': lc_solicitado,
            'porcentaje_solicitado': round(porcentaje_solicitado, 2),
            'porcentaje_recomendado': round(porcentaje_recomendado, 2),
            'recomendaciones': generar_recomendaciones_aumento_simplificadas(puntaje_total, porcentaje_solicitado, porcentaje_recomendado)
        }
        
    except Exception as e:
        logger.error(f"Error en evaluación de aumento: {e}")
        return {
            'resultado': "❓ ERROR EN EVALUACIÓN",
            'color': "secondary",
            'confianza': "error",
            'puntaje': 0,
            'criterios': [],
            'limite_calculado': lc_actual,
            'limite_solicitado': lc_actual,
            'recomendaciones': ["Error en evaluación - revisar manualmente"]
        }

def generar_recomendaciones_aumento_simplificadas(puntaje: float, porcentaje_solicitado: float, porcentaje_recomendado: float) -> List[str]:
    """Genera recomendaciones simplificadas para negociaciones"""
    recomendaciones = []
    
    if puntaje >= 70:
        recomendaciones.append("Aumento aprobado para negociación")
        recomendaciones.append("Cliente tiene buen perfil crediticio")
    elif puntaje >= 50:
        recomendaciones.append("Aumento viable con compromisos adicionales")
        recomendaciones.append("Implementar seguimiento mensual")
    elif puntaje >= 30:
        recomendaciones.append("Considerar aumento menor al solicitado")
        recomendaciones.append("Evaluar garantías adicionales")
    else:
        recomendaciones.append("Aumento no recomendado")
        recomendaciones.append("Revisar criterios en 6 meses")
    
    # Recomendaciones basadas en la diferencia con lo calculado
    if porcentaje_solicitado > porcentaje_recomendado * 2:
        recomendaciones.append("Aumento significativamente mayor al calculado")
        recomendaciones.append("Considerar términos especiales de pago")
    elif porcentaje_solicitado > porcentaje_recomendado * 1.5:
        recomendaciones.append("Aumento moderadamente mayor al calculado")
        recomendaciones.append("Monitoreo adicional recomendado")
    
    return recomendaciones

def generar_recomendaciones_aumento(criterios: List, puntaje: int) -> List[str]:
    """Genera recomendaciones para el aumento solicitado - función legacy"""
    recomendaciones = []
    
    if puntaje >= 80:
        recomendaciones.append("Aumento completamente justificado")
        recomendaciones.append("Cliente cumple con todos los criterios")
    elif puntaje >= 60:
        recomendaciones.append("Aumento viable con seguimiento")
        recomendaciones.append("Implementar monitoreo mensual")
    elif puntaje >= 40:
        recomendaciones.append("Considerar aumento menor")
        recomendaciones.append("Solicitar documentación adicional")
    else:
        recomendaciones.append("Aumento no recomendado")
        recomendaciones.append("Revisar criterios en 6 meses")
    
    # Recomendaciones específicas por criterio
    for criterio in criterios:
        if criterio['estado'] == '❌':
            if criterio['criterio'] == 'Score crediticio':
                recomendaciones.append("Mejorar historial crediticio antes de aumentar")
            elif criterio['criterio'] == 'Comportamiento reciente':
                recomendaciones.append("Regularizar pagos antes de solicitar aumento")
    
    return recomendaciones

@app.route('/api/cliente/<id_cliente>')
@login_required
def api_cliente(id_cliente):
    """API endpoint para obtener información del cliente"""
    try:
        query = """
            SELECT * FROM MASTER_TABLOS WHERE ID_CLIENTE = ?
        """
        
        with pyodbc.connect(conn_str, timeout=30) as conn:
            cursor = conn.cursor()
            cursor.execute(query, id_cliente)
            columns = [col[0] for col in cursor.description]
            result = cursor.fetchone()
            
            if result:
                cliente = dict(zip(columns, result))
                
                # Análisis avanzado
                analisis_score = analyzer.calcular_score_avanzado(cliente)
                analisis_limite = analyzer.calcular_limite_credito_avanzado(cliente)
                evaluacion_verificacion = analyzer.evaluar_verificacion_domiciliaria(cliente)
                
                return jsonify({
                    'cliente': cliente,
                    'analisis_score': analisis_score,
                    'analisis_limite': analisis_limite,
                    'evaluacion_verificacion': evaluacion_verificacion
                })
            else:
                return jsonify({'error': 'Cliente no encontrado'}), 404
                
    except Exception as e:
        logger.error(f"Error en API cliente: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/estadisticas')
@login_required
def api_estadisticas():
    """API endpoint para estadísticas generales"""
    try:
        query = """
            SELECT 
                COUNT(*) as total_clientes,
                AVG(CAST(ScorePonderado AS FLOAT)) as score_promedio,
                SUM(CAST(LC_Actual AS FLOAT)) as limite_total,
                SUM(CAST(LC_Utilizado AS FLOAT)) as utilizado_total,
                COUNT(CASE WHEN Facturas_Activas > 0 THEN 1 END) as clientes_activos
            FROM MASTER_TABLOS
            WHERE ScorePonderado IS NOT NULL AND LC_Actual IS NOT NULL
        """
        
        with pyodbc.connect(conn_str, timeout=30) as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            result = cursor.fetchone()
            
            if result:
                stats = {
                    'total_clientes': result[0] if result[0] else 0,
                    'score_promedio': round(result[1], 2) if result[1] else 0,
                    'limite_total': result[2] if result[2] else 0,
                    'utilizado_total': result[3] if result[3] else 0,
                    'clientes_activos': result[4] if result[4] else 0
                }
                
                return jsonify(stats)
            else:
                return jsonify({'error': 'No se pudieron obtener estadísticas'}), 404
                
    except Exception as e:
        logger.error(f"Error en API estadísticas: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/test-db')
@login_required
def test_db():
    """Endpoint para probar conexión a base de datos"""
    try:
        with pyodbc.connect(conn_str, timeout=10) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT TOP 1 ID_CLIENTE FROM MASTER_TABLOS")
            result = cursor.fetchone()
            if result:
                return jsonify({
                    'status': 'success',
                    'message': 'Conexión exitosa a la base de datos',
                    'sample_client': result[0]
                })
            else:
                return jsonify({
                    'status': 'warning',
                    'message': 'Conexión exitosa pero no hay datos'
                })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error de conexión: {str(e)}'
        }), 500

if __name__ == '__main__':
    print("🚀 Iniciando Sistema de Crédito Avanzado...")
    print("📊 Probando conexión a base de datos...")
    
    if test_connection():
        print("✅ Conexión a base de datos exitosa")
    else:
        print("❌ Error de conexión a base de datos")
        print("⚠️  La aplicación funcionará en modo limitado")
    
    print("🌐 Aplicación disponible en:")
    print("   - http://localhost:5001")
    print("   - http://127.0.0.1:5001")
    print("📚 Endpoints disponibles:")
    print("   - GET  /           - Página principal")
    print("   - POST /buscar     - Búsqueda de cliente")
    print("   - GET  /test-db    - Prueba de conexión DB")
    print("   - GET  /api/cliente/<id> - API cliente")
    print("   - GET  /api/estadisticas - API estadísticas")
    print("🔧 Para detener: Ctrl+C")
    
    app.run(debug=True, use_reloader=False, host='127.0.0.1', port=5001)