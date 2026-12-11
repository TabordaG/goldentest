"""Etapa 2: detecta os componentes de interface com o YOLO (modelo V5)."""
from functools import lru_cache
from .tipos import Componente, CLASSES


@lru_cache(maxsize=2)
def _modelo(caminho):
    from ultralytics import YOLO
    return YOLO(caminho)


def _iou(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    i = max(0, x2 - x1) * max(0, y2 - y1)
    return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i + 1e-9)


def detectar(img_bgr, cfg, conf=None):
    """Lista de Componente (caixas em pixels de img_bgr), sem duplicatas entre classes."""
    r = _modelo(cfg["modelo"]).predict(img_bgr, imgsz=cfg["imgsz"], conf=conf or cfg["conf_minima"],
                                       verbose=False)[0]
    comps = [Componente(caixa=[float(v) for v in b], classe=CLASSES[int(c)], conf=float(p))
             for b, c, p in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist())]
    comps.sort(key=lambda c: -c.conf)
    unicos = []
    for c in comps:                       # a mesma caixa com duas classes: fica a mais confiante
        if all(_iou(c.caixa, u.caixa) < 0.7 for u in unicos):
            unicos.append(c)
    return unicos
