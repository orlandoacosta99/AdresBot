# AdresBot — Arquitectura de Datos

**Versión:** 2.0  
**Repositorio:** https://github.com/orlandoacosta99/AdresBot  
**Licencia:** MIT

---

## 1. Descripción General

AdresBot es un sistema de **extracción automatizada de datos** diseñado para consultar el estado de afiliación a EPS en el portal oficial de ADRES (Administradora de los Recursos del Sistema General de Seguridad Social en Salud) de Colombia. El bot lee un lote de identificaciones desde un archivo CSV, automatiza la navegación web con Selenium, extrae los resultados desde ventanas emergentes y consolida la información en un archivo CSV de salida.

---

## 2. Visión General de la Arquitectura

```
┌─────────────────────────────────────────────────────────────────────┐
│                        ADRESBOT SYSTEM                              │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────┐     ┌──────────────────┐     ┌─────────────────┐ │
│  │   CSV Input   │────▶│   Orchestrator   │────▶│   CSV Output     │ │
│  │  (registros)  │     │   (main.py)      │     │  (resultados)    │ │
│  └──────────────┘     └────────┬─────────┘     └─────────────────┘ │
│                                │                                    │
│          ┌─────────────────────┼─────────────────────┐              │
│          │                     │                     │              │
│          ▼                     ▼                     ▼              │
│  ┌──────────────┐    ┌─────────────────┐    ┌──────────────┐       │
│  │  GestorCSV   │    │  ExtractorADRES  │    │  Logger      │       │
│  │  (lectura/   │    │  (navegación,    │    │  (logging)   │       │
│  │   escritura)  │    │   extracción)    │    │              │       │
│  └──────────────┘    └────────┬─────────┘    └──────────────┘       │
│                               │                                      │
│                               ▼                                      │
│                      ┌──────────────────┐                           │
│                      │  NavegadorADRES  │                           │
│                      │  (Chrome/Selenium)│                          │
│                      └──────────────────┘                           │
│                               │                                      │
│                               ▼                                      │
│                      ┌──────────────────┐                           │
│                      │   Portal ADRES   │                           │
│                      │  (adres.gov.co)  │                           │
│                      └──────────────────┘                           │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 3. Flujo de Datos (Pipeline ETL)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                             PIPELINE ETL                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  [EXTRACT]           [TRANSFORM]              [LOAD]                        │
│                                                                             │
│  CSV entrada  ───▶  Normalizar tipos    ───▶  Navegar ADRES                 │
│  (tipo_doc,        documento (CC, TI,       (llenar formulario)             │
│   num_doc)          CE, etc.)                                                │
│                                        ───▶  Extraer tablas                  │
│                                              (GridViewBasica +              │
│                                               GridViewAfiliacion)           │
│                                                                             │
│                                        ───▶  Consolidar datos    ───▶  CSV  │
│                                              + metadatos          salida    │
│                                              (timestamp, estado)            │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Componentes del Sistema

### 4.1 `main.py` — Orquestador Principal
- **Clase `BotADRES`**: Coordina el pipeline completo
- Flujo: validar entrada → cargar registros → iniciar navegador → procesar consultas → guardar resultados
- Manejo de reintentos: si la sesión del navegador expira, recrea el driver automáticamente (máx. 1 reintento)
- Guardado incremental cada `GUARDAR_CADA` consultas

### 4.2 `Controller/config.py` — Configuración Centralizada
Almacena todas las constantes del sistema:
- **Rutas**: `BASE_DIR`, `ARCHIVO_ENTRADA`, `ARCHIVO_SALIDA`, `LOG_DIR`
- **URL**: `URL_CONSULTA` → `https://www.adres.gov.co/consulte-su-eps`
- **Tiempos**: esperas, pausas, timeouts
- **Mapeo de tipos de documento**: normaliza 19 variantes (ej. "CÉDULA DE CIUDADANÍA" → "CC")
- **Selectores HTML**: IDs de los elementos del portal ADRES
- **Columnas prioritarias**: orden de columnas en el CSV de salida

### 4.3 `Controller/navegador.py` — Gestor del Navegador
- **Clase `NavegadorADRES`**: Ciclo de vida de Chrome
- Usa `webdriver-manager` para descargar automáticamente el ChromeDriver compatible
- **Anti-detección**: desactiva `AutomationControlled`, falsifica `navigator.webdriver`, plugins y lenguajes
- Soporta modo headless y context manager (`with`)

### 4.4 `Controller/extractor.py` — Extractor de Datos
- **Clase `ExtractorADRES`**: Núcleo de extracción web
- Interactúa con el portal ADRES mediante inyección JavaScript (`execute_script`)
- Maneja cambio de contexto entre iframe principal y ventana emergente
- Extrae datos de 2 tablas:
  - **GridViewBasica**: tabla vertical clave-valor (datos personales)
  - **GridViewAfiliacion**: tabla horizontal (datos de afiliación)
- **Detección de reCAPTCHA**: si detecta captcha, pausa y espera intervención manual
- Estados de consulta definidos en `EstadoConsulta`

### 4.5 `Controller/gestor_csv.py` — Gestor de Archivos CSV
- **Clase `GestorCSV`**: Métodos estáticos para operaciones CSV
- `leer_registros()`: valida y normaliza el archivo de entrada
- `guardar_resultados()`: consolida resultados con orden de columnas configurable
- `validar_archivo_entrada()`: pre-validación del archivo fuente
- Escritura con encoding UTF-8 BOM para compatibilidad con Excel

### 4.6 `Controller/logger.py` — Sistema de Logging
- **Clase `ColoredFormatter`**: Formateador con colores ANSI por nivel (DEBUG→Cian, INFO→Verde, WARNING→Amarillo, ERROR→Rojo)
- **Salida dual**: consola (formato corto con colores) + archivo (formato completo con timestamp)
- Archivo de log diario: `{LOG_DIR}/adres_bot_YYYYMMDD.log`

---

## 5. Modelo de Datos

### 5.1 Esquema de Entrada (CSV)

| Columna | Tipo | Requerido | Descripción |
|---------|------|-----------|-------------|
| `tipo_identificacion` | string (corto) | Sí | Tipo de documento (CC, TI, CE, PA, RC, NU, AS, MS, CD, CN, SC, PE, PT) |
| `numero_identificacion` | string | Sí | Número de identificación |

### 5.2 Esquema de Salida (CSV)

| Columna | Origen | Descripción |
|---------|--------|-------------|
| `TIMESTAMP` | Sistema | Fecha/hora de la consulta |
| `TIPO_CONSULTA` | Entrada | Tipo de documento consultado |
| `NUMERO_CONSULTA` | Entrada | Número de documento consultado |
| `ESTADO_CONSULTA` | Sistema | Resultado de la consulta (EXITOSA o ERROR:...) |
| `TIPO DE IDENTIFICACIÓN` | Tabla básica | Tipo según ADRES |
| `NÚMERO DE IDENTIFICACION` | Tabla básica | Número según ADRES |
| `NOMBRES` | Tabla básica | Nombres del afiliado |
| `APELLIDOS` | Tabla básica | Apellidos del afiliado |
| `FECHA DE NACIMIENTO` | Tabla básica | Fecha de nacimiento |
| `DEPARTAMENTO` | Tabla básica | Departamento de residencia |
| `MUNICIPIO` | Tabla básica | Municipio de residencia |
| `ESTADO` | Tabla afiliación | Estado de afiliación |
| `ENTIDAD` | Tabla afiliación | EPS |
| `REGIMEN` | Tabla afiliación | Régimen (Contributivo, Subsidiado) |
| `TIPO DE AFILIADO` | Tabla afiliación | Tipo de afiliado (Cotizante, Beneficiario) |

### 5.3 Estados de Consulta

| Estado | Significado |
|--------|-------------|
| `EXITOSA` | Consulta completada exitosamente |
| `ERROR: No se pudo seleccionar tipo de documento` | Fallo al llenar el tipo de documento |
| `ERROR: No se pudo ingresar número` | Fallo al ingresar el número |
| `ERROR: No se pudo enviar formulario` | Fallo al enviar el formulario |
| `ERROR: Nueva ventana no apareció` | La ventana de resultados no se abrió |
| `ERROR: URL inesperada` | La URL de resultados no coincide con lo esperado |
| `ERROR: Tablas no encontradas` | Las tablas de datos no se encontraron |
| `ERROR: reCAPTCHA detectado` | Se detectó captcha (puede resolverse manualmente) |
| `ERROR: Sesión perdida` | La sesión del navegador expiró sin recuperación |

---

## 6. Dependencias

### 6.1 Librerías Externas (PyPI)

| Librería | Versión Mínima | Propósito |
|----------|---------------|-----------|
| `selenium` | 4.15.0 | Automatización de navegador web |
| `webdriver-manager` | 4.0.0 | Gestión automática de ChromeDriver |

### 6.2 Librerías Estándar de Python

| Módulo | Propósito |
|--------|-----------|
| `csv` | Lectura/escritura de archivos CSV |
| `logging` | Sistema de registro estructurado |
| `pathlib` | Manejo de rutas del sistema |
| `datetime` | Timestamps y marcas temporales |
| `time` | Pausas entre consultas |
| `typing` | Anotaciones de tipos |
| `sys` | Códigos de salida del sistema |

### 6.3 Requisitos del Sistema

- **Python 3.8+** (probado en 3.11)
- **Google Chrome** instalado
- Conexión a Internet
- Sistema operativo Windows (por rutas configuradas, aunque el código es multiplataforma)

---

## 7. Archivos del Proyecto

```
AdresBot/
│
├── README.md                 ← Documentación (este archivo)
├── requirements.txt          ← Dependencias del proyecto
├── main.py                   ← Punto de entrada del sistema
├── .gitignore                ← Exclusiones de Git
├── LICENSE                   ← Licencia MIT
│
├── Controller/               ← Paquete de lógica central
│   ├── __init__.py           ← Marcador de paquete
│   ├── config.py             ← Configuración centralizada
│   ├── extractor.py          ← Extracción de datos web
│   ├── gestor_csv.py         ← Manejo de archivos CSV
│   ├── logger.py             ← Sistema de logging
│   └── navegador.py          ← Gestión del navegador Chrome
│
├── Docs/                     ← Documentación de ejemplo
│   ├── ejemplo_entrada.csv   ← Archivo de entrada de ejemplo
│   └── resultados_consulta.csv ← Ejemplo de resultados
│
└── logs/                     ← Directorio de logs (generado)
```

---

## 8. Instalación y Configuración

### 8.1 Clonar e Instalar Dependencias

```bash
git clone https://github.com/orlandoacosta99/AdresBot.git
cd AdresBot
pip install -r requirements.txt
```

### 8.2 Configurar Rutas

Editar `Controller/config.py`:

```python
BASE_DIR = Path(r"C:\ruta\a\tu\proyecto")  # Ruta base del proyecto
ARCHIVO_ENTRADA = BASE_DIR / "Docs/ejemplo_entrada.csv"
ARCHIVO_SALIDA = BASE_DIR / "Docs/resultados_consulta.csv"
```

Opciones adicionales:
- `HEADLESS = True` — ejecutar sin interfaz gráfica
- `PAUSA_ENTRE_CONSULTAS = 3` — segundos entre consultas
- `GUARDAR_CADA = 10` — guardar progreso cada N consultas

### 8.3 Preparar Archivo de Entrada

Crear un CSV con las columnas `tipo_identificacion` y `numero_identificacion`:

```csv
tipo_identificacion,numero_identificacion
CC,1234567890
TI,9876543210
CE,AB123456
```

### 8.4 Ejecutar

```bash
python main.py
```

---

## 9. Problemas Conocidos y Recomendaciones

### 9.1 Críticos

| Problema | Impacto | Solución Propuesta |
|----------|---------|-------------------|
| `requirements.txt` faltante | El proyecto no se puede instalar | ✅ Creado en este PR |
| `BASE_DIR` apunta a `F:\adres_bot_proyecto` (no existe) | Las rutas son incorrectas | Configurar `BASE_DIR` a la raíz real del proyecto |

### 9.2 Arquitectura

| Problema | Impacto | Recomendación |
|----------|---------|---------------|
| Rutas hardcodeadas en `config.py` | Difícil portabilidad | Migrar a variables de entorno (`.env`) o argumentos CLI |
| Sin manejo de `requirements.txt` | Imposible instalar dependencias | ✅ Creado |
| reCAPTCHA requiere intervención manual | No es completamente autónomo | Evaluar servicios de resolución de captcha (2Captcha, Anti-Captcha) o rotación de proxies |
| Sin logging estructurado para análisis masivo | Difícil auditar cientos de consultas | Implementar exportación a JSON o base de datos SQLite |
| Sin tests automatizados | Riesgo de regresiones al modificar | Agregar tests unitarios con `pytest` y mocking de Selenium |
| Sin archivo `.env` o variables de entorno | Configuración insegura (credenciales) | Implementar `python-dotenv` para separar configuración del código |
| Sin sistema de colas/procesamiento batch | No escala a miles de registros | Considerar arquitectura productor-consumidor con `asyncio` o `celery` |
| Manejo de sesión frágil (reCAPTCHA + InvalidSessionId) | Pérdida de progreso en lotes grandes | Implementar checkpointing con estado intermedio en SQLite |

### 9.3 Mejoras Sugeridas

1. **Soporte para `.env`**: usar `python-dotenv` para externalizar rutas, URLs, tiempos y credenciales
2. **Integración con base de datos**: guardar resultados en SQLite/PostgreSQL en lugar de solo CSV
3. **Pipeline CI/CD**: agregar GitHub Actions para linting (`ruff`, `mypy`) y tests automáticos
4. **Contenedor Docker**: empaquetar con Chrome+ChromeDriver+Python en un contenedor reproducible
5. **Paralelización**: procesar múltiples consultas concurrentes con hilos o asyncio
6. **Dashboard de monitoreo**: panel simple con Streamlit para visualizar resultados en tiempo real

---

## 10. Referencias

- [Portal ADRES — Consulte su EPS](https://www.adres.gov.co/consulte-su-eps)
- [Selenium Python Bindings](https://selenium-python.readthedocs.io/)
- [webdriver-manager](https://pypi.org/project/webdriver-manager/)

---

## Autor

**Orlando Acosta** — [GitHub](https://github.com/orlandoacosta99)
