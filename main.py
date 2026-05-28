"""
Bot de Consulta ADRES - Extracción Automática de Datos
======================================================

Automatiza la consulta de afiliación a EPS en el sistema ADRES.

Características:
- Manejo robusto de ventanas emergentes
- Extracción de datos de múltiples tablas
- Guardado incremental de progreso
- Logging estructurado
- Manejo de errores completo

Autor: Orlando Acosta
Versión: 2.0 - Mejorada
"""

import sys
import time
from pathlib import Path
from typing import List, Dict
from datetime import datetime

from selenium.common.exceptions import InvalidSessionIdException

# Importar módulos del bot
from Controller.config import (
    ARCHIVO_ENTRADA,
    ARCHIVO_SALIDA,
    PAUSA_ENTRE_CONSULTAS,
    GUARDAR_CADA,
    HEADLESS,
)
from Controller.logger import obtener_logger
from Controller.navegador import NavegadorADRES
from Controller.extractor import ExtractorADRES
from Controller.gestor_csv import GestorCSV

logger = obtener_logger(__name__)


class BotADRES:
    """
    Bot principal para automatizar consultas en ADRES.
    
    Coordina el proceso completo:
    1. Lectura de archivo de entrada
    2. Inicialización del navegador
    3. Consultas iterativas
    4. Guardado de resultados
    """
    
    def __init__(
        self,
        archivo_entrada: Path,
        archivo_salida: Path,
        headless: bool = False
    ):
        """
        Inicializa el bot.
        
        Args:
            archivo_entrada: Ruta al CSV con los registros a consultar
            archivo_salida: Ruta donde guardar los resultados
            headless: Si True, ejecuta sin interfaz gráfica
        """
        self.archivo_entrada = archivo_entrada
        self.archivo_salida = archivo_salida
        self.headless = headless
        
        self.navegador_gestor = NavegadorADRES(headless=headless)
        self.gestor_csv = GestorCSV()
        
        self.registros: List[Dict[str, str]] = []
        self.resultados: List[Dict[str, str]] = []
    
    def ejecutar(self):
        """Ejecuta el proceso completo de consultas"""
        try:
            self._mostrar_banner()
            
            # Validar y leer archivo de entrada
            if not self._validar_entrada():
                return 1
            
            self._cargar_registros()
            
            if not self.registros:
                logger.error("No hay registros válidos para procesar")
                return 1
            
            # Iniciar navegador
            driver = self.navegador_gestor.crear()
            extractor = ExtractorADRES(
                driver,
                self.navegador_gestor.ventana_principal
            )
            
            # Procesar consultas
            self._procesar_consultas(extractor)
            
            # Mostrar resumen
            self._mostrar_resumen()
            
            return 0
            
        except KeyboardInterrupt:
            logger.warning("\n⚠ Proceso interrumpido por el usuario (Ctrl+C)")
            return 130
        except Exception as e:
            logger.error(f"Error fatal: {e}", exc_info=True)
            return 1
        finally:
            # Guardar resultados finales
            if self.resultados:
                logger.info("Guardando resultados finales...")
                self.gestor_csv.guardar_resultados(self.resultados, self.archivo_salida)
            
            # Cerrar navegador
            self.navegador_gestor.cerrar()
    
    def _mostrar_banner(self):
        """Muestra el banner inicial"""
        print()
        print("=" * 70)
        print("  BOT DE CONSULTA ADRES - Extracción Automática")
        print("=" * 70)
        print(f"  Fecha:    {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Entrada:  {self.archivo_entrada}")
        print(f"  Salida:   {self.archivo_salida}")
        print(f"  Modo:     {'Headless' if self.headless else 'Con interfaz'}")
        print("=" * 70)
        print()
    
    def _validar_entrada(self) -> bool:
        """Valida el archivo de entrada"""
        logger.info("Validando archivo de entrada...")
        return self.gestor_csv.validar_archivo_entrada(self.archivo_entrada)
    
    def _cargar_registros(self):
        """Carga los registros del archivo CSV"""
        logger.info("Cargando registros...")
        self.registros = self.gestor_csv.leer_registros(self.archivo_entrada)
        logger.info(f"📋 {len(self.registros)} registros cargados para consultar")
    
    def _procesar_consultas(self, extractor: ExtractorADRES):
        """
        Procesa todas las consultas iterativamente.

        Args:
            extractor: Instancia del extractor configurada
        """
        total = len(self.registros)

        for i, registro in enumerate(self.registros, start=1):
            tipo = registro["tipo_identificacion"]
            numero = registro["numero_identificacion"]

            self._mostrar_progreso(i, total, tipo, numero)

            es_primera = (i == 1)

            # Intentar consulta; si la sesión murió, recrear navegador y reintentar
            for intento in range(2):
                try:
                    resultado = extractor.consultar(tipo, numero, es_primera or intento > 0)
                    break
                except InvalidSessionIdException:
                    if intento == 0:
                        logger.warning("Sesión del navegador perdida. Recreando navegador...")
                        try:
                            self.navegador_gestor.cerrar()
                        except Exception:
                            pass
                        driver = self.navegador_gestor.crear()
                        extractor = ExtractorADRES(driver, self.navegador_gestor.ventana_principal)
                    else:
                        logger.error("No se pudo recuperar la sesión del navegador")
                        resultado = {
                            "TIPO_CONSULTA": tipo,
                            "NUMERO_CONSULTA": numero,
                            "ESTADO_CONSULTA": "ERROR: Sesión perdida",
                            "TIMESTAMP": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                        }

            self.resultados.append(resultado)

            # Guardar progreso incremental
            if i % GUARDAR_CADA == 0:
                logger.info(f"💾 Guardando progreso ({i}/{total} consultas)...")
                self.gestor_csv.guardar_resultados(self.resultados, self.archivo_salida)

            # Pausa entre consultas (excepto en la última)
            if i < total:
                logger.debug(f"⏳ Pausa de {PAUSA_ENTRE_CONSULTAS}s...")
                time.sleep(PAUSA_ENTRE_CONSULTAS)
    
    def _mostrar_progreso(self, actual: int, total: int, tipo: str, numero: str):
        """Muestra el progreso de la consulta actual"""
        print()
        print("─" * 60)
        print(f"  Consulta {actual}/{total}: {tipo} - {numero}")
        print("─" * 60)
    
    def _mostrar_resumen(self):
        """Muestra el resumen final de la ejecución"""
        exitosas = sum(
            1 for r in self.resultados
            if r.get("ESTADO_CONSULTA") == "EXITOSA"
        )
        errores = len(self.resultados) - exitosas
        
        print()
        print("=" * 70)
        print("  RESUMEN FINAL")
        print("=" * 70)
        print(f"  Total:       {len(self.resultados)}")
        print(f"  ✓ Exitosas:  {exitosas} ({exitosas/len(self.resultados)*100:.1f}%)")
        print(f"  ✘ Errores:   {errores} ({errores/len(self.resultados)*100:.1f}%)")
        print(f"  Archivo:     {self.archivo_salida}")
        print("=" * 70)
        print()
        
        logger.info("✓ Proceso finalizado correctamente")


def main():
    """Función principal de entrada"""
    bot = BotADRES(
        archivo_entrada=ARCHIVO_ENTRADA,
        archivo_salida=ARCHIVO_SALIDA,
        headless=HEADLESS
    )
    
    codigo_salida = bot.ejecutar()
    sys.exit(codigo_salida)


if __name__ == "__main__":
    main()