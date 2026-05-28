"""
Manejo de archivos CSV para el Bot ADRES
"""
import csv
from pathlib import Path
from typing import List, Dict

from .config import TIPOS_DOCUMENTO, COLUMNAS_PRIORITARIAS
from .logger import obtener_logger

logger = obtener_logger(__name__)


class GestorCSV:
    """Gestor para leer y escribir archivos CSV"""
    
    @staticmethod
    def leer_registros(ruta_archivo: Path) -> List[Dict[str, str]]:
        """
        Lee el archivo CSV de entrada y retorna lista de registros válidos.
        
        Args:
            ruta_archivo: Ruta al archivo CSV de entrada
        
        Returns:
            Lista de diccionarios con tipo y número de identificación
        
        Raises:
            FileNotFoundError: Si el archivo no existe
            ValueError: Si el archivo no tiene el formato correcto
        """
        if not ruta_archivo.exists():
            raise FileNotFoundError(f"Archivo no encontrado: {ruta_archivo}")
        
        registros = []
        filas_invalidas = 0
        
        logger.info(f"Leyendo archivo: {ruta_archivo}")
        
        with open(ruta_archivo, "r", encoding="utf-8-sig") as f:
            lector = csv.DictReader(f)
            
            # Validar columnas requeridas
            if not {"tipo_identificacion", "numero_identificacion"}.issubset(lector.fieldnames or []):
                raise ValueError(
                    "El archivo CSV debe contener las columnas: "
                    "'tipo_identificacion' y 'numero_identificacion'"
                )
            
            for num_fila, fila in enumerate(lector, start=2):  # start=2 porque row 1 es header
                tipo = fila.get("tipo_identificacion", "").strip().upper()
                numero = fila.get("numero_identificacion", "").strip()
                
                # Validar que no estén vacíos
                if not tipo or not numero:
                    logger.warning(f"Fila {num_fila} incompleta: {fila}")
                    filas_invalidas += 1
                    continue
                
                # Normalizar tipo de documento
                codigo_tipo = TIPOS_DOCUMENTO.get(tipo, tipo)
                
                if codigo_tipo not in TIPOS_DOCUMENTO.values():
                    logger.warning(
                        f"Fila {num_fila}: Tipo '{tipo}' no reconocido, "
                        f"se usará como está: '{codigo_tipo}'"
                    )
                
                registros.append({
                    "tipo_identificacion": codigo_tipo,
                    "numero_identificacion": numero,
                })
        
        logger.info(
            f"✓ {len(registros)} registros válidos leídos "
            f"({filas_invalidas} filas inválidas ignoradas)"
        )
        
        return registros
    
    @staticmethod
    def guardar_resultados(resultados: List[Dict[str, str]], ruta_salida: Path):
        """
        Guarda los resultados en un archivo CSV.
        
        Args:
            resultados: Lista de diccionarios con los resultados
            ruta_salida: Ruta donde guardar el archivo CSV
        """
        if not resultados:
            logger.warning("No hay resultados para guardar")
            return
        
        # Recopilar todas las columnas únicas
        todas_columnas = set()
        for resultado in resultados:
            todas_columnas.update(resultado.keys())
        
        # Ordenar columnas: prioritarias primero, luego el resto alfabéticamente
        columnas_ordenadas = []
        for col in COLUMNAS_PRIORITARIAS:
            if col in todas_columnas:
                columnas_ordenadas.append(col)
                todas_columnas.remove(col)
        
        # Agregar columnas restantes ordenadas
        columnas_ordenadas.extend(sorted(todas_columnas))
        
        # Crear directorio si no existe
        ruta_salida.parent.mkdir(parents=True, exist_ok=True)
        
        # Escribir CSV
        with open(ruta_salida, "w", newline="", encoding="utf-8-sig") as f:
            escritor = csv.DictWriter(f, fieldnames=columnas_ordenadas)
            escritor.writeheader()
            escritor.writerows(resultados)
        
        logger.info(f"✓ {len(resultados)} resultados guardados en: {ruta_salida}")
    
    @staticmethod
    def validar_archivo_entrada(ruta_archivo: Path) -> bool:
        """
        Valida que el archivo de entrada exista y tenga el formato correcto.
        
        Args:
            ruta_archivo: Ruta al archivo a validar
        
        Returns:
            True si el archivo es válido, False en caso contrario
        """
        try:
            if not ruta_archivo.exists():
                logger.error(f"Archivo no encontrado: {ruta_archivo}")
                return False
            
            with open(ruta_archivo, "r", encoding="utf-8-sig") as f:
                lector = csv.DictReader(f)
                
                if not lector.fieldnames:
                    logger.error("El archivo CSV está vacío")
                    return False
                
                if not {"tipo_identificacion", "numero_identificacion"}.issubset(lector.fieldnames):
                    logger.error(
                        "El archivo debe contener las columnas: "
                        "'tipo_identificacion' y 'numero_identificacion'"
                    )
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validando archivo: {e}")
            return False
