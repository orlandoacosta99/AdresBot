"""
Extractor de datos de la página de ADRES
"""
import time
from typing import Dict, Optional, List
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    WebDriverException,
    InvalidSessionIdException,
)

from .config import (
    URL_CONSULTA,
    TIEMPO_ESPERA,
    TIEMPO_ESPERA_VENTANA,
    TIEMPO_CARGA_IFRAME,
    TIEMPO_CARGA_FORMULARIO,
    Selectores,
)
from .logger import obtener_logger

logger = obtener_logger(__name__)


class EstadoConsulta:
    """Estados posibles de una consulta"""
    EXITOSA = "EXITOSA"
    ERROR_TIPO_DOC = "ERROR: No se pudo seleccionar tipo de documento"
    ERROR_NUMERO = "ERROR: No se pudo ingresar número"
    ERROR_ENVIO = "ERROR: No se pudo enviar formulario"
    ERROR_VENTANA = "ERROR: Nueva ventana no apareció"
    ERROR_URL = "ERROR: URL inesperada"
    ERROR_TABLAS = "ERROR: Tablas no encontradas"
    ERROR_RECAPTCHA = "ERROR: reCAPTCHA detectado"
    ERROR_GENERICO = "ERROR"


class ExtractorADRES:
    """
    Extractor de datos de la página de consulta ADRES.
    
    Maneja la navegación, llenado de formularios, manejo de ventanas
    emergentes y extracción de datos.
    """
    
    def __init__(self, driver: webdriver.Chrome, ventana_principal: str):
        """
        Inicializa el extractor.
        
        Args:
            driver: Instancia de WebDriver
            ventana_principal: Handle de la ventana principal
        """
        self.driver = driver
        self.ventana_principal = ventana_principal
    
    def consultar(
        self,
        tipo_doc: str,
        numero_doc: str,
        es_primera: bool = False
    ) -> Dict[str, str]:
        """
        Realiza una consulta completa: navegar, llenar, extraer y cerrar.
        
        Args:
            tipo_doc: Tipo de documento (CC, TI, CE, etc.)
            numero_doc: Número de documento
            es_primera: Si es la primera consulta (navega desde inicio)
        
        Returns:
            Diccionario con los datos extraídos y estado de la consulta
        """
        resultado = self._crear_resultado_base(tipo_doc, numero_doc)
        ventana_resultados = None
        
        try:
            # 1. Navegar a la página
            self._navegar_pagina(es_primera)
            
            # 2. Acceder al iframe y llenar formulario
            ventanas_antes = len(self.driver.window_handles)
            exito_formulario = self._llenar_formulario(tipo_doc, numero_doc)
            
            if not exito_formulario:
                return resultado
            
            # 3. Esperar y cambiar a nueva ventana
            ventana_resultados = self._esperar_nueva_ventana(ventanas_antes)
            
            if not ventana_resultados:
                resultado["ESTADO_CONSULTA"] = EstadoConsulta.ERROR_VENTANA
                return resultado
            
            # 4. Validar URL de resultados
            if not self._validar_url_resultados():
                resultado["ESTADO_CONSULTA"] = EstadoConsulta.ERROR_URL
                return resultado
            
            # 5. Extraer datos
            datos = self._extraer_datos()
            resultado.update(datos)
            
            if datos:
                resultado["ESTADO_CONSULTA"] = EstadoConsulta.EXITOSA
                logger.info("✓ Datos extraídos correctamente")
            else:
                resultado["ESTADO_CONSULTA"] = EstadoConsulta.ERROR_TABLAS
            
        except TimeoutException as e:
            resultado["ESTADO_CONSULTA"] = f"{EstadoConsulta.ERROR_GENERICO}: Timeout - {e}"
            logger.error(f"Timeout en consulta: {e}")
        except InvalidSessionIdException:
            raise
        except Exception as e:
            resultado["ESTADO_CONSULTA"] = f"{EstadoConsulta.ERROR_GENERICO}: {str(e)}"
            logger.error(f"Error en consulta: {e}", exc_info=True)
        finally:
            # Limpiar: cerrar ventana de resultados y volver a principal
            self._limpiar_ventanas(ventana_resultados)
        
        return resultado
    
    def _crear_resultado_base(self, tipo_doc: str, numero_doc: str) -> Dict[str, str]:
        """Crea la estructura base del resultado"""
        return {
            "TIPO_CONSULTA": tipo_doc,
            "NUMERO_CONSULTA": numero_doc,
            "ESTADO_CONSULTA": EstadoConsulta.ERROR_GENERICO,
            "TIMESTAMP": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def _navegar_pagina(self, es_primera: bool):
        """Navega a la página de consulta"""
        if es_primera:
            logger.info("→ Navegando a página inicial...")
            tiempo_espera = TIEMPO_CARGA_IFRAME
        else:
            logger.debug("→ Recargando formulario...")
            tiempo_espera = TIEMPO_CARGA_FORMULARIO
        
        self.driver.get(URL_CONSULTA)
        time.sleep(tiempo_espera)
    
    def _llenar_formulario(self, tipo_doc: str, numero_doc: str) -> bool:
        """
        Llena el formulario de consulta dentro del iframe.
        
        Returns:
            True si se llenó correctamente, False si hubo error
        """
        try:
            # Acceder al iframe
            logger.debug("→ Accediendo al iframe...")
            iframe = WebDriverWait(self.driver, TIEMPO_ESPERA).until(
                EC.presence_of_element_located((By.ID, Selectores.IFRAME_PRINCIPAL))
            )
            self.driver.switch_to.frame(iframe)
            
            # Esperar que cargue el formulario
            WebDriverWait(self.driver, TIEMPO_ESPERA).until(
                EC.presence_of_element_located((By.ID, Selectores.TIPO_DOC))
            )
            time.sleep(TIEMPO_CARGA_FORMULARIO)
            
            # Llenar tipo de documento
            if not self._seleccionar_tipo_documento(tipo_doc):
                self.driver.switch_to.default_content()
                return False
            
            # Llenar número de documento
            if not self._ingresar_numero_documento(numero_doc):
                self.driver.switch_to.default_content()
                return False
            
            # Hacer clic en consultar
            if not self._enviar_formulario():
                self.driver.switch_to.default_content()
                return False
            
            # Volver al contexto principal
            self.driver.switch_to.default_content()
            return True
            
        except Exception as e:
            logger.error(f"Error llenando formulario: {e}")
            self.driver.switch_to.default_content()
            return False
    
    def _seleccionar_tipo_documento(self, tipo_doc: str) -> bool:
        """Selecciona el tipo de documento en el dropdown"""
        script = f"""
        var select = document.getElementById('{Selectores.TIPO_DOC}');
        if (select) {{
            select.value = '{tipo_doc}';
            select.dispatchEvent(new Event('change', {{ bubbles: true }}));
            return true;
        }}
        return false;
        """
        
        resultado = self.driver.execute_script(script)
        if resultado:
            logger.debug(f"  ✓ Tipo: {tipo_doc}")
            time.sleep(3)  # Esperar actualización del formulario
            return True
        else:
            logger.error("  ✘ No se pudo seleccionar tipo de documento")
            return False
    
    def _ingresar_numero_documento(self, numero_doc: str) -> bool:
        """Ingresa el número de documento"""
        script = f"""
        var input = document.getElementById('{Selectores.NUM_DOC}');
        if (input) {{
            input.value = '{numero_doc}';
            input.dispatchEvent(new Event('input', {{ bubbles: true }}));
            return true;
        }}
        return false;
        """
        
        resultado = self.driver.execute_script(script)
        if resultado:
            logger.debug(f"  ✓ Número: {numero_doc}")
            time.sleep(1)
            return True
        else:
            logger.error("  ✘ No se pudo ingresar número")
            return False
    
    def _enviar_formulario(self) -> bool:
        """Hace clic en el botón de consultar"""
        script = f"""
        var boton = document.getElementById('{Selectores.BTN_CONSULTAR}');
        if (boton) {{
            boton.click();
            return true;
        }}
        return false;
        """
        
        resultado = self.driver.execute_script(script)
        if resultado:
            logger.debug("  ✓ Formulario enviado")
            return True
        else:
            logger.error("  ✘ No se pudo enviar formulario")
            return False
    
    def _esperar_nueva_ventana(self, ventanas_antes: int) -> Optional[str]:
        """
        Espera a que aparezca una nueva ventana y retorna su handle.

        Args:
            ventanas_antes: Número de ventanas antes de enviar formulario

        Returns:
            Handle de la nueva ventana o None si no apareció
        """
        logger.debug("→ Esperando nueva ventana...")

        try:
            WebDriverWait(self.driver, TIEMPO_ESPERA_VENTANA).until(
                lambda d: len(d.window_handles) > ventanas_antes
            )

            todas_ventanas = self.driver.window_handles
            logger.debug(f"  ✓ Ventanas detectadas: {len(todas_ventanas)}")

            # Encontrar la nueva ventana
            for ventana in todas_ventanas:
                if ventana != self.ventana_principal:
                    logger.debug("→ Cambiando a ventana de resultados...")
                    self.driver.switch_to.window(ventana)
                    time.sleep(2)
                    return ventana

            logger.error("  ✘ No se identificó la nueva ventana")
            return None

        except TimeoutException:
            logger.error(f"  ✘ Nueva ventana no apareció en {TIEMPO_ESPERA_VENTANA}s")
            if self._detectar_y_esperar_recaptcha():
                return self._buscar_nueva_ventana(ventanas_antes, timeout=30)
            return None
    
    def _validar_url_resultados(self) -> bool:
        """Valida que la URL sea la página de resultados"""
        url_actual = self.driver.current_url
        logger.debug(f"  → URL: {url_actual}")
        
        if "RespuestaConsulta" not in url_actual:
            logger.error(f"  ✘ URL inesperada: {url_actual}")
            return False
        
        return True
    
    def _extraer_datos(self) -> Dict[str, str]:
        """
        Extrae datos de las tablas en la página de resultados.
        
        Returns:
            Diccionario con los datos extraídos
        """
        logger.debug("→ Extrayendo datos...")
        
        # Verificar si hay iframe en la ventana de resultados
        iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
        if iframes:
            logger.debug("  → Encontrado iframe, accediendo...")
            iframe = self.driver.find_element(By.ID, Selectores.IFRAME_PRINCIPAL)
            self.driver.switch_to.frame(iframe)
        
        try:
            # Esperar tabla básica
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, Selectores.TABLA_BASICA))
            )
            
            # Extraer ambas tablas
            datos_basicos = self._extraer_tabla_basica()
            datos_afiliacion = self._extraer_tabla_afiliacion()
            
            # Combinar datos
            datos = {**datos_basicos, **datos_afiliacion}
            return datos
            
        except TimeoutException:
            logger.error("  ✘ Tablas no encontradas")
            return {}
        except Exception as e:
            logger.error(f"  ✘ Error extrayendo datos: {e}")
            return {}
    
    def _extraer_tabla_basica(self) -> Dict[str, str]:
        """Extrae datos de GridViewBasica (tabla vertical clave-valor)"""
        datos = {}
        try:
            tabla = self.driver.find_element(By.ID, Selectores.TABLA_BASICA)
            filas = tabla.find_elements(By.TAG_NAME, "tr")
            
            for fila in filas[1:]:  # Saltar header
                celdas = fila.find_elements(By.TAG_NAME, "td")
                if len(celdas) == 2:
                    columna = celdas[0].text.strip()
                    valor = celdas[1].text.strip()
                    if columna:
                        datos[columna] = valor
            
            logger.debug(f"  ✓ Básicos: {len(datos)} campos")
            
        except NoSuchElementException:
            logger.warning("  ⚠ GridViewBasica no encontrada")
        except Exception as e:
            logger.warning(f"  ⚠ Error en tabla básica: {e}")
        
        return datos
    
    def _extraer_tabla_afiliacion(self) -> Dict[str, str]:
        """Extrae datos de GridViewAfiliacion (tabla horizontal)"""
        datos = {}
        try:
            tabla = self.driver.find_element(By.ID, Selectores.TABLA_AFILIACION)
            filas = tabla.find_elements(By.TAG_NAME, "tr")
            
            if len(filas) >= 2:
                # Extraer encabezados
                encabezados = [
                    celda.text.strip()
                    for celda in filas[0].find_elements(By.TAG_NAME, "th")
                ]
                
                # Extraer valores
                valores = [
                    celda.text.strip()
                    for celda in filas[1].find_elements(By.TAG_NAME, "td")
                ]
                
                # Emparejar
                for i, encabezado in enumerate(encabezados):
                    if i < len(valores):
                        datos[encabezado] = valores[i]
            
            logger.debug(f"  ✓ Afiliación: {len(datos)} campos")
            
        except NoSuchElementException:
            logger.warning("  ⚠ GridViewAfiliacion no encontrada")
        except Exception as e:
            logger.warning(f"  ⚠ Error en tabla afiliación: {e}")
        
        return datos
    
    def _detectar_y_esperar_recaptcha(self) -> bool:
        """
        Detecta reCAPTCHA y pausa para que el usuario lo resuelva manualmente.

        Returns:
            True si se detectó reCAPTCHA (el usuario tuvo la oportunidad de resolverlo),
            False si no había reCAPTCHA.
        """
        recaptcha_encontrado = False
        try:
            # Buscar dentro del iframe
            try:
                iframe = self.driver.find_element(By.ID, Selectores.IFRAME_PRINCIPAL)
                self.driver.switch_to.frame(iframe)
                if "recaptcha" in self.driver.page_source.lower():
                    recaptcha_encontrado = True
                self.driver.switch_to.default_content()
            except Exception:
                self.driver.switch_to.default_content()

            # Buscar en la página principal
            if not recaptcha_encontrado and "recaptcha" in self.driver.page_source.lower():
                recaptcha_encontrado = True

        except Exception:
            pass

        if recaptcha_encontrado:
            logger.error("  ✘ reCAPTCHA detectado")
            print("\n" + "=" * 60)
            print("  ⚠  reCAPTCHA DETECTADO")
            print("  Por favor, resuelva el captcha en el navegador.")
            print("  Presione ENTER cuando haya completado el captcha...")
            print("=" * 60 + "\n")
            input()

        return recaptcha_encontrado

    def _buscar_nueva_ventana(self, ventanas_antes: int, timeout: int = 30) -> Optional[str]:
        """Busca una nueva ventana con el timeout indicado."""
        try:
            logger.info("→ Esperando ventana de resultados post-captcha...")
            WebDriverWait(self.driver, timeout).until(
                lambda d: len(d.window_handles) > ventanas_antes
            )
            for ventana in self.driver.window_handles:
                if ventana != self.ventana_principal:
                    self.driver.switch_to.window(ventana)
                    time.sleep(2)
                    return ventana
        except TimeoutException:
            logger.error("  ✘ Ventana no apareció después del captcha")
        return None
    
    def _limpiar_ventanas(self, ventana_resultados: Optional[str]):
        """Cierra ventana de resultados y vuelve a la principal"""
        try:
            # Cerrar ventana de resultados si existe
            if ventana_resultados and ventana_resultados in self.driver.window_handles:
                self.driver.switch_to.window(ventana_resultados)
                self.driver.close()
                logger.debug("  → Ventana de resultados cerrada")

            # Volver a ventana principal
            if self.ventana_principal in self.driver.window_handles:
                self.driver.switch_to.window(self.ventana_principal)
                logger.debug("  ✓ Vuelto a ventana principal")
        except InvalidSessionIdException:
            raise
        except Exception as e:
            logger.warning(f"Error limpiando ventanas: {e}")
