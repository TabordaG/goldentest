"""OCR: lê o texto de um componente e compara Figma × app.

Usa só o *reconhecedor* do EasyOCR (o YOLO já diz onde está cada texto), com o modelo latino
(português + inglês) guardado em modelos/ocr. Textos de várias linhas são separados por projeção horizontal.
"""
import difflib, re, unicodedata
from functools import lru_cache
from pathlib import Path
import numpy as np
import cv2

from . import modelos
TEXTUAIS = {"Texto", "Botao", "Campo", "Selecao", "Barra"}


def disponivel():
    return modelos.caminho("ocr").exists()


@lru_cache(maxsize=1)
def _leitor(gpu=True):
    import easyocr
    return easyocr.Reader(["pt", "en"], gpu=gpu, detector=False, verbose=False,
                          model_storage_directory=str(modelos.caminho("ocr").parent), download_enabled=False)


def _linhas(cinza, min_altura=6):
    """Faixas horizontais com tinta (uma por linha de texto). Devolve [(y1, y2)]."""
    fundo = np.median(np.concatenate([cinza[0], cinza[-1], cinza[:, 0], cinza[:, -1]]))
    tinta = (np.abs(cinza.astype(int) - fundo) > 40).sum(axis=1)
    tem = tinta > max(1, 0.01 * cinza.shape[1])
    faixas, ini = [], None
    for y, t in enumerate(list(tem) + [False]):
        if t and ini is None:
            ini = y
        elif not t and ini is not None:
            if y - ini >= min_altura:
                faixas.append((max(ini - 2, 0), min(y + 2, cinza.shape[0])))
            ini = None
    return faixas


def ler(img_bgr, caixa, folga=3):
    """Texto dentro de caixa [x1, y1, x2, y2] (linhas unidas por espaço) e a confiança média."""
    H, W = img_bgr.shape[:2]
    x1, y1, x2, y2 = (int(round(v)) for v in caixa)
    x1, y1, x2, y2 = max(x1 - folga, 0), max(y1 - folga, 0), min(x2 + folga, W), min(y2 + folga, H)
    if x2 - x1 < 6 or y2 - y1 < 6:
        return "", 0.0
    cinza = cv2.cvtColor(img_bgr[y1:y2, x1:x2], cv2.COLOR_BGR2GRAY)
    faixas = _linhas(cinza) or [(0, cinza.shape[0])]
    caixas = [[0, cinza.shape[1], a, b] for a, b in faixas]
    try:
        r = _leitor().recognize(cinza, horizontal_list=caixas, free_list=[], detail=1, paragraph=False)
    except Exception:
        return "", 0.0
    r = sorted(r, key=lambda t: (t[0][0][1], t[0][0][0]))
    textos = [t[1] for t in r if t[1].strip()]
    confs = [float(t[2]) for t in r if t[1].strip()]
    return " ".join(textos).strip(), (float(np.mean(confs)) if confs else 0.0)


def normalizar(t, ignorar_maiusculas=False):
    t = unicodedata.normalize("NFC", t).strip()
    t = re.sub(r"\s+", " ", t)
    return t.casefold() if ignorar_maiusculas else t


def chave(t, ignorar_maiusculas=False):
    """Forma de comparar: só letras e números, sem espaços (o OCR erra espaços e inventa símbolos)."""
    t = "".join(ch for ch in normalizar(t, ignorar_maiusculas) if ch.isalnum())
    return t


def semelhanca(a, b):
    return difflib.SequenceMatcher(None, a, b).ratio()


def comparar(img_f, caixa_f, img_a, caixa_a, cfg, exigente=False):
    """(texto_figma, texto_app, diferente?). Diferente só com leitura confiável.
    exigente=True (regiões soltas da análise residual): pede ao menos 2 caracteres e confiança 0,5."""
    tf, cf = ler(img_f, caixa_f)
    ta, ca = ler(img_a, caixa_a)
    regra = cfg.get("texto", {})
    mai = regra.get("ignorar_maiusculas", False)
    kf, ka = chave(tf, mai), chave(ta, mai)
    if kf == ka:
        return tf, ta, False
    cmin = max(regra.get("confianca_min", 0.3), 0.5 if exigente else 0)
    lidos = [(k, c) for k, c in ((kf, cf), (ka, ca)) if k]
    if any(c < cmin for _, c in lidos):
        return tf, ta, False
    if exigente and max(len(kf), len(ka)) < 2:
        return tf, ta, False
    return tf, ta, True


def estender_linha(img_bgr, caixa, lacuna=18):
    """Alarga a caixa para os lados enquanto houver letras na mesma faixa (lacunas de até `lacuna` px)."""
    H, W = img_bgr.shape[:2]
    x1, y1, x2, y2 = (int(round(v)) for v in caixa)
    y1, y2 = max(y1, 0), min(y2, H)
    if y2 - y1 < 3:
        return caixa
    g = cv2.cvtColor(img_bgr[y1:y2], cv2.COLOR_BGR2GRAY).astype(np.int16)
    fundo = np.median(np.concatenate([g[0], g[-1]]))
    tem = (np.abs(g - fundo) > 40).any(axis=0)
    a, vazio = max(x1, 0), 0
    while a > 0 and vazio <= lacuna:
        a -= 1
        vazio = 0 if tem[a] else vazio + 1
    b, vazio = min(x2, W - 1), 0
    while b < W - 1 and vazio <= lacuna:
        b += 1
        vazio = 0 if tem[b] else vazio + 1
    return [a + lacuna, y1, b - lacuna + 1, y2]
