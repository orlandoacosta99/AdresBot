"""
Gestión del navegador Chrome para el Bot ADRES
"""
from typing import Optional
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import WebDriverException
from webdriver_manager.chrome import ChromeDriverManager

from .logger import obtener_logger

logger = obtener_logger(__name__)


class NavegadorADRES:
    """
    Gestor del navegador Chrome para automatización.
    
    Maneja la configuración, creación y gestión del ciclo de vida
    del navegador Chrome/Chromium.
    """
    
    def __init__(self, headless: bool = False):
        """
        Inicializa el gestor del navegador.
        
        Args:
            headless: Si True, ejecuta Chrome sin interfaz gráfica
        """
        self.headless = headless
        self.driver: Optional[webdriver.Chrome] = None
        self._ventana_principal: Optional[str] = None
    
    def crear(self) -> webdriver.Chrome:
        """
        Crea y configura una instancia del navegador Chrome.
        
        Returns:
            Instancia de Chrome WebDriver configurada
            
        Raises:
            WebDriverException: Si no se puede crear el navegador
        """
        try:
            logger.info("Configurando navegador Chrome...")
            opciones = self._configurar_opciones()
            servicio = Service(ChromeDriverManager().install())
            
            self.driver = webdriver.Chrome(service=servicio, options=opciones)
            self._aplicar_configuracion_antidetencion()
            self._ventana_principal = self.driver.current_window_handle
            
            logger.info("✓ Navegador iniciado correctamente")
            return self.driver
            
        except WebDriverException as e:
            logger.error(f"Error al crear navegador: {e}")
            raise
    
    def _configurar_opciones(self) -> Options:
        """Configura las opciones de Chrome"""
        opciones = Options()
        
        # Modo headless
        if self.headless:
            opciones.add_argument("--headless=new")
            logger.debug("Modo headless activado")
        
        # Opciones de rendimiento y seguridad
        opciones.add_argument("--no-sandbox")
        opciones.add_argument("--disable-dev-shm-usage")
        opciones.add_argument("--disable-blink-features=AutomationControlled")
        opciones.add_argument("--window-size=1920,1080")
        opciones.add_argument("--disable-gpu")
        opciones.add_argument("--disable-extensions")
        
        # Desactivar detección de automatización
        opciones.add_experimental_option("excludeSwitches", ["enable-automation"])
        opciones.add_experimental_option("useAutomationExtension", False)
        
        # User agent
        opciones.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
        
        return opciones
    
    def _aplicar_configuracion_antidetencion(self):
        """Aplica configuración para evitar detección como bot"""
        if not self.driver:
            return
        
        # Ocultar webdriver
        self.driver.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {
                "source": """
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined
                    });
                """
            },
        )
        
        # Plugins y lenguajes
        self.driver.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {
                "source": """
                    Object.defineProperty(navigator, 'plugins', {
                        get: () => [1, 2, 3, 4, 5]
                    });
                    Object.defineProperty(navigator, 'languages', {
                        get: () => ['es-ES', 'es', 'en-US', 'en']
                    });
                """
            },
        )
    
    @property
    def ventana_principal(self) -> Optional[str]:
        """Retorna el handle de la ventana principal"""
        return self._ventana_principal
    
    def cerrar(self):
        """Cierra el navegador de forma segura"""
        if self.driver:
            try:
                logger.info("Cerrando navegador...")
                self.driver.quit()
                logger.info("✓ Navegador cerrado")
            except Exception as e:
                logger.warning(f"Error al cerrar navegador: {e}")
            finally:
                self.driver = None
                self._ventana_principal = None
    
    def __enter__(self):
        """Context manager: entrada"""
        self.crear()
        return self.driver
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager: salida"""
        self.cerrar()
