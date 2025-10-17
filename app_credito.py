from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from datetime import datetime, timedelta
import pyodbc
import traceback
import math
import json
from typing import Dict, List, Tuple, Optional
import logging

app = Flask(__name__)
CORS(app)

# Configuración de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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
            'historial_pagos': 0.35,
            'antiguedad': 0.20,
            'utilizacion_credito': 0.15,
            'liquidacion_anticipada': 0.15,
            'facturas_activas': 0.10,
            'comportamiento_reciente': 0.05
        }
        
    def calcular_score_avanzado(self, cliente: Dict) -> Dict:
        """Calcula score crediticio avanzado con múltiples factores"""
        try:
            # Datos base
            score_ponderado = float(cliente.get("ScorePonderado", 5))
            antiguedad = int(cliente.get("MesesAntiguedad", 0))
            facturas_liquidadas = int(cliente.get("Facturas_Liquidadas", 0))
            facturas_activas = int(cliente.get("Facturas_Activas", 0))
            tf_liquidadas = float(cliente.get("TF_Liquidadas", 0))
            lc_utilizado = float(cliente.get("LC_Utilizado", 0))
            lc_actual = float(cliente.get("LC_Actual", 0))
            dias_atraso = int(cliente.get("Dias_Atraso", 0))
            pct_la = float(cliente.get("%LA", 0))
            
            # Factores de análisis
            factores = {}
            
            # 1. Historial de pagos (35%)
            if score_ponderado <= 2:
                factores['historial_pagos'] = 95
            elif score_ponderado <= 3:
                factores['historial_pagos'] = 85
            elif score_ponderado <= 4:
                factores['historial_pagos'] = 70
            elif score_ponderado <= 5:
                factores['historial_pagos'] = 55
            else:
                factores['historial_pagos'] = 30
                
            # 2. Antigüedad (20%)
            if antiguedad >= 48:
                factores['antiguedad'] = 90
            elif antiguedad >= 24:
                factores['antiguedad'] = 75
            elif antiguedad >= 12:
                factores['antiguedad'] = 60
            else:
                factores['antiguedad'] = 40
                
            # 3. Utilización de crédito (15%)
            if lc_actual > 0:
                utilizacion = lc_utilizado / lc_actual
                if utilizacion <= 0.3:
                    factores['utilizacion_credito'] = 90
                elif utilizacion <= 0.6:
                    factores['utilizacion_credito'] = 75
                elif utilizacion <= 0.8:
                    factores['utilizacion_credito'] = 60
                else:
                    factores['utilizacion_credito'] = 30
            else:
                factores['utilizacion_credito'] = 50
                
            # 4. Liquidación anticipada (15%)
            if pct_la >= 0.8:
                factores['liquidacion_anticipada'] = 95
            elif pct_la >= 0.6:
                factores['liquidacion_anticipada'] = 85
            elif pct_la >= 0.3:
                factores['liquidacion_anticipada'] = 70
            else:
                factores['liquidacion_anticipada'] = 50
                
            # 5. Facturas activas (10%)
            if facturas_activas <= 1:
                factores['facturas_activas'] = 90
            elif facturas_activas <= 2:
                factores['facturas_activas'] = 75
            elif facturas_activas <= 3:
                factores['facturas_activas'] = 60
            else:
                factores['facturas_activas'] = 40
                
            # 6. Comportamiento reciente (5%)
            if dias_atraso == 0:
                factores['comportamiento_reciente'] = 95
            elif dias_atraso <= 30:
                factores['comportamiento_reciente'] = 75
            elif dias_atraso <= 60:
                factores['comportamiento_reciente'] = 50
            else:
                factores['comportamiento_reciente'] = 20
                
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
                'recomendaciones': self._generar_recomendaciones(factores, score_final)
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
    
    def calcular_limite_credito_avanzado(self, cliente: Dict) -> Dict:
        """Calcula límite de crédito con algoritmo avanzado"""
        try:
            # Datos base con conversión segura
            score_ponderado = to_float(cliente.get("ScorePonderado", 5))
            lc_actual = to_float(cliente.get("LC_Actual", 0))
            tf_liquidadas = to_float(cliente.get("TF_Liquidadas", 0))
            facturas_activas = to_int(cliente.get("Facturas_Activas", 0))
            antiguedad = to_int(cliente.get("MesesAntiguedad", 0))
            pct_la = to_float(cliente.get("%LA", 0))
            lc_disponible = to_float(cliente.get("LC_Disponible", 0))
            
            # Algoritmo mejorado
            if score_ponderado in [5, 6] or tf_liquidadas == 0:
                return {
                    'nuevo_limite': lc_actual,
                    'tipo_cambio': 'no_aplica',
                    'razon': 'Score inadecuado o sin historial de liquidaciones',
                    'confianza': 'alta'
                }
            
            # Factores de ajuste
            factor_score = self._calcular_factor_score(score_ponderado)
            factor_antiguedad = self._calcular_factor_antiguedad(antiguedad)
            factor_comportamiento = self._calcular_factor_comportamiento(pct_la, facturas_activas)
            factor_capacidad = self._calcular_factor_capacidad(tf_liquidadas, lc_actual)
            
            # Cálculo del multiplicador
            multiplicador = factor_score * factor_antiguedad * factor_comportamiento * factor_capacidad
            
            # Límite base mejorado
            limite_base = tf_liquidadas * 0.35
            
            # Ajuste por disponibilidad
            if lc_disponible > 0 and facturas_activas <= 2:
                nuevo_limite = lc_actual + (limite_base * multiplicador)
                tipo_cambio = 'aumento'
                confianza = 'alta' if multiplicador > 1.0 else 'media'
            elif lc_disponible < 0 or score_ponderado >= 7:
                reduccion = lc_actual * (0.2 + (score_ponderado - 5) * 0.05)
                nuevo_limite = max(lc_actual - reduccion, tf_liquidadas * 0.1)
                tipo_cambio = 'reduccion'
                confianza = 'alta'
            else:
                nuevo_limite = lc_actual
                tipo_cambio = 'no_aplica'
                confianza = 'media'
                
            return {
                'nuevo_limite': round(nuevo_limite, 2),
                'tipo_cambio': tipo_cambio,
                'razon': f'Multiplicador: {multiplicador:.2f}',
                'confianza': confianza,
                'factores': {
                    'score': factor_score,
                    'antiguedad': factor_antiguedad,
                    'comportamiento': factor_comportamiento,
                    'capacidad': factor_capacidad
                }
            }
            
        except Exception as e:
            logger.error(f"Error en cálculo de límite: {e}")
            return {
                'nuevo_limite': lc_actual,
                'tipo_cambio': 'error',
                'razon': f'Error en cálculo: {e}',
                'confianza': 'baja'
            }
    
    def _calcular_factor_score(self, score: float) -> float:
        """Factor de ajuste basado en score"""
        if score <= 2:
            return 1.3
        elif score <= 3:
            return 1.15
        elif score <= 4:
            return 1.0
        else:
            return 0.8
    
    def _calcular_factor_antiguedad(self, meses: int) -> float:
        """Factor de ajuste basado en antigüedad"""
        if meses >= 48:
            return 1.2
        elif meses >= 24:
            return 1.1
        elif meses >= 12:
            return 1.0
        else:
            return 0.9
    
    def _calcular_factor_comportamiento(self, pct_la: float, facturas_activas: int) -> float:
        """Factor de ajuste basado en comportamiento"""
        factor_la = 1.0 + (pct_la * 0.2)
        factor_fa = 1.0 - (facturas_activas * 0.05)
        return max(factor_la * factor_fa, 0.8)
    
    def _calcular_factor_capacidad(self, tf_liquidadas: float, lc_actual: float) -> float:
        """Factor de ajuste basado en capacidad demostrada"""
        if lc_actual > 0:
            ratio = tf_liquidadas / lc_actual
            if ratio >= 2.0:
                return 1.3
            elif ratio >= 1.5:
                return 1.2
            elif ratio >= 1.0:
                return 1.1
            else:
                return 1.0
        return 1.0
    
    def evaluar_verificacion_domiciliaria(self, cliente: Dict) -> Dict:
        """Evaluación avanzada de verificación domiciliaria"""
        try:
            criterios = {}
            puntaje_total = 0
            
            # Criterio 1: Tiempo sin compras (30%)
            fecha_ultima = cliente.get("FechaUltimaCompra")
            if fecha_ultima:
                try:
                    if isinstance(fecha_ultima, str):
                        fecha_ultima_dt = datetime.strptime(fecha_ultima[:10], "%Y-%m-%d")
                    else:
                        fecha_ultima_dt = fecha_ultima
                    
                    dias_sin_compra = (datetime.now() - fecha_ultima_dt).days
                    
                    if dias_sin_compra <= 180:
                        criterios['tiempo_sin_compras'] = {'score': 0, 'dias': dias_sin_compra}
                    elif dias_sin_compra <= 365:
                        criterios['tiempo_sin_compras'] = {'score': 15, 'dias': dias_sin_compra}
                    else:
                        criterios['tiempo_sin_compras'] = {'score': 30, 'dias': dias_sin_compra}
                        
                except:
                    criterios['tiempo_sin_compras'] = {'score': 10, 'dias': 'Error'}
            else:
                criterios['tiempo_sin_compras'] = {'score': 20, 'dias': 'Sin datos'}
            
            # Criterio 2: Límites de crédito bajos (25%)
            ultimos_lc = [
                to_float(cliente.get("LC_Febrero_2025", 0)),
                to_float(cliente.get("LC_Marzo_2025", 0)),
                to_float(cliente.get("LC_Abril_2025", 0)),
                to_float(cliente.get("LC_Mayo_2025", 0)),
            ]
            
            lc_bajos = sum(1 for lc in ultimos_lc if lc < 1000)
            if lc_bajos == 0:
                criterios['limites_credito'] = {'score': 0, 'lc_bajos': lc_bajos}
            elif lc_bajos <= 2:
                criterios['limites_credito'] = {'score': 10, 'lc_bajos': lc_bajos}
            else:
                criterios['limites_credito'] = {'score': 25, 'lc_bajos': lc_bajos}
            
            # Criterio 3: Score crediticio (20%)
            score_ponderado = to_float(cliente.get("ScorePonderado", 5))
            if score_ponderado <= 3:
                criterios['score_crediticio'] = {'score': 0, 'score': score_ponderado}
            elif score_ponderado <= 5:
                criterios['score_crediticio'] = {'score': 10, 'score': score_ponderado}
            else:
                criterios['score_crediticio'] = {'score': 20, 'score': score_ponderado}
            
            # Criterio 4: Comportamiento de pago (15%)
            dias_atraso = to_int(cliente.get("Dias_Atraso", 0))
            if dias_atraso == 0:
                criterios['comportamiento_pago'] = {'score': 0, 'dias_atraso': dias_atraso}
            elif dias_atraso <= 30:
                criterios['comportamiento_pago'] = {'score': 5, 'dias_atraso': dias_atraso}
            elif dias_atraso <= 60:
                criterios['comportamiento_pago'] = {'score': 10, 'dias_atraso': dias_atraso}
            else:
                criterios['comportamiento_pago'] = {'score': 15, 'dias_atraso': dias_atraso}
            
            # Criterio 5: Facturas activas (10%)
            facturas_activas = to_int(cliente.get("Facturas_Activas", 0))
            if facturas_activas <= 1:
                criterios['facturas_activas'] = {'score': 0, 'cantidad': facturas_activas}
            elif facturas_activas <= 3:
                criterios['facturas_activas'] = {'score': 5, 'cantidad': facturas_activas}
            else:
                criterios['facturas_activas'] = {'score': 10, 'cantidad': facturas_activas}
            
            # Cálculo del puntaje total
            puntaje_total = round(sum(criterio['score'] for criterio in criterios.values()), 2)
            
            # Determinación del resultado
            if puntaje_total >= 60:
                resultado = "🚨 URGENTE"
                color = "danger"
                prioridad = "alta"
            elif puntaje_total >= 40:
                resultado = "⚠️ NECESARIA"
                color = "warning"
                prioridad = "media"
            elif puntaje_total >= 20:
                resultado = "🔍 RECOMENDADA"
                color = "info"
                prioridad = "baja"
            else:
                resultado = "✅ NO NECESARIA"
                color = "success"
                prioridad = "ninguna"
            
            return {
                'resultado': resultado,
                'color': color,
                'prioridad': prioridad,
                'puntaje': puntaje_total,
                'criterios': criterios,
                'recomendaciones': self._generar_recomendaciones_verificacion(criterios, puntaje_total)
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

@app.route('/')
def index():
    """Página principal sin datos"""
    return render_template('index.html', 
                         tabla_u6m=[], 
                         master_tablos=[], 
                         id_cliente='', 
                         nombre_cliente='',
                         aumento_solicitado='',
                         evaluacion_aumento=None,
                         db_connected=test_connection())

@app.route('/buscar', methods=['POST'])
def buscar():
    """Búsqueda de cliente"""
    tabla_u6m = []
    master_tablos = []
    id_cliente = request.form.get('idCliente', '').strip()
    nombre_cliente = request.form.get('nombreCliente', '').strip()
    aumento_solicitado = request.form.get('aumentoSolicitado', '').strip()
    evaluacion_aumento = None
    
    if not id_cliente and not nombre_cliente:
        return render_template('index.html', 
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
                   AP_VAP_FACTURA_1M AS [MES 1],
                   AP_VAP_FACTURA_2M AS [MES 2],
                   AP_VAP_FACTURA_3M AS [MES 3],
                   AP_VAP_FACTURA_4M AS [MES 4],
                   AP_VAP_FACTURA_5M AS [MES 5],
                   AP_VAP_FACTURA_6M AS [MES 6],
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
                mt.Diagnostico_CC,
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
                    mt.Dias_Atraso, mt.Diagnostico_CC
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
                mt.Diagnostico_CC,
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
                    mt.Dias_Atraso, mt.Diagnostico_CC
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
        return render_template('index.html', 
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
        return render_template('index.html', 
                             error=error_details,
                             tabla_u6m=[], 
                             master_tablos=[], 
                             id_cliente=id_cliente, 
                             nombre_cliente=nombre_cliente,
                             aumento_solicitado=aumento_solicitado,
                             evaluacion_aumento=evaluacion_aumento,
                             db_connected=False)
    
    return render_template('index.html',
                         tabla_u6m=tabla_u6m,
                         master_tablos=master_tablos,
                         id_cliente=id_cliente,
                         nombre_cliente=nombre_cliente,
                         aumento_solicitado=aumento_solicitado,
                         evaluacion_aumento=evaluacion_aumento,
                         db_connected=test_connection())

def evaluar_aumento_solicitado(cliente: Dict, aumento_solicitado: float) -> Dict:
    """Evaluación mejorada de aumento solicitado"""
    try:
        lc_actual = to_float(cliente.get("LC_Actual", 0))
        nuevo_limite = to_float(cliente.get("nuevo_limite", lc_actual))
        score_final = to_float(cliente.get("score_final", 50))
        
        lc_solicitado = lc_actual + aumento_solicitado
        
        # Criterios de evaluación mejorados
        criterios_evaluacion = []
        puntaje_total = 0
        
        # 1. Comparación con límite calculado (40%)
        if nuevo_limite > lc_actual:
            diferencia_limite = abs(lc_solicitado - nuevo_limite) / nuevo_limite
            if diferencia_limite <= 0.1:  # 10% tolerancia
                criterios_evaluacion.append({"criterio": "Límite calculado", "puntaje": 40, "estado": "✅"})
                puntaje_total += 40
            elif diferencia_limite <= 0.2:  # 20% tolerancia
                criterios_evaluacion.append({"criterio": "Límite calculado", "puntaje": 25, "estado": "⚠️"})
                puntaje_total += 25
            else:
                criterios_evaluacion.append({"criterio": "Límite calculado", "puntaje": 0, "estado": "❌"})
        else:
            criterios_evaluacion.append({"criterio": "Límite calculado", "puntaje": 0, "estado": "❌"})
        
        # 2. Score crediticio (30%)
        if score_final >= 80:
            criterios_evaluacion.append({"criterio": "Score crediticio", "puntaje": 30, "estado": "✅"})
            puntaje_total += 30
        elif score_final >= 65:
            criterios_evaluacion.append({"criterio": "Score crediticio", "puntaje": 20, "estado": "⚠️"})
            puntaje_total += 20
        elif score_final >= 50:
            criterios_evaluacion.append({"criterio": "Score crediticio", "puntaje": 10, "estado": "⚠️"})
            puntaje_total += 10
        else:
            criterios_evaluacion.append({"criterio": "Score crediticio", "puntaje": 0, "estado": "❌"})
        
        # 3. Capacidad de pago (20%)
        tf_liquidadas = to_float(cliente.get("TF_Liquidadas", 0))
        capacidad_ratio = tf_liquidadas / lc_solicitado if lc_solicitado > 0 else 0
        
        if capacidad_ratio >= 3.0:
            criterios_evaluacion.append({"criterio": "Capacidad de pago", "puntaje": 20, "estado": "✅"})
            puntaje_total += 20
        elif capacidad_ratio >= 2.0:
            criterios_evaluacion.append({"criterio": "Capacidad de pago", "puntaje": 15, "estado": "✅"})
            puntaje_total += 15
        elif capacidad_ratio >= 1.0:
            criterios_evaluacion.append({"criterio": "Capacidad de pago", "puntaje": 10, "estado": "⚠️"})
            puntaje_total += 10
        else:
            criterios_evaluacion.append({"criterio": "Capacidad de pago", "puntaje": 0, "estado": "❌"})
        
        # 4. Comportamiento reciente (10%)
        dias_atraso = to_int(cliente.get("Dias_Atraso", 0))
        if dias_atraso == 0:
            criterios_evaluacion.append({"criterio": "Comportamiento reciente", "puntaje": 10, "estado": "✅"})
            puntaje_total += 10
        elif dias_atraso <= 30:
            criterios_evaluacion.append({"criterio": "Comportamiento reciente", "puntaje": 5, "estado": "⚠️"})
            puntaje_total += 5
        else:
            criterios_evaluacion.append({"criterio": "Comportamiento reciente", "puntaje": 0, "estado": "❌"})
        
        puntaje_total = round(puntaje_total, 2)

        # Determinación del resultado
        if puntaje_total >= 80:
            resultado = "✅ APROBADO"
            color = "success"
            confianza = "alta"
        elif puntaje_total >= 60:
            resultado = "⚠️ APROBADO CON CONDICIONES"
            color = "warning"
            confianza = "media"
        elif puntaje_total >= 40:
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
            'recomendaciones': generar_recomendaciones_aumento(criterios_evaluacion, puntaje_total)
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

def generar_recomendaciones_aumento(criterios: List, puntaje: int) -> List[str]:
    """Genera recomendaciones para el aumento solicitado"""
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
            elif criterio['criterio'] == 'Capacidad de pago':
                recomendaciones.append("Demostrar mayor capacidad de pago")
            elif criterio['criterio'] == 'Comportamiento reciente':
                recomendaciones.append("Regularizar pagos antes de solicitar aumento")
    
    return recomendaciones

@app.route('/api/cliente/<id_cliente>')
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