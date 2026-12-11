"""Erro × dado do cenário real.

O Figma mostra a ESTRUTURA da tela com dados de exemplo; o app mostra dados reais (outro usuário, outro e-mail,
mais itens numa lista). Este módulo separa as duas coisas:

1. Listas: no Figma, componentes iguais empilhados com passo regular (ícone + textos + valor) formam um
   "molde de linha". Se as linhas têm dados (valores, datas, números), a lista é dinâmica: no app ela pode ter
   outros itens e outra quantidade. Cada linha do app é conferida só pela ESTRUTURA (ícone, alinhamento,
   número de linhas de texto, tamanho e cor da letra).
2. Textos de dados: e-mail, valores, datas, horas, números e nomes próprios podem mudar. O que precisa bater
   é o ESTILO: tamanho da letra, cor, alinhamento e linha de base. Rótulos fixos ("Entrar", "Sell All")
   continuam tendo de ser iguais ao Figma. Texto cortado ou trocado por outro rótulo da tela é erro.
3. Regiões marcadas como dinâmicas pelo usuário: lá dentro conteúdo diferente vira dado (o estilo dos
   textos continua sendo conferido); sumir, mudar de lugar ou de tamanho continua sendo erro.
"""
import re
from dataclasses import dataclass, field
import numpy as np
import cv2
from skimage.color import deltaE_ciede2000

from . import ocr
from .tipos import Divergencia

# ---------------------------------------------------------------- padrões de dado
PADROES = [
    ("e-mail", re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)*", re.I)),
    ("valor", re.compile(r"(r\$|us\$|\$|€|£)\s*-?\s*\d|\d+[.,]\d{2}(?!\d)", re.I)),
    ("data", re.compile(r"\b\d{1,2}[/.-]\d{1,2}([/.-]\d{2,4})?\b|\b\d{1,2}\s+(jan|fev|feb|mar|abr|apr|mai|may|jun|jul|"
                        r"ago|aug|set|sep|out|oct|nov|dez|dec)[a-z]*\b", re.I)),
    ("hora", re.compile(r"\b\d{1,2}:\d{2}\b|\b\d+\s*(min|h|hr|hrs|hours?|horas?|mins?|minutos?|dias?|days?)\b(\s*(ago|atrás))?", re.I)),
    ("telefone", re.compile(r"\(?\+?\d{2,3}\)?[\s-]?\d{4,5}[\s-]?\d{4}")),
]
NOMES_DADO = {"e-mail": "E-mail", "valor": "Valor", "data": "Data", "hora": "Hora", "telefone": "Telefone",
              "numero": "Número", "nome": "Nome", "regiao": "Conteúdo dinâmico"}


def _numerico(t):
    al = [c for c in t if c.isalnum()]
    dig = sum(c.isdigit() for c in al)
    return dig >= 2 and dig >= 0.5 * len(al)


def _nome_proprio(t):
    """2 a 4 palavras (uma só costuma ser rótulo), todas com inicial maiúscula, só letras (ex.: 'Tanya Myroniuk', 'AR Jonson')."""
    ps = t.split()
    return 2 <= len(ps) <= 4 and all(p[:1].isupper() and p.replace(".", "").isalpha() for p in ps) and \
        sum(len(p) for p in ps) >= 4


def tipo_de_dado(tf, ta, outros_textos=()):
    """Motivo pelo qual a troca tf→ta é dado do cenário ('e-mail', 'valor', 'nome'...), ou None se é erro."""
    kf, ka = ocr.chave(tf, True), ocr.chave(ta, True)
    if not kf or not ka or kf == ka:
        return None                                    # sumiu ou apareceu texto: não é troca de dado
    if kf.startswith(ka) or ta.strip().endswith(("…", "...")):
        return None                                    # texto cortado é erro de layout
    if ka in outros_textos:
        return None                                    # virou outro rótulo da própria tela: erro
    for nome, rx in PADROES:
        if rx.search(tf) and rx.search(ta):
            return nome
    if _numerico(tf) and _numerico(ta):
        return "numero"
    if _nome_proprio(tf) and _nome_proprio(ta):
        comuns = {p.lower() for p in tf.split()} & {p.lower() for p in ta.split()}
        if not comuns:                                 # "Sign In" → "Sign Up" divide palavra: é rótulo
            return "nome"
    return None


def tem_dado(t):
    return bool(t) and (any(rx.search(t) for _, rx in PADROES) or _numerico(t))


# ---------------------------------------------------------------- estilo de um texto
@dataclass
class Estilo:
    x1: int
    x2: int
    base: int        # linha de base (fim do miolo das letras)
    miolo: int       # altura do miolo das letras (≈ altura-x), estável entre textos diferentes
    cor: np.ndarray  # Lab da tinta
    alt: int = 0     # altura das letras sem as pontas raras (boa para números e maiúsculas)
    base2: int = 0


def _lab(px_bgr):
    return cv2.cvtColor(px_bgr.reshape(-1, 1, 3).astype(np.float32) / 255, cv2.COLOR_BGR2LAB).reshape(-1, 3)


def estilo_texto(img, caixa):
    x1, y1, x2, y2 = (int(round(v)) for v in caixa)
    H, W = img.shape[:2]
    x1, y1, x2, y2 = max(x1, 0), max(y1, 0), min(x2, W), min(y2, H)
    if x2 - x1 < 4 or y2 - y1 < 4:
        return None
    p = img[y1:y2, x1:x2]
    g = cv2.cvtColor(p, cv2.COLOR_BGR2GRAY).astype(np.float32)
    fundo = np.median(np.concatenate([g[0], g[-1], g[:, 0], g[:, -1]]))
    d = np.abs(g - fundo)
    if d.max() < 25:
        return None
    tinta = d > min(40, 0.5 * d.max())
    if tinta.sum() < 8:
        return None
    ys, xs = np.nonzero(tinta)
    perfil = tinta.sum(axis=1)
    forte = perfil >= 0.35 * perfil.max()
    # o trecho contínuo de linhas "fortes" que contém o pico = miolo da linha de texto principal
    def trecho(marca):
        k = int(np.argmax(perfil)); a = b = k
        while a > 0 and marca[a - 1]:
            a -= 1
        while b < len(marca) - 1 and marca[b + 1]:
            b += 1
        return a, b
    a, b = trecho(forte)
    a2, b2 = trecho(perfil >= 0.12 * perfil.max())
    sel = d >= np.percentile(d[tinta], 60)
    cor = np.median(_lab(p[sel & tinta]), axis=0)
    return Estilo(x1 + int(xs.min()), x1 + int(xs.max()), y1 + b, b - a + 1, cor, b2 - a2 + 1, y1 + b2)


def comparar_estilo(ef, ea, cfg):
    """Lista de problemas de estilo (vazia = o estilo confere)."""
    if ef is None or ea is None:
        return [] if ef is None and ea is None else ["texto ilegível de um dos lados"]
    tol = cfg["tolerancias"]
    din = cfg.get("dinamico", {})
    probs = []
    lim = din.get("tamanho_letra_pct", 22) / 100
    razoes = [ea.miolo / max(ef.miolo, 1), ea.alt / max(ef.alt, 1)]     # vale a medida que confere
    if all(abs(r - 1) > lim for r in razoes) and abs(ea.alt - ef.alt) > 2:
        r = razoes[1]
        probs.append(f"letra {abs(r - 1) * 100:.0f}% {'maior' if r > 1 else 'menor'}")
    db = min(abs(ea.base - ef.base), abs(ea.base2 - ef.base2))
    if db > tol["posicao_px"] + 2:
        probs.append(f"linha de base {db} px {'abaixo' if ea.base2 > ef.base2 else 'acima'}")
    alinh = min(abs(ea.x1 - ef.x1), abs(ea.x2 - ef.x2), abs((ea.x1 + ea.x2) - (ef.x1 + ef.x2)) / 2)
    if alinh > din.get("alinhamento_px", 8):
        probs.append(f"alinhamento diferente ({alinh:.0f} px)")
    de = float(deltaE_ciede2000(ef.cor, ea.cor))
    if de > max(tol["cor_deltaE"] * 2.5, 15):          # texto fino: desfoque e JPEG mexem na cor medida
        probs.append(f"cor do texto diferente (ΔE {de:.0f})")
    return probs


# ---------------------------------------------------------------- listas
@dataclass
class Linha:
    y1: int
    y2: int
    icone: bool
    esq_x1: int = None          # início do bloco de texto da esquerda
    esq_x2: int = None
    titulo_y: tuple = None      # faixa vertical da 1ª linha de texto (o título do item)
    dir_x2: int = None          # fim do bloco da direita (valor), se houver
    linhas_esq: list = field(default_factory=list)   # [(miolo, cor Lab, altura)] de cada linha de texto da esquerda
    cor_dir: np.ndarray = None
    miolo_dir: int = None


@dataclass
class Lista:
    caixa: list                 # [x1, y1, x2, y2] normalizada (a mesma região no Figma e no app)
    icone_x: tuple              # coluna do ícone (x1, x2)
    linhas_f: list
    linhas_a: list
    dinamica: bool = False
    motivo: str = ""
    titulos_f: list = field(default_factory=list)
    titulos_a: list = field(default_factory=list)


def _ancoras(comps):
    """Coluna de ≥3 ícones/imagens com mesmo x, mesmo tamanho e passo regular. Devolve a maior."""
    cands = [c for c in comps if c.classe in ("Icone", "Imagem")]
    melhor = []
    for c in cands:
        col = sorted([a for a in cands if abs(a.centro[0] - c.centro[0]) <= 12
                      and 0.75 <= a.largura / max(c.largura, 1) <= 1.33], key=lambda a: a.centro[1])
        # tira duplicatas muito próximas
        col = [a for i, a in enumerate(col) if i == 0 or a.centro[1] - col[i - 1].centro[1] > 0.5 * a.altura]
        for i in range(len(col)):
            run = [col[i]]
            for a in col[i + 1:]:
                passo = a.centro[1] - run[-1].centro[1]
                ref = run[1].centro[1] - run[0].centro[1] if len(run) > 1 else passo
                if passo >= 1.05 * a.altura and abs(passo - ref) <= 0.15 * ref:
                    run.append(a)
                else:
                    break
            if len(run) > len(melhor):
                melhor = run
    return melhor if len(melhor) >= 3 else []


def _fundo_faixa(g, x1, x2, y1, y2):
    return float(np.median(g[y1:y2, x1:x2])) if y2 > y1 and x2 > x1 else 255.0


def _fim_da_lista(g, x1, x2, inicio, fundo, limite):
    """Desce a partir de `inicio` pela margem esquerda até o fundo mudar (barra inferior, outro bloco)."""
    seguidas = 0
    for y in range(inicio, limite):
        if abs(float(np.mean(g[y, x1:x2])) - fundo) > 5:
            seguidas += 1
            if seguidas >= 4:
                return y - 3
        else:
            seguidas = 0
    return limite


def _bandas(g, x1, x2, y1, y2, fundo, passo):
    """Faixas horizontais com conteúdo (cada uma é uma linha da lista)."""
    reg = np.abs(g[y1:y2, x1:x2] - fundo) > 8
    tem = reg.sum(axis=1) > max(2, 0.004 * (x2 - x1))
    faixas, ini, vazio = [], None, 0
    lacuna = max(6, int(0.12 * passo))
    for i, t in enumerate(list(tem) + [False] * (lacuna + 1)):
        if t:
            if ini is None:
                ini = i
            vazio = 0
        elif ini is not None:
            vazio += 1
            if vazio > lacuna:
                faixas.append((y1 + ini, y1 + i - vazio + 1))
                ini, vazio = None, 0
    return faixas


def _blocos(tinta, gap=28):
    cols = tinta.any(axis=0)
    segs, ini, vazio = [], None, 0
    for x, t in enumerate(list(cols) + [False] * (gap + 1)):
        if t:
            ini = x if ini is None else ini
            vazio = 0
        elif ini is not None:
            vazio += 1
            if vazio > gap:
                segs.append((ini, x - vazio + 1)); ini, vazio = None, 0
    return segs


def _linhas_texto(img, x1, x2, y1, y2):
    """Linhas de texto num bloco: [(miolo, cor)]."""
    out = []
    p = img[y1:y2, x1:x2]
    g = cv2.cvtColor(p, cv2.COLOR_BGR2GRAY).astype(np.float32)
    fundo = np.median(np.concatenate([g[0], g[-1], g[:, 0], g[:, -1]]))
    tinta = np.abs(g - fundo) > 40
    tem = tinta.any(axis=1)
    ini = None
    for y, t in enumerate(list(tem) + [False]):
        if t and ini is None:
            ini = y
        elif not t and ini is not None:
            if y - ini >= 5:
                e = estilo_texto(img, [x1, y1 + ini - 2, x2, y1 + y + 2])
                if e:
                    out.append((e.miolo, e.cor, (y1 + ini - 2, y1 + y + 2), e.alt))
            ini = None
    return out


def _medir_linha(img, lista_x, icone_x, y1, y2):
    lx1, lx2 = lista_x
    ix1, ix2 = icone_x
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    fundo = _fundo_faixa(g, lx1, lx2, y1, y1 + 2)
    faixa_ic = np.abs(g[y1:y2, ix1:ix2] - fundo) > 8
    icone = faixa_ic.any(axis=1).mean() >= 0.4
    tx1 = ix2 + 4
    tinta = np.abs(g[y1:y2, tx1:lx2] - fundo) > 40
    segs = _blocos(tinta)
    lin = Linha(y1, y2, bool(icone))
    if not segs:
        return lin
    esq = segs[0]
    lin.esq_x1, lin.esq_x2 = tx1 + esq[0], tx1 + esq[1]
    ls = _linhas_texto(img, tx1 + esq[0], tx1 + esq[1], y1, y2)
    lin.linhas_esq = [(m, c, a) for m, c, _, a in ls]
    lin.titulo_y = ls[0][2] if ls else None
    if len(segs) >= 2 and lx2 - (tx1 + segs[-1][1]) <= 40:
        d = segs[-1]
        lin.dir_x2 = tx1 + d[1]
        ls = _linhas_texto(img, tx1 + d[0], tx1 + d[1], y1, y2)
        if ls:
            lin.miolo_dir, lin.cor_dir = ls[0][:2]
    return lin


def achar_listas(telas, comps_f, cfg, regioes_din=()):
    anc = _ancoras(comps_f)
    if not anc:
        return []
    fig, app = telas.figma, telas.app
    gf = cv2.cvtColor(fig, cv2.COLOR_BGR2GRAY).astype(np.float32)
    ga = cv2.cvtColor(app, cv2.COLOR_BGR2GRAY).astype(np.float32)
    H = min(gf.shape[0], ga.shape[0])
    passo = float(np.median(np.diff([a.centro[1] for a in anc])))
    alt = float(np.median([a.altura for a in anc]))
    ix1, ix2 = int(min(a.caixa[0] for a in anc)), int(max(a.caixa[2] for a in anc))
    # largura da lista: componentes nas faixas das linhas âncora
    nas_linhas = [c for c in comps_f if any(abs(c.centro[1] - a.centro[1]) <= passo / 2 for a in anc)
                  and c.altura < 1.3 * passo]
    lx1 = int(max(0, min(c.caixa[0] for c in nas_linhas) - 4))
    lx2 = int(min(fig.shape[1], max(c.caixa[2] for c in nas_linhas) + 4))
    topo = int(anc[0].centro[1] - passo / 2)
    acima = [c.caixa[3] for c in comps_f if c.caixa[3] <= anc[0].caixa[1] + 2 and c.caixa[2] > lx1 and c.caixa[0] < lx2]
    if acima:
        topo = max(topo, int(max(acima)) + 2)
    topo = max(topo, 0)
    # margem para achar o fim da lista: a faixa logo à esquerda (ou à direita) do conteúdo
    if lx1 >= 14:
        mx1, mx2 = lx1 - 12, lx1 - 3
    else:
        mx1, mx2 = lx2 + 3, min(lx2 + 12, fig.shape[1])
    ultimo = int(anc[-1].centro[1] + alt / 2)
    fundo_f = _fundo_faixa(gf, mx1, mx2, topo, ultimo)
    fim_f = _fim_da_lista(gf, mx1, mx2, ultimo, fundo_f, H)
    fim_a = _fim_da_lista(ga, mx1, mx2, topo + 1, _fundo_faixa(ga, mx1, mx2, topo, topo + 20), H)
    fim = max(fim_f, min(fim_a, H))
    fundo_lista = _fundo_faixa(gf, lx1, lx2, topo, topo + 3)

    bx2 = int(ix2 + 0.45 * (lx2 - ix2))                       # ícone + começo do texto: evita fundo decorativo

    def linhas(img, g, ate):
        out = []
        for y1, y2 in _bandas(g, lx1, bx2, topo, ate, fundo_lista, passo):
            if y2 - y1 < 0.45 * alt or y2 >= ate - 3 or y1 <= topo + 1:
                continue                                  # cortada pela borda da lista
            out.append(_medir_linha(img, (lx1, lx2), (ix1, ix2), y1, y2))
        return out

    lst = Lista([lx1, topo, lx2, fim], (ix1, ix2), linhas(fig, gf, fim_f), linhas(app, ga, fim_a))
    F = lst.linhas_f
    if len(F) < 3 or np.mean([l.icone for l in F]) < 0.8:
        return []                                        # faixas não são linhas com ícone (ex.: formulário)
    def problema_de_forma(r):                           # cor pode variar com o dado (entrada azul, saída preta)
        return any(not x.startswith("cor") for _, _, ps in r for x in ps)
    ruins = sum(problema_de_forma(conferir_linhas(lst, cfg, [l], F[:i] + F[i + 1:])) for i, l in enumerate(F))
    if ruins > 0.2 * len(F):
        return []                                        # as linhas do próprio Figma não seguem um molde
    # é lista de dados? (valores, datas, números nas linhas do Figma) — ou o usuário marcou a região
    if ocr.disponivel():
        for ls, img, dest in ((lst.linhas_f, fig, lst.titulos_f), (lst.linhas_a, app, lst.titulos_a)):
            for ln in ls:
                tudo, _ = ocr.ler(img, [lx1, ln.y1, lx2, ln.y2])
                tit = ocr.ler(img, [ln.esq_x1, ln.titulo_y[0], ln.esq_x2, ln.titulo_y[1]])[0] if ln.titulo_y else ""
                dest.append(tit.strip())
                ln.texto = tudo
        com_dado = sum(tem_dado(getattr(ln, "texto", "")) for ln in lst.linhas_f)
        # o app mostra outros itens? (se a lista é a mesma do Figma, a análise normal vale)
        n = min(len(lst.titulos_f), len(lst.titulos_a))
        outros = sum(ocr.chave(a, True) != ocr.chave(b, True) for a, b in zip(lst.titulos_f, lst.titulos_a))
        mudou = len(lst.titulos_f) != len(lst.titulos_a) or (n and outros >= n / 2)
        if com_dado >= max(1, len(lst.linhas_f) / 2) and mudou:
            lst.dinamica, lst.motivo = True, "as linhas trazem valores e o app mostra outros itens"
    cx, cy = (lx1 + lx2) / 2, (topo + fim) / 2
    if any(r[0] <= cx <= r[2] and r[1] <= cy <= r[3] for r in regioes_din):
        lst.dinamica, lst.motivo = True, "região marcada como dinâmica"
    return [lst]


def conferir_linhas(lst, cfg, linhas=None, molde=None):
    """Problemas de estrutura de cada linha (do app, por padrão) em relação ao molde (as linhas do Figma).
    Texto pequeno de lista sofre mais com desfoque e compressão: tolerâncias de cor e tamanho maiores."""
    F = molde if molde is not None else lst.linhas_f
    tol_cor = max(cfg["tolerancias"]["cor_deltaE"] * 2.5, 15)
    probs = []
    if not F:
        return probs
    alt_f = float(np.median([l.y2 - l.y1 for l in F]))
    icone_f = np.mean([l.icone for l in F]) >= 0.5
    esq_f = [l.esq_x1 for l in F if l.esq_x1 is not None]
    dir_f = [l.dir_x2 for l in F if l.dir_x2 is not None]
    n_linhas_f = int(np.median([len(l.linhas_esq) for l in F]))
    for k, la in enumerate(lst.linhas_a if linhas is None else linhas, 1):
        p = []
        if abs((la.y2 - la.y1) / alt_f - 1) > 0.18:
            p.append(f"altura da linha {la.y2 - la.y1} px (no Figma {alt_f:.0f} px)")
        if icone_f and not la.icone:
            p.append("sem o ícone")
        elif not icone_f and la.icone:
            p.append("com ícone que o Figma não tem")
        if esq_f and la.esq_x1 is not None and abs(la.esq_x1 - np.median(esq_f)) > 8:
            p.append(f"texto desalinhado {abs(la.esq_x1 - np.median(esq_f)):.0f} px")
        if len(dir_f) >= len(F) / 2:
            if la.dir_x2 is None:
                p.append("sem o valor à direita")
            elif abs(la.dir_x2 - np.median(dir_f)) > 8:
                p.append(f"valor desalinhado {abs(la.dir_x2 - np.median(dir_f)):.0f} px")
        if la.linhas_esq and len(la.linhas_esq) != n_linhas_f:
            p.append(f"{len(la.linhas_esq)} linha(s) de texto (no Figma {n_linhas_f})")
        for i, (miolo, cor, alt_t) in enumerate(la.linhas_esq[:n_linhas_f]):
            ref = [l.linhas_esq[i] for l in F if len(l.linhas_esq) > i]
            if not ref:
                continue
            m_ref = float(np.median([r[0] for r in ref]))
            a_ref = float(np.median([r[2] for r in ref]))
            if abs(miolo / m_ref - 1) > 0.3 and abs(alt_t / a_ref - 1) > 0.3 and abs(alt_t - a_ref) > 3:
                p.append(f"texto {i + 1} {abs(alt_t / a_ref - 1) * 100:.0f}% {'maior' if alt_t > a_ref else 'menor'}")
            de = min(float(deltaE_ciede2000(cor, r[1])) for r in ref)
            if de > tol_cor:
                p.append(f"cor do texto {i + 1} diferente (ΔE {de:.0f})")
        if la.cor_dir is not None:
            refs = [l.cor_dir for l in F if l.cor_dir is not None]
            if refs:
                de = min(float(deltaE_ciede2000(la.cor_dir, r)) for r in refs)
                if de > tol_cor:
                    p.append(f"cor do valor diferente (ΔE {de:.0f})")
        if p:
            probs.append((k, la, p))
    return probs


# ---------------------------------------------------------------- aplicação no resultado
def _centro_em(c, caixa):
    cx, cy = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
    return caixa[0] <= cx <= caixa[2] and caixa[1] <= cy <= caixa[3]


def _aspas(t, n=34):
    return f"“{t if len(t) <= n else t[:n - 1] + '…'}”"


def aplicar(achados, telas, comps_f, comps_a, cfg, registrar):
    """Reclassifica `achados` [(Divergencia, cf, ca)] e devolve a nova lista. `registrar(tipo, nome, med, cf, ca,
    classe, severidade)` cria divergências novas. Coordenadas normalizadas [x1, y1, x2, y2]."""
    din = cfg.get("dinamico", {})
    if not din.get("ativo", True):
        return achados
    cf_ = telas.corte_figma
    regioes_din = [[r[0], r[1] - cf_, r[0] + r[2], r[1] - cf_ + r[3]] for r in (cfg.get("regioes_dinamicas") or [])]

    # 1) listas dinâmicas: o conteúdo das linhas é dado; confere só a estrutura
    novos = []
    listas = [l for l in achar_listas(telas, comps_f, cfg, regioes_din) if l.dinamica] if din.get("listas", True) else []
    for lst in listas:
        passo = (lst.caixa[3] - lst.caixa[1]) / max(len(lst.linhas_f), 1)

        minimo = max(2 * cfg["tolerancias"]["posicao_px"], 6)

        def vale(d):                                    # problema de layout de verdade, não troca de item
            dist = d.medidas.get("distancia_px", 0)
            if d.tipo == "deslocado":
                return minimo <= dist < 0.3 * passo
            # largura de texto muda com o dado; tamanho só vale para ícone/imagem
            return d.tipo == "tamanho" and d.classe != "Texto" and dist < 0.3 * passo
        achados = [(d, cf, ca) for d, cf, ca in achados
                   if not (_centro_em(cf, lst.caixa) or _centro_em(ca, lst.caixa)) or vale(d)]
        x1, _, x2, _ = lst.caixa
        for k, la, p in conferir_linhas(lst, cfg):
            novos.append(registrar("estrutura", f"Linha {k} da lista", {"problemas": p},
                                   [x1, la.y1, x2, la.y2], [x1, la.y1, x2, la.y2], "", "erro",
                                   f"Linha {k} da lista: " + "; ".join(p)))
        ok = len(lst.linhas_a) - len({k for k, _, _ in conferir_linhas(lst, cfg)})
        partes = [f"Lista com dados do cenário ({lst.motivo})"]
        if lst.titulos_f and lst.titulos_a and lst.titulos_f != lst.titulos_a:
            partes.append(f"Figma: {', '.join(_aspas(t, 20) for t in lst.titulos_f if t)}; "
                          f"app: {', '.join(_aspas(t, 20) for t in lst.titulos_a if t)}")
        partes.append(f"estrutura confere em {ok} de {len(lst.linhas_a)} linha(s) visível(is)")
        novos.append(registrar("dado", "Lista", {"linhas_figma": len(lst.linhas_f), "linhas_app": len(lst.linhas_a),
                                                 "itens_figma": lst.titulos_f, "itens_app": lst.titulos_a},
                               lst.caixa, lst.caixa, "", "info", " — ".join(partes)))

    # 2) textos de dados e regiões dinâmicas
    textos_f = [c for c in comps_f if c.classe == "Texto"]
    cache = {}

    def outros(exceto):
        if "todos" not in cache:
            cache["todos"] = [(c, ocr.chave(ocr.ler(telas.figma, c.caixa)[0], True)) for c in textos_f]
        return {k for c, k in cache["todos"] if k and not (_centro_em(c.caixa, exceto) or _centro_em(exceto, c.caixa))}

    def caixa_texto_f(cf):
        donos = [c for c in textos_f if _centro_em(cf, c.caixa)]
        return min(donos, key=lambda c: c.largura * c.altura).caixa if donos else cf

    def caixa_texto_a(bf, ca):
        alt = bf[3] - bf[1]
        viz = [a.caixa for a in comps_a if a.classe == "Texto"
               and min(a.caixa[3], bf[3]) - max(a.caixa[1], bf[1]) >= 0.5 * min(alt, a.caixa[3] - a.caixa[1])
               and a.caixa[0] < bf[2] + 20 and a.caixa[2] > bf[0] - 20]
        if not viz:
            return ca if (ca[2] - ca[0]) >= (bf[2] - bf[0]) * 0.8 else bf
        return [min(v[0] for v in viz), min(v[1] for v in viz), max(v[2] for v in viz), max(v[3] for v in viz)]

    def separar(d, cf, ca):
        """Texto diferente num botão/cartão inteiro: confere texto por texto do que há dentro dele
        (o nome do usuário dentro do cartão de perfil é dado; o rótulo do botão não)."""
        if d.tipo != "texto" or d.classe == "Texto":
            return [(d, cf, ca)]
        filhos = [c for c in textos_f if _centro_em(c.caixa, cf) and c.largura * c.altura < 0.8 * (cf[2] - cf[0]) * (cf[3] - cf[1])]
        dx, dy = ca[0] - cf[0], ca[1] - cf[1]
        out = []
        for c in filhos:
            bf = c.caixa
            ba = caixa_texto_a(bf, [bf[0] + dx, bf[1] + dy, bf[2] + dx, bf[3] + dy])
            tf, ta = ocr.ler(telas.figma, bf)[0], ocr.ler(telas.app, ba)[0]
            if ocr.chave(tf, True) == ocr.chave(ta, True):
                continue
            out.append(registrar("texto", "Texto", {"texto_figma": tf, "texto_app": ta}, bf, ba, "Texto"))
        return out or [(d, cf, ca)]

    achados = [x for a in achados for x in separar(*a)]
    saida = []
    for d, cf, ca in achados:
        na_regiao = any(_centro_em(cf, r) for r in regioes_din)
        tf, ta = d.medidas.get("texto_figma", ""), d.medidas.get("texto_app", "")
        motivo = None
        if d.tipo == "texto":
            motivo = "regiao" if na_regiao else (tipo_de_dado(tf, ta, outros(cf)) if din.get("textos", True) else None)
        elif na_regiao and d.tipo in ("conteudo", "cor", "novo", "removido"):
            motivo = "regiao"
        if motivo is None:
            saida.append((d, cf, ca)); continue
        if d.tipo in ("conteudo", "novo", "removido") and motivo == "regiao":
            d.tipo, d.severidade = "dado", "info"
            d.medidas = {**d.medidas, "motivo": "regiao"}
            d.descricao = "Conteúdo dinâmico diferente do Figma (região marcada como dinâmica)"
            saida.append((d, cf, ca)); continue
        # é dado: o estilo tem de conferir
        bf = caixa_texto_f(cf)
        ba = caixa_texto_a(bf, ca)
        probs = comparar_estilo(estilo_texto(telas.figma, bf), estilo_texto(telas.app, ba), cfg)
        rot = NOMES_DADO[motivo]
        troca = f"Figma {_aspas(tf)}, app {_aspas(ta)}" if tf or ta else ""
        if probs:
            d.tipo, d.severidade = "estilo", "erro"
            d.descricao = f"{rot} (dado do cenário) com estilo diferente do Figma: {'; '.join(probs)}" + \
                (f" — {troca}" if troca else "")
            d.medidas = {**d.medidas, "problemas": probs, "motivo": motivo}
        else:
            d.tipo, d.severidade = "dado", "info"
            d.descricao = f"{rot} diferente (dado do cenário): {troca} — estilo confere"
            d.medidas = {**d.medidas, "motivo": motivo}
        d.caixa_figma, d.caixa_app = telas.para_figma(bf), telas.para_app(ba)
        saida.append((d, bf, ba))
    vistos, unicos = set(), []                        # o mesmo texto pode vir do botão e de si mesmo
    for x in saida + novos:
        chave = (x[0].tipo, tuple(x[0].caixa_figma or ()))
        if chave not in vistos:
            vistos.add(chave); unicos.append(x)
    return unicos
