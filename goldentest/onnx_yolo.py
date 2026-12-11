"""YOLO em ONNX (onnxruntime), sem PyTorch nem ultralytics.

Reproduz o predict do ultralytics: letterbox retangular (múltiplo de 32, cinza 114), RGB/255,
NMS por classe (IoU 0,5, até 300 caixas) e volta das caixas para os pixels da imagem original.
"""
from functools import lru_cache
import numpy as np
import cv2


@lru_cache(maxsize=2)
def sessao(caminho):
    import onnxruntime as ort
    prov = [p for p in ("CUDAExecutionProvider", "CPUExecutionProvider") if p in ort.get_available_providers()]
    return ort.InferenceSession(str(caminho), providers=prov)


def _letterbox(img, tamanho, passo=32):
    h, w = img.shape[:2]
    r = min(tamanho / h, tamanho / w)
    nw, nh = max(round(w * r), 1), max(round(h * r), 1)
    dw, dh = ((tamanho - nw) % passo) / 2, ((tamanho - nh) % passo) / 2
    if (nw, nh) != (w, h):
        img = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    top, bottom, left, right = round(dh - 0.1), round(dh + 0.1), round(dw - 0.1), round(dw + 0.1)
    img = cv2.copyMakeBorder(img, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114, 114, 114))
    return img, nw / w, nh / h, left, top


def _nms(caixas, notas, iou):
    """NMS guloso clássico. Devolve os índices mantidos, do mais confiante ao menos."""
    x1, y1, x2, y2 = caixas.T
    area = (x2 - x1) * (y2 - y1)
    ordem = notas.argsort()[::-1]
    fica = []
    while ordem.size:
        i = ordem[0]
        fica.append(i)
        xx1, yy1 = np.maximum(x1[i], x1[ordem[1:]]), np.maximum(y1[i], y1[ordem[1:]])
        xx2, yy2 = np.minimum(x2[i], x2[ordem[1:]]), np.minimum(y2[i], y2[ordem[1:]])
        inter = np.clip(xx2 - xx1, 0, None) * np.clip(yy2 - yy1, 0, None)
        ordem = ordem[1:][inter / (area[i] + area[ordem[1:]] - inter + 1e-9) <= iou]
    return np.array(fica, dtype=int)


def prever(caminho, img_bgr, imgsz=800, conf=0.25, iou=0.5, max_det=300):
    """Devolve (caixas xyxy em pixels de img_bgr, classes, confianças) — como r.boxes do ultralytics."""
    H, W = img_bgr.shape[:2]
    lb, gx, gy, px, py = _letterbox(img_bgr, imgsz)
    x = np.ascontiguousarray(lb[:, :, ::-1].transpose(2, 0, 1))[None].astype(np.float32) / 255.0
    s = sessao(caminho)
    saida = s.run(None, {s.get_inputs()[0].name: x})[0][0].T      # (N, 4 + classes)
    notas = saida[:, 4:]
    cls = notas.argmax(1)
    cf = notas[np.arange(len(cls)), cls]
    ok = cf > conf
    xywh, cls, cf = saida[ok, :4], cls[ok], cf[ok]
    if not len(cf):
        return np.zeros((0, 4)), np.zeros(0, int), np.zeros(0)
    if len(cf) > 30000:
        top = cf.argsort()[::-1][:30000]
        xywh, cls, cf = xywh[top], cls[top], cf[top]
    caixas = np.stack([xywh[:, 0] - xywh[:, 2] / 2, xywh[:, 1] - xywh[:, 3] / 2,
                       xywh[:, 0] + xywh[:, 2] / 2, xywh[:, 1] + xywh[:, 3] / 2], 1)
    fica = _nms(caixas + cls[:, None] * 7680.0, cf, iou)[:max_det]
    caixas, cls, cf = caixas[fica], cls[fica], cf[fica]
    caixas[:, [0, 2]] = ((caixas[:, [0, 2]] - px) / gx).clip(0, W)
    caixas[:, [1, 3]] = ((caixas[:, [1, 3]] - py) / gy).clip(0, H)
    return caixas, cls, cf
