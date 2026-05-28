# Bot de Consulta ADRES

Bot de automatización para consultar afiliación a EPS en el sistema ADRES de Colombia.

## 📁 Estructura del Proyecto

```
adres_bot_proyecto/
├── Main.py                    # Archivo principal para ejecutar
├── requirements.txt           # Dependencias del proyecto
├── README.md                  # Este archivo
└── Controller/                # Paquete con módulos del bot
    ├── __init__.py           # Inicializador del paquete
    ├── config.py             # Configuración centralizada
    ├── logger.py             # Sistema de logging
    ├── navegador.py          # Gestor del navegador Chrome
    ├── extractor.py          # Extractor de datos de ADRES
    └── gestor_csv.py         # Manejo de archivos CSV
```

## 🚀 Instalación

### 1. Requisitos Previos
- Python 3.8 o superior
- Google Chrome instalado
- pip (gestor de paquetes de Python)

### 2. Instalar Dependencias

```bash
pip install -r requirements.txt
```

## ⚙️ Configuración

Edita el archivo `Controller/config.py` para ajustar las rutas y parámetros:

```python
# Rutas principales
BASE_DIR = Path(r"F:\Adres_bot\Base")  # Cambiar a tu ruta
ARCHIVO_ENTRADA = BASE_DIR / "Adres.csv"
ARCHIVO_SALIDA = BASE_DIR / "resultados_consulta.csv"

# Configuración
HEADLESS = False  # True para ejecutar sin interfaz gráfica
GUARDAR_CADA = 10  # Guardar progreso cada N consultas
```

## 📝 Formato del Archivo de Entrada

El archivo CSV de entrada debe tener estas columnas:

```csv
tipo_identificacion,numero_identificacion
CC,1234567890
TI,9876543210
CE,AB123456
```

### Tipos de Documento Soportados:
- **CC**: Cédula de Ciudadanía
- **TI**: Tarjeta de Identidad
- **CE**: Cédula de Extranjería
- **PA**: Pasaporte
- **RC**: Registro Civil
- **NU**: NUIP
- **AS**: Adulto Sin Identificación
- **MS**: Menor Sin Identificación

## 🎯 Uso

### Ejecución Básica

```bash
python Main.py
```

### Ejecución desde la carpeta del proyecto

```bash
cd adres_bot_proyecto
python Main.py
```

## 📊 Resultados

El bot genera un archivo CSV con los resultados que incluye:

- **Datos de consulta**: tipo y número de documento, timestamp
- **Datos personales**: nombres, apellidos, fecha de nacimiento
- **Datos de afiliación**: EPS, régimen, estado, tipo de afiliado
- **Ubicación**: departamento, municipio
- **Estado de la consulta**: EXITOSA o descripción del error

## 🔧 Características

✅ Manejo robusto de ventanas emergentes  
✅ Extracción de múltiples tablas  
✅ Guardado incremental de progreso  
✅ Logging estructurado con colores  
✅ Manejo completo de errores  
✅ Detección anti-bot  

## 📋 Logs

Los logs se guardan automáticamente en:
```
BASE_DIR/logs/adres_bot_YYYYMMDD.log
```

## ⚠️ Solución de Problemas

### Error: "ChromeDriver no encontrado"
- El bot descarga automáticamente el driver compatible
- Si falla, verifica tu conexión a internet

### Error: "Archivo no encontrado"
- Verifica la ruta en `config.py`
- Asegúrate que el archivo CSV existe

### Error: "Nueva ventana no apareció"
- Puede ser reCAPTCHA o bloqueo
- Intenta reducir `PAUSA_ENTRE_CONSULTAS` en config.py

## 👥 Autor

**Orlando Acosta**  
Versión 2.0 - Mejorada


