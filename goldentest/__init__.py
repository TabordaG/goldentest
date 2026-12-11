"""GoldenTest: verifica se a tela do app segue o design do Figma."""
from .nucleo import comparar_telas
from .config import carregar as carregar_config

__all__ = ["comparar_telas", "carregar_config"]
__version__ = "0.1.0"
