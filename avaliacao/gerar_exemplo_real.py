"""Gera o exemplo "Home com dados reais": o app mostra outros dados (nome, cartão, lista maior) — o que NÃO é erro —
e tem 3 erros de verdade (cor do "Sell All", botão "Receive" sumiu, botão de busca maior).

  python avaliacao/gerar_exemplo_real.py     → exemplos/home_real_app.png e exemplos/home_real.json
O Figma (exemplos/home_real_figma.png) é a tela Home do kit, sem mudanças.
"""
import json
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
EX = RAIZ / "exemplos"
FONTES = Path("C:/Windows/Fonts")
FONTE = next((FONTES / f for f in ("seguisb.ttf", "segoeuib.ttf", "arialbd.ttf") if (FONTES / f).exists()), None)
FONTE_LEVE = next((FONTES / f for f in ("segoeui.ttf", "arial.ttf") if (FONTES / f).exists()), FONTE)


def ler(p):
    return cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR)


def tinta(img, caixa, limiar=120):
    """Fundo, cor do texto e retângulo da tinta dentro da caixa [x1,y1,x2,y2]."""
    x1, y1, x2, y2 = caixa
    p = img[y1:y2, x1:x2].astype(int)
    borda = np.concatenate([p[0], p[-1], p[:, 0], p[:, -1]])
    fundo = np.median(borda, axis=0)
    dist = np.abs(p - fundo).sum(axis=2)
    m = dist > limiar
    ys, xs = np.nonzero(m)
    forte = p[dist >= np.percentile(dist[m], 70)]
    return fundo.astype(int), np.median(forte, axis=0).astype(int), (x1 + xs.min(), y1 + ys.min(), x1 + xs.max(), y1 + ys.max())


def _altura(texto, tam, fonte=None):
    f = ImageFont.truetype(str(fonte or FONTE), tam)
    l, t, r, b = f.getbbox(texto)
    return b - t, f


def trocar_texto(img, caixa, antigo, novo, apagar="liso", fonte=None, direita=False):
    """Escreve `novo` no lugar de `antigo`, com o mesmo tamanho de letra, cor, início e topo."""
    fundo, cor, (ix1, iy1, ix2, iy2) = tinta(img, caixa)
    alvo = iy2 - iy1 + 1
    tam = min(range(8, 120), key=lambda t: abs(_altura(antigo, t, fonte)[0] - alvo))
    _, f = _altura(antigo, tam, fonte)
    x1, y1, x2, y2 = caixa
    if apagar == "liso":
        img[y1:y2, x1:x2] = fundo
    else:                                                   # fundo com textura (cartão): reconstrói
        m = np.zeros(img.shape[:2], np.uint8)
        m[iy1 - 3:iy2 + 4, ix1 - 3:ix2 + 4] = 255
        img[:] = cv2.inpaint(img, m, 7, cv2.INPAINT_TELEA)
    pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    d = ImageDraw.Draw(pil)
    l, t, _, _ = f.getbbox(antigo)
    x = ix1 - l
    if direita:                                             # mantém o fim do texto no mesmo lugar
        nl, _, nr, _ = f.getbbox(novo)
        x = ix2 + 1 - nr
    d.text((x, iy1 - t), novo, font=f, fill=tuple(int(c) for c in cor[::-1]))
    img[:] = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)


def main():
    fig = ler(EX / "home_real_figma.png")
    app = fig.copy()
    BRANCO = np.array([255, 255, 255])
    dados, erros = [], []

    # ---------- dados reais (não são erro) ----------
    trocar_texto(app, [169, 149, 470, 202], "Tanya Myroniuk", "Gabriel Moreira")
    dados.append({"o_que": "nome do usuário", "figma": "Tanya Myroniuk", "app": "Gabriel Moreira", "caixa": [169, 149, 301, 53]})
    trocar_texto(app, [70, 495, 230, 537], "AR Jonson", "G Moreira", apagar="textura")
    dados.append({"o_que": "titular do cartão", "figma": "AR Jonson", "app": "G Moreira", "caixa": [77, 499, 136, 34]})
    trocar_texto(app, [535, 410, 662, 480], "7852", "3019", apagar="textura")
    dados.append({"o_que": "últimos dígitos do cartão", "figma": "7852", "app": "3019", "caixa": [541, 414, 115, 63]})

    # lista de transações: uma compra nova no topo (o resto desce uma linha) e valores diferentes
    PASSO, TOPO, FIM = 128, 1005, 1462                     # altura de uma linha, início da lista, início da barra inferior
    lista = app[TOPO:FIM].copy()
    nova = app[1133:1133 + PASSO].copy()                    # a linha do Spotify serve de molde (ícone e estilo)
    sub = app.copy(); sub[TOPO:TOPO + PASSO] = nova
    trocar_texto(sub, [150, TOPO + 133 - PASSO + 3, 400, TOPO + 186 - PASSO + 3], "Spotify", "Spotify Premium")
    trocar_texto(sub, [150, TOPO + 186 - PASSO, 400, TOPO + 224 - PASSO], "Music", "Music", fonte=FONTE_LEVE)
    trocar_texto(sub, [560, TOPO + 155 - PASSO, 712, TOPO + 208 - PASSO], "- $12,99", "- $21,90", direita=True)
    nova = sub[TOPO:TOPO + PASSO].copy()
    # só o conteúdo das linhas desce; o fundo (branco + o círculo decorativo no topo da lista) fica no lugar
    CIRCULO_Y, CIRCULO_X = 1042 - TOPO, 600                  # o círculo invade a lista só acima disso, à direita
    fundo = np.full_like(lista, 255)
    fundo[:CIRCULO_Y, CIRCULO_X:] = lista[:CIRCULO_Y, CIRCULO_X:]
    descida = np.full_like(lista, 255)
    descida[PASSO:] = lista[: FIM - TOPO - PASSO]
    descida[PASSO:PASSO + CIRCULO_Y, CIRCULO_X:] = 255        # o pedaço do círculo não desce junto
    descida[:PASSO] = nova
    conteudo = np.abs(descida.astype(int) - 255).sum(axis=2) > 12
    novo_bloco = fundo.copy()
    novo_bloco[conteudo] = descida[conteudo]
    app[TOPO:FIM] = novo_bloco
    trocar_texto(app, [575, 1028 + PASSO, 712, 1080 + PASSO], "- $5,99", "- $7,49", direita=True)
    dados.append({"o_que": "lista de transações com um item a mais (Spotify Premium) e outro valor", "caixa": [20, TOPO, 700, FIM - TOPO]})

    # ---------- erros de verdade ----------
    # 1. "Sell All" deixa de ser azul (link) e fica cinza
    x1, y1, x2, y2 = 612, 930, 712, 978
    p = app[y1:y2, x1:x2].astype(int)
    fundo_local = np.median(np.concatenate([p[0], p[-1], p[:, 0], p[:, -1]]), axis=0)
    m = np.abs(p - fundo_local).sum(axis=2) > 60           # só a tinta azul do link
    peso = (np.abs(p - fundo_local).sum(axis=2) / np.abs(p - fundo_local).sum(axis=2).max())[..., None]
    alvo = np.array([135, 135, 135])
    p[m] = (p * (1 - peso) + alvo * peso)[m].astype(int)
    app[y1:y2, x1:x2] = p.clip(0, 255).astype(np.uint8)
    erros.append({"tipo": "cor", "o_que": "link “Sell All” cinza em vez de azul", "caixa": [617, 935, 91, 39]})
    # 2. o botão "Receive" some (ícone e rótulo)
    app[722:890, 215:350] = 255
    erros.append({"tipo": "removido", "o_que": "botão “Receive” não aparece", "caixa": [224, 730, 114, 152]})
    # 3. o botão de busca fica 30% maior
    bx1, by1, bx2, by2 = 620, 110, 715, 205
    botao = fig[by1:by2, bx1:bx2]
    g = cv2.resize(botao, None, fx=1.3, fy=1.3, interpolation=cv2.INTER_CUBIC)
    cx, cy = (bx1 + bx2) // 2, (by1 + by2) // 2
    app[by1:by2, bx1:bx2] = 255
    h, w = g.shape[:2]
    app[cy - h // 2:cy - h // 2 + h, min(cx - w // 2, 750 - w):min(cx - w // 2, 750 - w) + w] = g
    erros.append({"tipo": "tamanho", "o_que": "botão de busca 30% maior", "caixa": [625, 115, 85, 85]})

    # ---------- "foto" do celular: 1080 px, outra hora, leve desfoque e JPEG ----------
    app[20:70, 40:120] = 255
    trocar_texto_simples = Image.fromarray(cv2.cvtColor(app, cv2.COLOR_BGR2RGB))
    ImageDraw.Draw(trocar_texto_simples).text((49, 26), "10:27", font=ImageFont.truetype(str(FONTE), 30), fill=(0, 0, 0))
    app = cv2.cvtColor(np.array(trocar_texto_simples), cv2.COLOR_RGB2BGR)
    app = cv2.resize(app, (1080, round(1080 * app.shape[0] / app.shape[1])), interpolation=cv2.INTER_CUBIC)
    app = cv2.GaussianBlur(app, (3, 3), 0.6)
    ok, jpg = cv2.imencode(".jpg", app, [cv2.IMWRITE_JPEG_QUALITY, 90])
    cv2.imdecode(jpg, 1)
    cv2.imencode(".png", cv2.imdecode(jpg, 1))[1].tofile(str(EX / "home_real_app.png"))
    (EX / "home_real.json").write_text(json.dumps({"erros": erros, "dados_diferentes": dados}, indent=2, ensure_ascii=False),
                                       encoding="utf-8")
    print("ok:", EX / "home_real_app.png")


if __name__ == "__main__":
    main()
