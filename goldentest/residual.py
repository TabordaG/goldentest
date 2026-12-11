"""Análise residual: o que ainda mudou depois de compensar o movimento de cada componente achado.

Pega o que o detector não separou sozinho (setas, ícones dentro de linhas de lista, textos pequenos):
1. mapa de mudança bruto (pixels diferentes entre Figma e app);
2. em cada componente achado, só fica a mudança que continua existindo depois de "trazer" o componente
   do app para o lugar e o tamanho do Figma (movimento explicado não conta);
3. as manchas que sobram viram regiões suspeitas e cada uma é medida sozinha (busca por correlação).
"""
import numpy as np
import cv2
from .casar import localizar
from .comparar import diferenca_cor


def dif_compensada(gf, ga, caixa_f, caixa_a, limiar=25):
    """Mudança dentro de caixa_f depois de alinhar o recorte do app (caixa_a) a ela."""
    x1, y1, x2, y2 = (int(round(v)) for v in caixa_f)
    H, W = gf.shape
    x1, y1, x2, y2 = max(x1, 0), max(y1, 0), min(x2, W), min(y2, H)
    a1, b1, a2, b2 = (int(round(v)) for v in caixa_a)
    a1, b1, a2, b2 = max(a1, 0), max(b1, 0), min(a2, W), min(b2, ga.shape[0])
    if x2 - x1 < 3 or y2 - y1 < 3 or a2 - a1 < 3 or b2 - b1 < 3:
        return None, (x1, y1, x2, y2)
    pa = cv2.resize(ga[b1:b2, a1:a2], (x2 - x1, y2 - y1))
    d = (np.abs(gf[y1:y2, x1:x2] - pa) > limiar).astype(np.uint8)
    return cv2.morphologyEx(d, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), (x1, y1, x2, y2)


def mapa_residual(mapa, gf, ga, pares, achou_min):
    R = mapa.copy()
    H, W = R.shape
    for p in pares:
        if p.semelhanca < achou_min:
            continue                                   # par incerto: não compensa nada
        d, (x1, y1, x2, y2) = dif_compensada(gf, ga, p.figma.caixa, p.caixa_app)
        if d is None:
            continue
        R[y1:y2, x1:x2] &= d
        a1, b1, a2, b2 = (int(round(v)) for v in p.caixa_app)
        andou = max(abs(a1 - x1), abs(b1 - y1), abs(a2 - x2), abs(b2 - y2)) >= 1
        f = 3 if andou else 0                        # folga para a borda suavizada de quem se moveu
        a1, b1, a2, b2 = max(a1 - f, 0), max(b1 - f, 0), min(a2 + f, W), min(b2 + f, H)
        if (a1, b1, a2, b2) != (x1, y1, x2, y2):      # onde o componente "chegou" no app: explicado
            fora = np.ones((b2 - b1, a2 - a1), np.uint8)
            ox1, oy1, ox2, oy2 = max(x1, a1), max(y1, b1), min(x2, a2), min(y2, b2)
            if ox2 > ox1 and oy2 > oy1:
                fora[oy1 - b1:oy2 - b1, ox1 - a1:ox2 - a1] = 0
            R[b1:b2, a1:a2][fora.astype(bool)] = 0    # zera só a parte fora da caixa do Figma
    return R


def regioes(R, min_px=40, borda=6):
    """Manchas de mudança, agrupando letras vizinhas. Devolve caixas [x1, y1, x2, y2]."""
    junto = cv2.dilate(R, np.ones((9, 13), np.uint8))
    n, rotulos, st, _ = cv2.connectedComponentsWithStats(junto)
    out = []
    for k in range(1, n):
        x, y, w, h, _ = st[k]
        if y + h >= R.shape[0] - borda:
            continue                                  # colado na borda de baixo: conteúdo saindo da tela
        if int(R[y:y + h, x:x + w][rotulos[y:y + h, x:x + w] == k].sum()) >= min_px:
            # tira a folga da dilatação
            ys, xs = np.nonzero(R[y:y + h, x:x + w] * (rotulos[y:y + h, x:x + w] == k))
            out.append([x + xs.min() - 3, y + ys.min() - 3, x + xs.max() + 4, y + ys.max() + 4])
    return out


def _liso(g, caixa, lim=4.0):
    x1, y1, x2, y2 = (int(round(v)) for v in caixa)
    p = g[max(y1, 0):max(y2, 0), max(x1, 0):max(x2, 0)]
    return p.size == 0 or p.std() < lim


def analisar(caixa, telas, gf, ga, cfg):
    """Mede uma região suspeita. Devolve (tipo, medidas, caixa_app) ou None se a mudança é tolerável."""
    tol = cfg["tolerancias"]
    if _liso(gf, caixa):                              # no Figma não há nada ali
        return ("novo", {}, caixa) if not _liso(ga, caixa) else None
    r = localizar(gf, ga, caixa, cfg, margem=30)
    if r is not None and r[0] >= cfg["busca"]["achou_min"]:
        sem, esc, ca = r
        dx = (ca[0] + ca[2] - caixa[0] - caixa[2]) / 2
        dy = (ca[1] + ca[3] - caixa[1] - caixa[3]) / 2
        de = diferenca_cor(telas.figma, telas.app, caixa, ca)
        med = {"dx": round(dx, 1), "dy": round(dy, 1), "distancia_px": round(float(np.hypot(dx, dy)), 1),
               "escala": round(esc, 3), "deltaE": round(de, 1), "semelhanca": round(sem, 3)}
        if abs(esc - 1) * 100 > tol["tamanho_pct"]:
            return "tamanho", med, ca
        if np.hypot(dx, dy) > tol["posicao_px"]:
            return "deslocado", med, ca
        if de > tol["cor_deltaE"]:
            d, _ = dif_compensada(gf, ga, caixa, ca)
            if d is not None and d.sum() >= 25:     # a cor só vale se os pixels mudam no lugar certo
                return "cor", med, ca
        return "sem_medida", med, ca                  # mudou, mas dentro das tolerâncias: o texto decide
    if _liso(ga, caixa):
        return "removido", {}, caixa
    return "conteudo", {"semelhanca": round(r[0], 3) if r else 0.0}, caixa
