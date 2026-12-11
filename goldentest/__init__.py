"""GoldenTest: verifica se a tela do app segue o design do Figma."""
__version__ = "0.5.0"

from .nucleo import comparar_telas
from .config import carregar as carregar_config

__all__ = ["comparar_telas", "carregar_config", "__version__"]
