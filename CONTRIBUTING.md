# Guía para Desarrolladores — AdresBot

**Versión:** 2.0  
**Repositorio:** https://github.com/orlandoacosta99/AdresBot

---

## Índice

1. [Arquitectura Interna](#1-arquitectura-interna)
2. [Setup del Entorno de Desarrollo](#2-setup-del-entorno-de-desarrollo)
3. [Flujo de Ejecución Detallado](#3-flujo-de-ejecución-detallado)
4. [Guía de Componentes](#4-guía-de-componentes)
5. [Cómo Extender el Bot](#5-cómo-extender-el-bot)
6. [Estrategia Anti-Detección](#6-estrategia-anti-detección)
7. [Manejo de Errores](#7-manejo-de-errores)
8. [Debugging](#8-debugging)
9. [Convenciones de Código](#9-convenciones-de-código)
10. [Problemas Conocidos](#10-problemas-conocidos)

---

## 1. Arquitectura Interna

### Patrón de Diseño

El proyecto sigue una arquitectura **orientada a objetos con separación de responsabilidades** estructurada en 3 capas:

```
┌──────────────────────────────────────────────────────────────┐
│                    CAPA DE ORQUESTACIÓN                       │
│                       main.py: BotADRES                       │
│   Coordina el pipeline: valida → lee → navega → extrae       │
├──────────────────────────────────────────────────────────────┤
│                    CAPA DE DOMINIO                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐    │
│  │ NavegadorADRES│  │ExtractorADRES│  │   GestorCSV      │    │
│  │ (navegador.py)│  │(extractor.py)│  │ (gestor_csv.py)  │    │
│  └──────────────┘  └──────────────┘  └──────────────────┘    │
├──────────────────────────────────────────────────────────────┤
│                    CAPA DE INFRAESTRUCTURA                    │
│  ┌──────────────┐  ┌──────────────────┐                      │
│  │   config.py   │  │   logger.py      │                      │
│  │ (constantes)  │  │ (logging dual)   │                      │
│  └──────────────┘  └──────────────────┘                      │
└──────────────────────────────────────────────────────────────┘
```

### Diagrama de Clases

```
BotADRES
├── posee → NavegadorADRES (1 a 1)
│   ├── crear()         → webdriver.Chrome
│   ├── cerrar()
│   ├── ventana_principal  → property
│   └── __enter__ / __exit__  → context manager
│
├── usa → ExtractorADRES (1 a 1 por sesión)
│   ├── consultar(tipo, num, es_primera) → Dict
│   ├── _llenar_formulario()      → interactúa con iframe
│   ├── _extraer_tabla_basica()   → GridViewBasica (vertical)
│   ├── _extraer_tabla_afiliacion() → GridViewAfiliacion (horizontal)
│   └── _detectar_y_esperar_recaptcha() → pausa manual
│
├── usa → GestorCSV (métodos estáticos)
│   ├── leer_registros(ruta)     → List[Dict]
│   ├── guardar_resultados(ruta) → None
│   └── validar_archivo_entrada() → bool
│
└── usa → Logger (función)
    └── obtener_logger(nombre) → logging.Logger
```

---

## 2. Setup del Entorno de Desarrollo

### 2.1 Requisitos

- Python 3.8+ (probado en 3.11)
- Google Chrome instalado
- Conexión a Internet
- Windows (recomendado) / Linux / macOS

### 2.2 Instalación

```powershell
# Clonar
git clone https://github.com/orlandoacosta99/AdresBot.git
cd AdresBot

# Crear y activar entorno virtual
python -m venv venv
.\venv\Scripts\Activate.ps1   # Windows
# source venv/bin/activate     # Linux/Mac

# Instalar dependencias
pip install -r requirements.txt
```

### 2.3 Configurar Rutas

Editar `Controller/config.py`:

```python
# Opción A — Auto-detección (recomendada para desarrollo)
BASE_DIR = Path(__file__).resolve().parent.parent

# Opción B — Ruta fija
BASE_DIR = Path(r"C:\ruta\real\del\proyecto")

# Archivos de entrada/salida
ARCHIVO_ENTRADA = BASE_DIR / "Docs" / "ejemplo_entrada.csv"
ARCHIVO_SALIDA = BASE_DIR / "Docs" / "resultados_consulta.csv"
```

### 2.4 Preparar CSV de Prueba

```csv
tipo_identificacion,numero_identificacion
CC,1234567890
TI,9876543210
CE,AB123456
```

### 2.5 Ejecutar

```powershell
python main.py
```

Para modo headless, cambiar en `config.py`:
```python
HEADLESS = True
```

---

## 3. Flujo de Ejecución Detallado

### 3.1 Diagrama de Secuencia

```
main()
  │
  └── BotADRES.__init__(archivo_entrada, archivo_salida, headless)
  │
  └── BotADRES.ejecutar()
        │
        ├── _validar_entrada()
        │     └── GestorCSV.validar_archivo_entrada()
        │           ├── ¿Existe el archivo?         → False → return False
        │           ├── ¿Tiene columnas?             → False → return False
        │           └── ¿tipo_identificacion y       → False → return False
        │               numero_identificacion?
        │
        ├── _cargar_registros()
        │     └── GestorCSV.leer_registros()
        │           ├── Abrir CSV con utf-8-sig
        │           ├── Validar columnas requeridas
        │           └── Normalizar cada registro:
        │                 tipo → TIPOS_DOCUMENTO.get(tipo.upper(), tipo)
        │
        ├── NavegadorADRES.crear()
        │     ├── ChromeDriverManager().install()   ← descarga automática
        │     ├── webdriver.Chrome(service, options)
        │     └── _aplicar_configuracion_antidetencion()
        │           ├── CDP: navigator.webdriver = undefined
        │           ├── CDP: navigator.plugins = [1,2,3,4,5]
        │           └── CDP: navigator.languages = ['es-ES','es','en-US','en']
        │
        ├── _procesar_consultas(extractor)
        │     │
        │     └── for i, registro in enumerate(registros):
        │           │
        │           └── extractor.consultar(tipo, num, es_primera)
        │                 │
        │                 ├── _navegar_pagina(es_primera)
        │                 │     └── driver.get(URL_CONSULTA) + time.sleep()
        │                 │
        │                 ├── ventanas_antes = len(driver.window_handles)
        │                 │
        │                 ├── _llenar_formulario(tipo, num)
        │                 │     ├── driver.switch_to.frame(iframe)
        │                 │     ├── _seleccionar_tipo_documento()
        │                 │     │     └── execute_script: select.value = tipo; dispatchEvent('change')
        │                 │     ├── _ingresar_numero_documento()
        │                 │     │     └── execute_script: input.value = num; dispatchEvent('input')
        │                 │     ├── _enviar_formulario()
        │                 │     │     └── execute_script: boton.click()
        │                 │     └── driver.switch_to.default_content()
        │                 │
        │                 ├── _esperar_nueva_ventana(ventanas_antes)
        │                 │     ├── WebDriverWait: len(window_handles) > ventanas_antes
        │                 │     ├── switch_to.window(nueva_ventana)
        │                 │     └── timeout → _detectar_y_esperar_recaptcha()
        │                 │           ├── ¿"recaptcha" en page_source?
        │                 │           └── Sí → input() pausa para resolver manual
        │                 │
        │                 ├── _validar_url_resultados()
        │                 │     └── ¿"RespuestaConsulta" en current_url?
        │                 │
        │                 ├── _extraer_datos()
        │                 │     ├── switch_to.frame(iframe) si existe
        │                 │     ├── _extraer_tabla_basica()
        │                 │     │     └── filas <tr> → celdas <td> → dict clave:valor
        │                 │     └── _extraer_tabla_afiliacion()
        │                 │           └── header <th> + values <td> → dict emparejado
        │                 │
        │                 └── _limpiar_ventanas()
        │                       ├── driver.close() en ventana resultados
        │                       └── switch_to.window(ventana_principal)
        │
        ├── GestorCSV.guardar_resultados()  ← guardado incremental cada GUARDAR_CADA
        └── NavegadorADRES.cerrar()
              └── driver.quit()
```

### 3.2 Mecanismo de Reintentos

El bot maneja `InvalidSessionIdException` con un reintento automático:

```python
for intento in range(2):
    try:
        resultado = extractor.consultar(tipo, numero, es_primera or intento > 0)
        break
    except InvalidSessionIdException:
        if intento == 0:
            # Recrear navegador y extractor
            self.navegador_gestor.cerrar()
            driver = self.navegador_gestor.crear()
            extractor = ExtractorADRES(driver, self.navegador_gestor.ventana_principal)
        else:
            # Sin recuperación → marcar error
            resultado = {"ESTADO_CONSULTA": "ERROR: Sesión perdida", ...}
```

Si falla en el segundo intento, se marca como `ERROR: Sesión perdida` y continúa con el siguiente registro.

---

## 4. Guía de Componentes

### 4.1 `config.py` — Punto Único de Configuración

Este archivo centraliza **todas** las constantes del sistema. Modificar aquí en lugar de hardcodear en los demás módulos.

Secciones clave:

| Constante | Tipo | Propósito |
|---|---|---|
| `BASE_DIR` | `Path` | Raíz del proyecto |
| `URL_CONSULTA` | `str` | URL del portal ADRES |
| `TIEMPO_ESPERA` | `int` | Timeout global para elementos (10s) |
| `TIPOS_DOCUMENTO` | `Dict[str, str]` | Mapeo de 19 variantes → 13 códigos cortos |
| `COLUMNAS_PRIORITARIAS` | `List[str]` | Orden de columnas en CSV de salida |
| `Selectores` | `class` | IDs de elementos HTML del portal |

### 4.2 `navegador.py` — Ciclo de Vida del Navegador

**Clase `NavegadorADRES`**:

| Método | Descripción |
|---|---|
| `__init__(headless)` | Configura modo (con/sin interfaz) |
| `crear()` | Inicializa Chrome con WebDriver Manager y anti-detección |
| `cerrar()` | Cierra el navegador y limpia referencias |
| `__enter__()` y `__exit__()` | Soporta uso como context manager: `with NavegadorADRES() as driver:` |

**Configuración de Chrome:**

```python
# Opciones clave de Chrome
--no-sandbox                           # Ejecución en contenedores
--disable-blink-features=AutomationControlled  # Oculta automatización
--window-size=1920,1080                # Resolución fija
--disable-gpu                          # Rendimiento
excludeSwitches=["enable-automation"]  # Quita banner "software automatizado"
useAutomationExtension=False           # Desactiva extensión de automatización
user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) ...  # User Agent realista
```

### 4.3 `extractor.py` — Núcleo de Extracción Web

**Clase `ExtractorADRES`**:

| Método | Descripción |
|---|---|
| `consultar(tipo, num, es_primera)` | Pipeline completo de consulta |
| `_navegar_pagina(es_primera)` | Carga la URL (con sleep diferencial) |
| `_llenar_formulario(tipo, num)` | Entra al iframe y completa campos |
| `_seleccionar_tipo_documento(tipo)` | JS injection para dropdown |
| `_ingresar_numero_documento(num)` | JS injection para input |
| `_enviar_formulario()` | JS injection para clic en botón |
| `_esperar_nueva_ventana(ventanas_antes)` | Espera ventana pop-up de resultados |
| `_extraer_datos()` | Coordina extracción de tablas |
| `_extraer_tabla_basica()` | Tabla vertical (clave → valor) |
| `_extraer_tabla_afiliacion()` | Tabla horizontal (headers → valores) |
| `_detectar_y_esperar_recaptcha()` | Busca "recaptcha" en page source y pausa |
| `_limpiar_ventanas()` | Cierra pop-up y retorna a principal |

**Clase `EstadoConsulta`** — Constantes con 9 posibles estados de resultado:

```python
EXITOSA       = "EXITOSA"
ERROR_TIPO_DOC  = "ERROR: No se pudo seleccionar tipo de documento"
ERROR_NUMERO    = "ERROR: No se pudo ingresar número"
ERROR_ENVIO     = "ERROR: No se pudo enviar formulario"
ERROR_VENTANA   = "ERROR: Nueva ventana no apareció"
ERROR_URL       = "ERROR: URL inesperada"
ERROR_TABLAS    = "ERROR: Tablas no encontradas"
ERROR_RECAPTCHA = "ERROR: reCAPTCHA detectado"
ERROR_GENERICO  = "ERROR"
```

### 4.4 `gestor_csv.py` — Gestión de Archivos

**Clase `GestorCSV`** (todos los métodos son `@staticmethod`):

| Método | Entrada | Salida | Excepciones |
|---|---|---|---|
| `leer_registros(ruta)` | `Path` | `List[Dict]` | `FileNotFoundError`, `ValueError` |
| `guardar_resultados(resultados, ruta)` | `List[Dict]`, `Path` | `None` | — |
| `validar_archivo_entrada(ruta)` | `Path` | `bool` | — (captura todo) |

**Normalización de tipos de documento:**

```python
# Mapeo bidireccional
"CC" → "CC"
"CÉDULA DE CIUDADANÍA" → "CC"
"TARJETA DE IDENTIDAD" → "TI"
"PASAPORTE" → "PA"
# ... etc (19 variantes → 13 códigos)
```

**Escritura CSV** con encoding `utf-8-sig` (BOM) para compatibilidad con Excel.

### 4.5 `logger.py` — Sistema de Logging

**Clase `ColoredFormatter`** — Hereda de `logging.Formatter` y aplica colores ANSI:

| Nivel | Color |
|---|---|
| DEBUG | Cyan |
| INFO | Verde |
| WARNING | Amarillo |
| ERROR | Rojo |
| CRITICAL | Magenta |

**Salida dual:**
- **Consola**: `NIVEL    | mensaje` (con colores)
- **Archivo**: `YYYY-MM-DD HH:MM:SS | NIVEL    | nombre_modulo | mensaje`

Archivo de log: `logs/adres_bot_YYYYMMDD.log`

---

## 5. Cómo Extender el Bot

### 5.1 Agregar un Nuevo Tipo de Documento

En `config.py`, agregar la entrada en `TIPOS_DOCUMENTO`:

```python
TIPOS_DOCUMENTO = {
    # ...
    "NUEVO_TIPO": "NT",   # Código corto
    "NOMBRE COMPLETO": "NT",  # Variante en texto
}
```

### 5.2 Agregar una Nueva Columna al CSV de Salida

1. En `config.py`, agregar el nombre a `COLUMNAS_PRIORITARIAS` en la posición deseada.
2. En `extractor.py`, extraer el nuevo campo desde la tabla HTML.

```python
def _extraer_tabla_basica(self) -> Dict[str, str]:
    # ... ya itera sobre todas las filas <tr>
    # Las nuevas columnas se agregan automáticamente
```

### 5.3 Agregar un Nuevo Selector HTML

En `config.py`, clase `Selectores`:

```python
class Selectores:
    # ... existentes
    NUEVO_CAMPO = "id_del_elemento"
```

Luego usar `Selectores.NUEVO_CAMPO` en `extractor.py`.

### 5.4 Soporte para Nuevo Portal

Si se quiere adaptar el bot a otro portal:

1. Crear nuevo extractor (heredando de `ExtractorADRES` o desde cero)
2. Configurar nuevos selectores en `config.py`
3. Inyectar el nuevo extractor en `main.py`

### 5.5 Agregar Tests

Estructura propuesta:

```
tests/
├── test_gestor_csv.py      # Tests con archivos CSV temporales
├── test_navegador.py       # Tests con mocking de Selenium
├── test_extractor.py       # Tests con mocking de WebDriver
└── conftest.py             # Fixtures compartidos
```

Ejemplo de test con mocking:

```python
# tests/test_gestor_csv.py
import pytest
from pathlib import Path
from Controller.gestor_csv import GestorCSV

def test_leer_registros_valido(tmp_path):
    csv_file = tmp_path / "input.csv"
    csv_file.write_text(
        "tipo_identificacion,numero_identificacion\n"
        "CC,1234567890\n"
        "TI,9876543210\n",
        encoding="utf-8-sig"
    )
    registros = GestorCSV.leer_registros(csv_file)
    assert len(registros) == 2
    assert registros[0]["tipo_identificacion"] == "CC"
```

---

## 6. Estrategia Anti-Detección

El portal ADRES tiene mecanismos para detectar automatización. El bot implementa varias capas:

### 6.1 Navegador (`navegador.py`)

| Técnica | Código |
|---|---|
| Ocultar `navigator.webdriver` | `Object.defineProperty(navigador, 'webdriver', { get: () => undefined })` |
| Falsificar plugins | `navigator.plugins → [1,2,3,4,5]` |
| Falsificar idiomas | `navigator.languages → ['es-ES', 'es', 'en-US', 'en']` |
| Desactivar AutomationControlled | `--disable-blink-features=AutomationControlled` |
| User Agent realista | Chrome 120 en Windows |
| Resolución fija | `--window-size=1920,1080` |

### 6.2 Formulario (`extractor.py`)

- Usa `execute_script()` en lugar de `send_keys()` o `click()` de Selenium — evita detección a nivel de WebDriver
- Dispara eventos nativos del DOM (`change`, `input`) para activar listeners del portal
- `time.sleep()` estratégicos entre acciones para simular comportamiento humano

### 6.3 Captcha

Si se detecta reCAPTCHA, el bot pausa y espera resolución manual:

```
⚠  reCAPTCHA DETECTADO
   Por favor, resuelva el captcha en el navegador.
   Presione ENTER cuando haya completado el captcha...
```

---

## 7. Manejo de Errores

### 7.1 Jerarquía de Excepciones Capturadas

```
extractor.consultar()
  ├── TimeoutException       → "ERROR: Timeout - ..." (log error, continúa)
  ├── InvalidSessionIdException → relanzada para que main.py la maneje
  ├── NoSuchElementException → warning en tabla específica
  ├── WebDriverException     → relanzada desde navegador.py
  └── Exception genérico     → "ERROR: {mensaje}" (log error con traceback)

main.py
  ├── KeyboardInterrupt      → código 130, guarda resultados parciales
  ├── Exception genérico     → código 1, log fatal con exc_info=True
  └── finally:
        ├─ guardar resultados finales
        └─ cerrar navegador
```

### 7.2 Códigos de Salida

| Código | Significado |
|---|---|
| 0 | Éxito completo |
| 1 | Error fatal o sin registros |
| 130 | Interrupción por usuario (Ctrl+C) |

---

## 8. Debugging

### 8.1 Logs

- **Consola en tiempo real**: colores por nivel, formato `NIVEL | mensaje`
- **Archivo**: `logs/adres_bot_YYYYMMDD.log` con formato completo
- Para ver logs detallados, cambiar nivel a `DEBUG`:

```python
# En logger.py
return configurar_logger(nombre, logging.DEBUG, archivo_log)
```

### 8.2 Modo Headless

```python
HEADLESS = False  # Ver el navegador en acción (útil para debug)
HEADLESS = True   # Ejecución silenciosa en segundo plano
```

### 8.3 Errores Comunes

| Error | Causa | Solución |
|---|---|---|
| `session deleted as the browser has closed the connection` | Chrome se cerró inesperadamente | El bot reintenta automáticamente |
| `Message: invalid session id` | Sesión expirada | Reintento automático (1 vez) |
| `Nueva ventana no apareció` | Timeout o captcha | Aumentar `TIEMPO_ESPERA_VENTANA` o resolver captcha manual |
| `Tablas no encontradas` | Portal cambió estructura | Verificar `Selectores` en `config.py` |
| `WebDriverException: chrome not reachable` | Chrome no instalado o versión incompatible | Actualizar Chrome y probar de nuevo |

### 8.4 Probar con un Solo Registro

```python
# Temporal en main.py
ARCHIVO_ENTRADA = BASE_DIR / "Docs" / "test_unico.csv"
# Contenido: tipo_identificacion,numero_identificacion
# CC,1234567890
```

---

## 9. Convenciones de Código

### 9.1 Estilo

- **Python**: PEP 8 (seguir estilo existente del proyecto)
- **Docstrings**: Formato Google-style (ya usado en el código)
- **Nombres**: `snake_case` para funciones/variables, `PascalCase` para clases, `MAYUSCULAS` para constantes
- **Idioma**: Código en español (nombres de clases, métodos, variables, comentarios)

### 9.2 Estructura de un Módulo

```python
"""
Docstring del módulo: descripción breve
"""
import ...

from .modulo import ...

logger = obtener_logger(__name__)


class MiClase:
    """Descripción de la clase"""
    
    def metodo(self, parametro: str) -> bool:
        """
        Descripción del método.
        
        Args:
            parametro: Descripción del parámetro
        
        Returns:
            Descripción del valor de retorno
        """
        ...


def funcion_auxiliar():
    """Función helper"""
    ...
```

### 9.3 Buenas Prácticas

- **No** hardcodear rutas, URLs, tiempos o selectores — usar `config.py`
- No agregar comentarios innecesarios ("código que se explica solo")
- Usar type hints en todos los métodos públicos
- Capturar excepciones específicas, no `Exception` genérica
- Usar `logger` en lugar de `print()` (excepto en banners de UI)
- Los métodos privados (`_metodo`) no requieren docstring extenso si son triviales

---

## 10. Problemas Conocidos

### 10.1 Críticos

| Problema | Detalle | Solución |
|---|---|---|
| `BASE_DIR` hardcodeado | `config.py:8` apunta a `F:\adres_bot_proyecto` que no existe | Usar `Path(__file__).resolve().parent.parent` o configurar ruta real |
| Rutas frágiles | `../Docs/` depende de `BASE_DIR` | Factorizar a `BASE_DIR / "Docs" / ...` |

### 10.2 Portal ADRES

| Problema | Impacto |
|---|---|
| Cambio en IDs de elementos HTML | `Selectores` quedaría obsoleto — actualizar `config.py` |
| Cambio en URL de resultados | `_validar_url_resultados()` fallaría |
| Nuevo mecanismo anti-bot | Podría requerir nuevas técnicas de anti-detección |

### 10.3 Arquitectura

| Problema | Recomendación |
|---|---|
| Sin variables de entorno | Implementar `python-dotenv` |
| Sin tests automatizados | Agregar `pytest` + `pytest-mock` |
| reCAPTCHA manual | Evaluar 2Captcha, Anti-Captcha |
| Sin CI/CD | GitHub Actions con `ruff`, `mypy` |
| Sin Docker | Dockerizar con Chrome + Python |

---

## Referencias

- [Portal ADRES — Consulte su EPS](https://www.adres.gov.co/consulte-su-eps)
- [Selenium Python Bindings](https://selenium-python.readthedocs.io/)
- [webdriver-manager](https://pypi.org/project/webdriver-manager/)
- [Chrome DevTools Protocol (CDP)](https://chromedevtools.github.io/devtools-protocol/)
