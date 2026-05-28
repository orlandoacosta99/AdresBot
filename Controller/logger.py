"""
Sistema de logging estructurado para el Bot ADRES
"""
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional


class ColoredFormatter(logging.Formatter):
    """Formateador con colores para consola"""
    
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Verde
        'WARNING': '\033[33m',  # Amarillo
        'ERROR': '\033[31m',    # Rojo
        'CRITICAL': '\033[35m', # Magenta
    }
    RESET = '\033[0m'
    
    def format(self, record):
        color = self.COLORS.get(record.levelname, self.RESET)
        record.levelname = f"{color}{record.levelname}{self.RESET}"
        return super().format(record)


def configurar_logger(
    nombre: str = "adres_bot",
    nivel: int = logging.INFO,
    archivo_log: Optional[Path] = None
) -> logging.Logger:
    """
    Configura y retorna un logger con formato estructurado.
    
    Args:
        nombre: Nombre del logger
        nivel: Nivel de logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        archivo_log: Ruta opcional para guardar logs en archivo
    
    Returns:
        Logger configurado
    """
    logger = logging.getLogger(nombre)
    logger.setLevel(nivel)
    
    # Evitar duplicar handlers
    if logger.handlers:
        return logger
    
    # Formato
    formato_consola = '%(levelname)-8s | %(message)s'
    formato_archivo = '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s'
    
    # Handler para consola con colores
    console_handler = logging.StreamHandler()
    console_handler.setLevel(nivel)
    console_handler.setFormatter(ColoredFormatter(formato_consola))
    logger.addHandler(console_handler)
    
    # Handler para archivo (opcional)
    if archivo_log:
        archivo_log.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(
            archivo_log,
            encoding='utf-8'
        )
        file_handler.setLevel(nivel)
        file_handler.setFormatter(logging.Formatter(formato_archivo))
        logger.addHandler(file_handler)
    
    return logger


def obtener_logger(nombre: str = "adres_bot") -> logging.Logger:
    """Obtiene un logger ya configurado o lo configura si no existe"""
    from .config import LOG_DIR
    
    archivo_log = LOG_DIR / f"adres_bot_{datetime.now():%Y%m%d}.log"
    return configurar_logger(nombre, logging.INFO, archivo_log)
