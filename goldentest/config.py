"""Carrega a configuração (config/tolerancias.yaml), com valores padrão."""
import copy
from pathlib import Path
import yaml

RAIZ = Path(__file__).resolve().parent.parent
PADRAO = RAIZ / "config" / "tolerancias.yaml"


def _mesclar(base, novo):
    for k, v in (novo or {}).items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _mesclar(base[k], v)
        else:
            base[k] = v
    return base


def carregar(caminho=None, **sobrepor):
    cfg = yaml.safe_load(PADRAO.read_text(encoding="utf-8"))
    if caminho:
        _mesclar(cfg, yaml.safe_load(Path(caminho).read_text(encoding="utf-8")))
    _mesclar(cfg, sobrepor)
    modelo = Path(cfg["modelo"])
    if not modelo.is_absolute():
        cfg["modelo"] = str(RAIZ / modelo)
    return copy.deepcopy(cfg)
