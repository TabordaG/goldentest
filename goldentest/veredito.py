"""Etapa 8: transforma medidas em divergências e decide APROVADO / REPROVADO."""
import numpy as np
from .tipos import Divergencia, NOMES


def _direcao(dx, dy):
    partes = []
    if abs(dx) >= 1:
        partes.append(f"{abs(dx):.0f} px para a {'direita' if dx > 0 else 'esquerda'}")
    if abs(dy) >= 1:
        partes.append(f"{abs(dy):.0f} px para {'baixo' if dy > 0 else 'cima'}")
    return " e ".join(partes) or "0 px"


def _dentro(a, b, frac=0.9):
    """Caixa a ([x,y,w,h]) está ao menos `frac` dentro de b?"""
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    return max(0, x2 - x1) * max(0, y2 - y1) >= frac * a[2] * a[3]


def _uniao(caixas):
    x1 = min(c[0] for c in caixas); y1 = min(c[1] for c in caixas)
    x2 = max(c[0] + c[2] for c in caixas); y2 = max(c[1] + c[3] for c in caixas)
    return [x1, y1, x2 - x1, y2 - y1]


def agrupar_secoes(divs, cfg):
    """Vários componentes deslocados igual (±2 px) viram uma 'seção deslocada'."""
    desl = [d for d in divs if d.tipo == "deslocado"]
    resto = [d for d in divs if d.tipo != "deslocado"]
    usados, saida = set(), []
    for i, d in enumerate(desl):
        if i in usados:
            continue
        grupo = [j for j, e in enumerate(desl) if j not in usados
                 and abs(e.medidas["dx"] - d.medidas["dx"]) <= 2 and abs(e.medidas["dy"] - d.medidas["dy"]) <= 2]
        if len(grupo) >= cfg["secao"]["min_componentes"]:
            usados.update(grupo)
            dx = float(np.median([desl[j].medidas["dx"] for j in grupo]))
            dy = float(np.median([desl[j].medidas["dy"] for j in grupo]))
            dist = float(np.hypot(dx, dy))
            saida.append(Divergencia(
                tipo="secao_deslocada",
                descricao=f"Seção com {len(grupo)} componentes deslocada {_direcao(dx, dy)}",
                caixa_figma=_uniao([desl[j].caixa_figma for j in grupo]),
                caixa_app=_uniao([desl[j].caixa_app for j in grupo]),
                medidas={"dx": dx, "dy": dy, "distancia_px": dist, "componentes": len(grupo)},
                severidade="aviso" if dist <= cfg["secao"]["aviso_ate_px"] else "erro"))
    saida += [d for j, d in enumerate(desl) if j not in usados]
    return saida + resto


def limpar_aninhados(divs):
    """Evita contar a mesma falha duas vezes (componente dentro de outro)."""
    fora = set()
    for i, a in enumerate(divs):
        for j, b in enumerate(divs):
            if i == j or a.caixa_figma is None or b.caixa_figma is None:
                continue
            if _dentro(b.caixa_figma, a.caixa_figma, 0.7) and not _dentro(a.caixa_figma, b.caixa_figma, 0.99):
                mesmo_mov = (a.tipo == b.tipo == "deslocado"
                             and abs(a.medidas["dx"] - b.medidas["dx"]) <= 2
                             and abs(a.medidas["dy"] - b.medidas["dy"]) <= 2)
                if mesmo_mov:
                    fora.add(j)          # o filho só acompanhou o pai: uma falha só
                elif a.tipo == "removido" and b.tipo == "removido":
                    fora.add(j)          # sumiu o pai: os filhos não contam
                elif a.tipo not in ("removido", "secao_deslocada", "dado"):
                    fora.add(i)          # mudou o filho: o pai "mudou" por causa dele
    return [d for k, d in enumerate(divs) if k not in fora]


def _vizinhos(a, b, folga_v=16):
    ax1, ay1, ax2, ay2 = a[0], a[1], a[0] + a[2], a[1] + a[3]
    bx1, by1, bx2, by2 = b[0], b[1], b[0] + b[2], b[1] + b[3]
    sobre_v = min(ay2, by2) - max(ay1, by1)
    sobre_h = min(ax2, bx2) - max(ax1, bx1)
    mesma_linha = sobre_v >= 0.5 * min(a[3], b[3]) and -20 <= sobre_h            # lado a lado, até 20 px
    empilhados = sobre_h >= 0.5 * min(a[2], b[2]) and -folga_v <= sobre_v         # um sobre o outro
    return mesma_linha or empilhados


def fundir_vizinhos(divs):
    """Uma falha só quando o mesmo problema aparece em pedaços vizinhos (ex.: 'Sell' e 'All' com a mesma cor
    errada; o ícone e o rótulo de um botão que sumiu)."""
    tipos = ("cor", "removido", "novo")
    mudou = True
    while mudou:
        mudou = False
        for i, a in enumerate(divs):
            for j, b in enumerate(divs):
                if j <= i or a.tipo != b.tipo or not a.caixa_figma or not b.caixa_figma:
                    continue
                regiao = a.tipo == "dado" and a.medidas.get("motivo") == b.medidas.get("motivo") == "regiao"
                if a.tipo not in tipos and not regiao:
                    continue
                if not _vizinhos(a.caixa_figma, b.caixa_figma, 45 if a.tipo in ("removido", "novo") else 16):
                    continue
                maior = max((a, b), key=lambda d: (bool(d.medidas.get("texto_figma")), d.caixa_figma[2] * d.caixa_figma[3]))
                outro = b if maior is a else a
                if regiao:
                    pass
                elif a.tipo in ("removido", "novo"):
                    rot = f" “{maior.medidas['texto_figma']}”" if maior.medidas.get("texto_figma") else ""
                    onde = ("acima" if outro.caixa_figma[1] < maior.caixa_figma[1] - 10 else
                            "abaixo" if outro.caixa_figma[1] > maior.caixa_figma[1] + 10 else "ao lado")
                    verbo = "estão no Figma e não aparecem no app" if a.tipo == "removido" else "aparecem no app e não existem no Figma"
                    base = NOMES.get(maior.classe, maior.classe) or "Elemento"
                    maior.descricao = f"{base}{rot} e o elemento {onde} dele: {verbo}"
                elif a.tipo == "cor":
                    maior.medidas = {**maior.medidas, "deltaE": max(a.medidas.get("deltaE", 0), b.medidas.get("deltaE", 0))}
                maior.caixa_figma = _uniao([a.caixa_figma, b.caixa_figma])
                if a.caixa_app and b.caixa_app:
                    maior.caixa_app = _uniao([a.caixa_app, b.caixa_app])
                divs = [d for d in divs if d is not outro]
                mudou = True
                break
            if mudou:
                break
    return divs


def ignorar(divs, regioes):
    def dentro(d):
        c = d.caixa_figma or d.caixa_app
        cx, cy = c[0] + c[2] / 2, c[1] + c[3] / 2
        return any(r[0] <= cx <= r[0] + r[2] and r[1] <= cy <= r[1] + r[3] for r in regioes)
    return [d for d in divs if not dentro(d)] if regioes else divs


def decidir(divs, cfg):
    for d in divs:
        if d.tipo == "dado":
            d.severidade = "info"                       # dado do cenário real: informa, não reprova
        elif d.tipo != "secao_deslocada":
            d.severidade = "erro" if d.tipo in cfg["reprova_se"] else "aviso"
        elif "secao_deslocada" not in cfg["reprova_se"]:
            d.severidade = "aviso"
    divs.sort(key=lambda d: ((d.caixa_figma or d.caixa_app)[1], (d.caixa_figma or d.caixa_app)[0]))
    for k, d in enumerate(divs, 1):
        d.numero = k
    return not any(d.severidade == "erro" for d in divs)


def nome(classe):
    return NOMES.get(classe, classe)
