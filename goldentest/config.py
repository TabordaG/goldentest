"""Carrega a configuração (config/tolerancias.yaml), com valores padrão."""
import copy
from pathlib import Path
import yaml

from .modelos import RAIZ
from . import modelos
PADRAO = RAIZ / "config" / "tolerancias.yaml"


def USUARIO():
    return modelos.pasta_dados() / "config.yaml"


def salvar_usuario(ajustes):
    """Guarda os ajustes da interface (só o que difere do padrão do projeto)."""
    USUARIO().parent.mkdir(parents=True, exist_ok=True)
    USUARIO().write_text(yaml.safe_dump(ajustes, allow_unicode=True, sort_keys=False), encoding="utf-8")


def padrao():
    return yaml.safe_load(PADRAO.read_text(encoding="utf-8"))


def _mesclar(base, novo):
    for k, v in (novo or {}).items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _mesclar(base[k], v)
        else:
            base[k] = v
    return base


def carregar(caminho=None, usuario=True, **sobrepor):
    """Padrão do projeto + ajustes salvos pela interface (usuario=False ignora esses ajustes) + arquivo + sobrepor."""
    cfg = yaml.safe_load(PADRAO.read_text(encoding="utf-8"))
    if usuario and USUARIO().exists():                                  # ajustes salvos pela interface
        _mesclar(cfg, yaml.safe_load(USUARIO().read_text(encoding="utf-8")))
    if caminho:
        _mesclar(cfg, yaml.safe_load(Path(caminho).read_text(encoding="utf-8")))
    _mesclar(cfg, sobrepor)
    if cfg.get("modelo") in (None, "", "modelos/v5_etapa2.onnx", "modelos/v5_etapa2.pt"):    # padrão: o modelo gerenciado
        cfg["modelo"] = str(modelos.caminho("yolo"))
    elif not Path(cfg["modelo"]).is_absolute():
        cfg["modelo"] = str(RAIZ / cfg["modelo"])
    return copy.deepcopy(cfg)
