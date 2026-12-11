"""Etapas 6 e 7: medidas de cada componente (posição, tamanho, cor) e confirmação por pixels."""
import numpy as np
import cv2
from skimage.color import deltaE_ciede2000


def cinza(img):
    return cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (0, 0), 1.0).astype(np.float32)


def mapa_diferenca(fig, app, limiar=25):
    """1 onde os pixels mudaram de verdade (ignora ruído de compressão e borda de fonte)."""
    d = cv2.absdiff(cinza(fig), cinza(app)) > limiar
    return cv2.morphologyEx(d.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))


def pixels_mudados(mapa, caixa):
    x1, y1, x2, y2 = (int(round(v)) for v in caixa)
    H, W = mapa.shape
    return int(mapa[max(y1, 0):min(y2, H), max(x1, 0):min(x2, W)].sum())


def _recorte(img, caixa):
    x1, y1, x2, y2 = (int(round(v)) for v in caixa)
    H, W = img.shape[:2]
    return img[max(y1, 0):min(y2, H), max(x1, 0):min(x2, W)]


def cores(patch_bgr):
    """(cor de fundo, cor do conteúdo) em Lab. Fundo = mediana da borda; conteúdo = pixels mais distantes dele."""
    p = cv2.GaussianBlur(patch_bgr, (0, 0), 0.8)
    lab = cv2.cvtColor(p.astype(np.float32) / 255, cv2.COLOR_BGR2LAB).reshape(-1, 3)
    h, w = p.shape[:2]
    borda = np.concatenate([lab[:w], lab[-w:], lab[::w], lab[w - 1::w]])
    fundo = np.median(borda, axis=0)
    dist = np.linalg.norm(lab - fundo, axis=1)
    if dist.max() < 8:
        return fundo, fundo
    conteudo = lab[dist >= np.percentile(dist, 80)]
    return fundo, np.median(conteudo, axis=0)


def diferenca_cor(fig, app, caixa_f, caixa_a, folga=6):
    """Maior ΔE2000 entre fundo×fundo e conteúdo×conteúdo, com o recorte do app no tamanho do Figma.
    A folga em volta faz a borda do recorte ser o fundo de verdade (importa em textos e linhas finas)."""
    def abrir(c):
        return [c[0] - folga, c[1] - folga, c[2] + folga, c[3] + folga]
    pf, pa = _recorte(fig, abrir(caixa_f)), _recorte(app, abrir(caixa_a))
    if pf.size == 0 or pa.size == 0 or min(pf.shape[:2]) < 3:
        return 0.0
    pa = cv2.resize(pa, (pf.shape[1], pf.shape[0]))
    (bf, cf), (ba, ca) = cores(pf), cores(pa)
    return float(max(deltaE_ciede2000(bf, ba), deltaE_ciede2000(cf, ca)))
