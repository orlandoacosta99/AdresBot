"""
Configuración centralizada del Bot ADRES
"""
from pathlib import Path
from typing import Dict

# ==================== RUTAS ====================
BASE_DIR = Path(r"F:\adres_bot_proyecto")# Cambia esta ruta a la ubicación de tu proyecto
ARCHIVO_ENTRADA = BASE_DIR / "../Docs/ejemplo_entrada.csv"
ARCHIVO_SALIDA = BASE_DIR / "../Docs/resultados_consulta.csv"
LOG_DIR = BASE_DIR / "logs"

# Crear directorios si no existen
LOG_DIR.mkdir(parents=True, exist_ok=True)

# ==================== URLs ====================
URL_CONSULTA = "https://www.adres.gov.co/consulte-su-eps"

# ==================== TIEMPOS ====================
TIEMPO_ESPERA = 10  # Tiempo de espera para elementos
TIEMPO_ESPERA_VENTANA = 10  # Tiempo para nueva ventana
PAUSA_ENTRE_CONSULTAS = 3  # Pausa entre consultas
TIEMPO_CARGA_IFRAME = 3  # Tiempo para cargar iframe
TIEMPO_CARGA_FORMULARIO = 2  # Tiempo para cargar formulario

# ==================== CONFIGURACIÓN ====================
GUARDAR_CADA = 10  # Guardar progreso cada N consultas
HEADLESS = False  # Modo headless

# ==================== TIPOS DE DOCUMENTO ====================
TIPOS_DOCUMENTO: Dict[str, str] = {
    # Códigos cortos
    "": "CC",
    "CC": "CC",
    "TI": "TI",
    "CE": "CE",
    "PA": "PA",
    "RC": "RC",
    "NU": "NU",
    "AS": "AS",
    "MS": "MS",
    "CD": "CD",
    "CN": "CN",
    "SC": "SC",
    "PE": "PE",
    "PT": "PT",
    # Nombres completos
    "CEDULA DE CIUDADANIA": "CC",
    "CEDULA DE CIUDADANÍA": "CC",
    "CÉDULA DE CIUDADANÍA": "CC",
    "TARJETA DE IDENTIDAD": "TI",
    "CEDULA DE EXTRANJERIA": "CE",
    "CEDULA DE EXTRANJERÍA": "CE",
    "CÉDULA DE EXTRANJERÍA": "CE",
    "PASAPORTE": "PA",
    "REGISTRO CIVIL": "RC",
}

# ==================== COLUMNAS CSV ====================
COLUMNAS_PRIORITARIAS = [
    "TIMESTAMP",
    "TIPO_CONSULTA",
    "NUMERO_CONSULTA",
    "ESTADO_CONSULTA",
    "TIPO DE IDENTIFICACIÓN",
    "NÚMERO DE IDENTIFICACION",
    "NOMBRES",
    "APELLIDOS",
    "FECHA DE NACIMIENTO",
    "DEPARTAMENTO",
    "MUNICIPIO",
    "ESTADO",
    "ENTIDAD",
    "REGIMEN",    
    "TIPO DE AFILIADO",
]

# ==================== SELECTORES HTML ====================
class Selectores:
    """Selectores de elementos HTML"""
    IFRAME_PRINCIPAL = "MSOPageViewerWebPart_WebPartWPQ3"
    TIPO_DOC = "tipoDoc"
    NUM_DOC = "txtNumDoc"
    BTN_CONSULTAR = "btnConsultar"
    TABLA_BASICA = "GridViewBasica"
    TABLA_AFILIACION = "GridViewAfiliacion"
