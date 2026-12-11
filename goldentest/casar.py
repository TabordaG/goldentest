"""Etapas 4 e 5: acha cada componente do Figma no print do app.

1. Busca por correlação: o recorte do componente no Figma é procurado no app, em volta da posição
   esperada e em várias escalas. O ponto de maior correlação dá a posição e o tamanho no app.
2. Se não achar, tenta um componente do app detectado por perto (mesma classe): foi para longe ou mudou.
3. O que sobra no Figma vira candidato a "removido"; o que sobra no app, candidato a "novo".
"""
from dataclasses import dataclass
import numpy as np
import cv2


@dataclass
class Par:
    figma: object          # Componente do Figma
    caixa_app: list        # [x1, y1, x2, y2] no app normalizado
    semelhanca: float      # correlação (1 = idêntico)
    escala: float          # tamanho no app ÷ tamanho no Figma
    origem: str            # "busca" ou "detector"


def _iou(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    i = max(0, x2 - x1) * max(0, y2 - y1)
    return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i + 1e-9)


def localizar(g_origem, g_destino, caixa, cfg, centro=None, margem=None):
    """Procura o recorte `caixa` de g_origem em g_destino. Devolve (semelhança, escala, caixa) ou None."""
    b = cfg["busca"]
    H, W = g_origem.shape
    x1, y1, x2, y2 = (int(round(v)) for v in caixa)
    x1, y1, x2, y2 = max(x1, 0), max(y1, 0), min(x2, W), min(y2, H)
    patch = g_origem[y1:y2, x1:x2]
    if patch.size == 0 or min(patch.shape) < 4 or patch.std() < 2:
        return None                                 # recorte liso: não dá para localizar
    w, h = x2 - x1, y2 - y1
    cx, cy = centro or ((x1 + x2) / 2, (y1 + y2) / 2)
    m = b["margem_px"] if margem is None else margem
    Hd, Wd = g_destino.shape
    achados = []
    for s in np.arange(b["escala_min"], b["escala_max"] + 1e-6, 0.025):
        pw, ph = max(4, int(round(w * s))), max(4, int(round(h * s)))
        t = cv2.resize(patch, (pw, ph), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
        if t.std() < 1:
            continue
        wx1, wy1 = int(max(0, cx - pw / 2 - m)), int(max(0, cy - ph / 2 - m))
        wx2, wy2 = int(min(Wd, cx + pw / 2 + m)), int(min(Hd, cy + ph / 2 + m))
        if wx2 - wx1 < pw or wy2 - wy1 < ph:
            continue
        r = cv2.matchTemplate(g_destino[wy1:wy2, wx1:wx2], t, cv2.TM_CCOEFF_NORMED)
        _, v, _, (lx, ly) = cv2.minMaxLoc(r)
        achados.append((float(v), float(s), [wx1 + lx, wy1 + ly, wx1 + lx + pw, wy1 + ly + ph]))
    if not achados:
        return None
    melhor = max(a[0] for a in achados)
    # empate técnico entre escalas: fica a mais próxima de 1 (evita "encolher" por acaso)
    return min((a for a in achados if a[0] >= melhor - 0.01), key=lambda a: abs(a[1] - 1))


def casar(gf, ga, comps_f, comps_a, cfg):
    """Devolve (pares, sobras_figma, sobras_app)."""
    achou_min = cfg["busca"]["achou_min"]
    pares, nao_achados = [], []
    for c in comps_f:
        r = localizar(gf, ga, c.caixa, cfg)
        if r is None:
            continue                                # componente liso (fundo, caixa vazia): sem medida
        if r[0] >= achou_min:
            pares.append(Par(c, r[2], r[0], r[1], "busca"))
        else:
            nao_achados.append(c)

    # componentes do app que já correspondem a algo achado
    def coberto(a):
        return any(_iou(a.caixa, p.caixa_app) > 0.4 for p in pares)
    livres = [a for a in comps_a if not coberto(a)]

    # segunda chance: mesmo componente, mais longe ou com aparência mudada
    sobras_f = []
    for c in nao_achados:
        cands = [a for a in livres if a.classe == c.classe
                 and 0.6 < (a.largura * a.altura) / (c.largura * c.altura + 1e-9) < 1.6
                 and np.hypot(a.centro[0] - c.centro[0], a.centro[1] - c.centro[1]) < 250]
        if not cands:
            sobras_f.append(c); continue
        a = min(cands, key=lambda a: np.hypot(a.centro[0] - c.centro[0], a.centro[1] - c.centro[1]))
        r = localizar(gf, ga, c.caixa, cfg, centro=a.centro, margem=15)
        if r is not None and r[0] >= achou_min:
            pares.append(Par(c, r[2], r[0], r[1], "busca"))
            livres.remove(a)
        elif _iou(a.caixa, c.caixa) > 0.3:          # mesmo lugar, conteúdo diferente
            sem = r[0] if r else 0.0
            pares.append(Par(c, a.caixa, sem, a.largura / max(c.largura, 1), "detector"))
            livres.remove(a)
        else:
            sobras_f.append(c)

    # o que o detector viu no app e não existe no Figma (procura no Figma para confirmar)
    sobras_a = []
    for a in livres:
        if any(_iou(a.caixa, c.caixa) > 0.4 for c in comps_f):
            continue                                # existe no Figma no mesmo lugar (já tratado)
        r = localizar(ga, gf, a.caixa, cfg)
        if r is None or r[0] < achou_min:
            sobras_a.append(a)
    return pares, sobras_f, sobras_a
