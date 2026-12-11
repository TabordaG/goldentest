"""Pipeline completo: comparar_telas(figma, app) → (Resultado, Telas)."""
import time
import numpy as np
from . import config as _config
from .preparar import ler_imagem, preparar
from .detectar import detectar
from .casar import casar
from .comparar import cinza, mapa_diferenca, pixels_mudados, diferenca_cor
from .residual import dif_compensada, mapa_residual, regioes, analisar
from .veredito import agrupar_secoes, limpar_aninhados, fundir_vizinhos, ignorar, decidir, _direcao
from .tipos import Divergencia, Resultado, NOMES
from . import ocr, dinamico

MIN_PX = 12          # pixels mudados para uma divergência ser real (e não ruído de compressão)


def _uniao(a, b):
    return [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]


def _aspas(t, n=40):
    return f"“{t if len(t) <= n else t[:n - 1] + '…'}”"


def _texto(tipo, nome, med):
    rotulo = f" {_aspas(med['texto_figma'])}" if med.get("texto_figma") and tipo != "texto" else ""
    if tipo == "texto":
        return (f"{nome}: texto diferente: Figma {_aspas(med.get('texto_figma', ''))}, "
                f"app {_aspas(med.get('texto_app', '')) if med.get('texto_app') else '(sem texto)'}")
    nome = nome + rotulo
    if tipo == "tamanho":
        pct = (med["escala"] - 1) * 100
        return f"{nome}: {abs(pct):.0f}% {'maior' if pct > 0 else 'menor'} que no Figma"
    if tipo == "deslocado":
        return f"{nome}: deslocado {_direcao(med['dx'], med['dy'])}"
    if tipo == "cor":
        return f"{nome}: cor diferente (ΔE {med['deltaE']:.0f})"
    if tipo == "removido":
        return f"{nome}: está no Figma e não aparece no app"
    if tipo == "novo":
        return f"{nome}: aparece no app e não existe no Figma"
    return f"{nome}: conteúdo diferente do Figma"


def comparar_telas(figma, app, cfg=None):
    """figma, app: caminho da imagem ou array BGR. Devolve (Resultado, Telas)."""
    cfg = cfg or _config.carregar()
    t0 = time.time()
    fig_img = ler_imagem(figma) if not isinstance(figma, np.ndarray) else figma
    app_img = ler_imagem(app) if not isinstance(app, np.ndarray) else app
    telas = preparar(fig_img, app_img, cfg)
    tol, achou_min = cfg["tolerancias"], cfg["busca"]["achou_min"]
    usar_ocr = cfg.get("texto", {}).get("comparar", True) and ocr.disponivel()

    comps_f = detectar(telas.figma, cfg)
    comps_a = detectar(telas.app, cfg)
    gf, ga = cinza(telas.figma), cinza(telas.app)
    pares, sobras_f, sobras_a = casar(gf, ga, comps_f, comps_a, cfg)
    mapa = mapa_diferenca(telas.figma, telas.app)

    achados = []                    # (Divergencia, caixa_f_norm, caixa_a_norm)

    def registrar(tipo, nome, med, cf, ca, classe="", severidade="erro", descricao=None):
        d = Divergencia(tipo=tipo, descricao=descricao or _texto(tipo, nome, med), classe=classe, medidas=med,
                        caixa_figma=telas.para_figma(cf), caixa_app=telas.para_app(ca), severidade=severidade)
        achados.append((d, cf, ca))
        return achados[-1]

    # 1) componentes achados no app: mudou de tamanho, de lugar ou de cor?
    for p in pares:
        if p.semelhanca < achou_min:
            continue                                   # incerto: a análise residual decide
        c = p.figma
        (fx, fy) = c.centro
        dx = (p.caixa_app[0] + p.caixa_app[2]) / 2 - fx
        dy = (p.caixa_app[1] + p.caixa_app[3]) / 2 - fy
        de = diferenca_cor(telas.figma, telas.app, c.caixa, p.caixa_app)
        med = {"dx": round(dx, 1), "dy": round(dy, 1), "distancia_px": round(float(np.hypot(dx, dy)), 1),
               "escala": round(p.escala, 3), "deltaE": round(de, 1), "semelhanca": round(p.semelhanca, 3)}
        if abs(p.escala - 1) * 100 > tol["tamanho_pct"]:
            tipo = "tamanho"
        elif np.hypot(dx, dy) > tol["posicao_px"]:
            tipo = "deslocado"
        elif de > tol["cor_deltaE"]:
            tipo = "cor"
        else:
            tipo = None
        d, _ = dif_compensada(gf, ga, c.caixa, p.caixa_app)
        mudou_dentro = d is not None and d.sum() >= MIN_PX
        # texto: só lê quando o conteúdo do componente mudou (depois de compensar o movimento)
        if usar_ocr and c.classe in ocr.TEXTUAIS and mudou_dentro:
            tf, ta, diferente = ocr.comparar(telas.figma, c.caixa, telas.app, p.caixa_app, cfg)
            med.update(texto_figma=tf, texto_app=ta)
            if diferente:
                tipo = "texto"
        if tipo is None:
            continue
        if tipo == "cor" and not mudou_dentro:         # a cor só vale se os pixels mudam no lugar certo
            continue
        if tipo in ("tamanho", "deslocado") and pixels_mudados(mapa, _uniao(c.caixa, p.caixa_app)) < MIN_PX:
            continue
        registrar(tipo, c.nome, med, c.caixa, p.caixa_app, c.classe)

    # 2) sobras do casamento: sumiu do app / apareceu no app
    for c, tipo in [(c, "removido") for c in sobras_f] + [(a, "novo") for a in sobras_a]:
        if pixels_mudados(mapa, c.caixa) >= max(MIN_PX, 0.05 * c.largura * c.altura):
            med = {"confianca": round(c.conf, 2)}
            if usar_ocr and c.classe in ocr.TEXTUAIS:
                if tipo == "removido":
                    tf, ta, diferente = ocr.comparar(telas.figma, c.caixa, telas.app, c.caixa, cfg)
                    if ta and diferente:                # ainda há texto ali, só que outro
                        med.update(texto_figma=tf, texto_app=ta)
                        tipo = "texto"
                    elif tf:
                        med["texto_figma"] = tf
                else:
                    t, conf = ocr.ler(telas.app, c.caixa)
                    if t and conf >= 0.3:
                        med["texto_figma"] = t
            registrar(tipo, c.nome, med, c.caixa, c.caixa, c.classe)

    # 3) análise residual: o que mudou e não foi explicado acima
    R = mapa_residual(mapa, gf, ga, pares, achou_min)
    for _, cf, ca in achados:                      # o que já foi relatado não conta de novo (com folga
        for cx in (cf, ca):                            # para a borda suavizada do componente)
            x1, y1, x2, y2 = (int(round(v)) for v in cx)
            R[max(y1 - 6, 0):max(y2 + 6, 0), max(x1 - 6, 0):max(x2 + 6, 0)] = 0
    for caixa in regioes(R):
        r = analisar(caixa, telas, gf, ga, cfg)
        if r is None:
            continue
        tipo, med, ca = r
        if tipo in ("sem_medida", "conteudo"):
            if usar_ocr:
                tf, ta, diferente = ocr.comparar(telas.figma, caixa, telas.app, ca, cfg, exigente=True)
                if diferente and (tf or ta):
                    tipo = "texto"; med = {**med, "texto_figma": tf, "texto_app": ta}
            if tipo == "sem_medida":
                continue
        # nome: o menor componente detectado que contém a região, se houver
        dono = [c for c in comps_f if c.caixa[0] <= caixa[0] + 4 and c.caixa[1] <= caixa[1] + 4
                and c.caixa[2] >= caixa[2] - 4 and c.caixa[3] >= caixa[3] - 4]
        nome = (f"Elemento dentro de {min(dono, key=lambda c: c.largura * c.altura).nome}"
                if dono else "Elemento")
        registrar(tipo, nome, med, caixa, ca)

    # 4) erro × dado do cenário real (listas dinâmicas, textos de dados, regiões marcadas)
    achados = dinamico.aplicar(list(achados), telas, comps_f, comps_a, cfg, registrar)

    divs = [d for d, _, _ in achados]
    divs = agrupar_secoes(divs, cfg)
    divs = limpar_aninhados(divs)
    divs = fundir_vizinhos(divs)
    if usar_ocr:                                       # "Elemento" sem nome: se for um texto, diz qual
        for d in divs:
            if d.descricao.startswith("Elemento") and d.tipo in ("cor", "removido", "deslocado", "tamanho") \
                    and d.caixa_figma and not d.medidas.get("texto_figma"):
                x, y, w, h = d.caixa_figma
                b = [x, y - telas.corte_figma, x + w, y - telas.corte_figma + h]
                # o texto detectado que contém a mancha (a mancha às vezes pega só parte das letras)
                def inter(c):
                    return max(0, min(c[2], b[2]) - max(c[0], b[0])) * max(0, min(c[3], b[3]) - max(c[1], b[1]))
                donos = [c for c in comps_f if c.classe == "Texto" and inter(c.caixa) >= 0.5 * w * h]
                alvo = (min(donos, key=lambda c: c.largura * c.altura).caixa if donos else
                        ocr.estender_linha(telas.figma, [b[0], b[1] - 4, b[2], b[3] + 4]))
                donos = donos or [None]
                t, conf = ocr.ler(telas.figma, alvo)
                if conf >= 0.5 and len(ocr.chave(t)) >= 2:
                    d.medidas = {**d.medidas, "texto_figma": t}
                    d.descricao = _texto(d.tipo, "Texto", d.medidas)
                    if donos:
                        d.caixa_figma = telas.para_figma([min(alvo[0], b[0]), min(alvo[1], b[1]), max(alvo[2], b[2]), max(alvo[3], b[3])])
    divs = ignorar(divs, cfg.get("ignorar_regioes") or [])
    aprovado = decidir(divs, cfg)
    info = {"componentes_figma": len(comps_f), "componentes_app": len(comps_a), "pares": len(pares),
            "escala_app": round(telas.escala_app, 4), "alinhamento_px": telas.desloc,
            "altura_comparada_px": telas.altura_util,
            "altura_figma_px": int(fig_img.shape[0] - telas.corte_figma),
            "altura_app_px": int(round(app_img.shape[0] * telas.escala_app)) - telas.corte_app,
            "ocr": usar_ocr, "tempo_s": round(time.time() - t0, 2)}
    return Resultado(aprovado=aprovado, divergencias=divs, info=info), telas
