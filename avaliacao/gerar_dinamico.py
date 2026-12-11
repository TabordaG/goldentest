"""Conjunto "dados reais": o app mostra outros dados (nome, e-mail, itens de lista) — o que NÃO é erro —
e tem erros de verdade. Gabarito com as duas coisas: "defeitos" (têm de ser apontados) e "dados" (têm de
aparecer como dado do cenário, nunca como erro).

  python avaliacao/gerar_dinamico.py   (GOLDENTEST_FIGMA aponta a pasta dos PNGs do Figma)
"""
import json, os, shutil
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

import gerar_exemplo_real as base
from gerar_exemplo_real import ler, trocar_texto, tinta, FONTE, FONTE_LEVE

AQUI = Path(__file__).parent
FIGMA = Path(os.environ.get("GOLDENTEST_FIGMA", r"G:\.shortcut-targets-by-id\1iHF-n4YAMzLa_HaMO40CE-5wEN9BN0mw\GoldenTest\figma_teste"))
PARES, GT = AQUI / "pares_dinamico", AQUI / "gt_dinamico"


def caixa_xywh(c):
    return [int(c[0]), int(c[1]), int(c[2] - c[0]), int(c[3] - c[1])]


def foto_do_celular(app, hora="10:27"):
    """Como um print de celular: outra hora na barra de status, 1080 px, leve desfoque e JPEG."""
    fundo, cor, (x1, y1, x2, y2) = tinta(app, [40, 18, 130, 72])
    app[y1 - 3:y2 + 4, x1 - 3:x2 + 4] = fundo
    pil = Image.fromarray(cv2.cvtColor(app, cv2.COLOR_BGR2RGB))
    ImageDraw.Draw(pil).text((x1, y1 - 6), hora, font=ImageFont.truetype(str(FONTE), 30), fill=tuple(int(c) for c in cor[::-1]))
    app = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
    app = cv2.resize(app, (1080, round(1080 * app.shape[0] / app.shape[1])), interpolation=cv2.INTER_CUBIC)
    app = cv2.GaussianBlur(app, (3, 3), 0.6)
    ok, jpg = cv2.imencode(".jpg", app, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return cv2.imdecode(jpg, 1)


def apagar(img, caixa):
    fundo, _, _ = tinta(img, caixa)
    x1, y1, x2, y2 = caixa
    img[y1:y2, x1:x2] = fundo


def trocar_matiz(img, caixa, de=(95, 130), para=60):
    """Muda a cor (matiz) dos pixels saturados de uma faixa de matiz (azul → verde, por exemplo)."""
    x1, y1, x2, y2 = caixa
    hsv = cv2.cvtColor(img[y1:y2, x1:x2], cv2.COLOR_BGR2HSV)
    m = (hsv[..., 1] > 70) & (hsv[..., 0] >= de[0]) & (hsv[..., 0] <= de[1])
    hsv[..., 0][m] = para
    img[y1:y2, x1:x2] = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def ampliar(img, fig, caixa, fator):
    x1, y1, x2, y2 = caixa
    fundo, _, _ = tinta(fig, caixa)
    g = cv2.resize(fig[y1:y2, x1:x2], None, fx=fator, fy=fator, interpolation=cv2.INTER_CUBIC)
    img[y1:y2, x1:x2] = fundo
    h, w = g.shape[:2]
    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
    img[cy - h // 2:cy - h // 2 + h, cx - w // 2:cx - w // 2 + w] = g


def girar_lista(app, topo, fim, passo, x1=0, x2=None):
    """Lista mostra outros itens: cada linha recebe o conteúdo da linha de baixo; a última recebe a primeira."""
    x2 = x2 or app.shape[1]
    n = (fim - topo) // passo                      # só as linhas inteiras (a cortada pela barra fica como está)
    fim = topo + n * passo
    bloco = app[topo:fim, x1:x2].copy()
    novo = np.full_like(bloco, 255)
    for i in range(n):
        orig = (i + 1) % n
        a, b = orig * passo, min((orig + 1) * passo, bloco.shape[0])
        d = i * passo
        h = min(b - a, bloco.shape[0] - d)
        if h > 0:
            novo[d:d + h] = bloco[a:a + h]
    app[topo:fim, x1:x2] = novo


def tela_signin():
    fig = ler(FIGMA / "Sign-In.png"); app = fig.copy()
    trocar_texto(app, [115, 505, 520, 550], "tanyamyroniuk@gmail.com", "gabriel.moreira@ufmt.br", fonte=FONTE_LEVE)
    dados = [{"o_que": "e-mail no campo", "regiao": [120, 505, 400, 45]}]
    trocar_matiz(app, [39, 815, 709, 928], para=55)
    apagar(app, [36, 606, 182, 642])
    defeitos = [{"tipo": "cor", "o_que": "botão Sign In verde em vez de azul", "regiao": caixa_xywh([39, 815, 709, 928])},
                {"tipo": "removido", "o_que": "rótulo Password não aparece", "regiao": caixa_xywh([40, 611, 177, 637])}]
    return fig, app, defeitos, dados


def tela_profile():
    fig = ler(FIGMA / "Profile.png"); app = fig.copy()
    trocar_texto(app, [215, 272, 520, 328], "Tanya Myroniuk", "Gabriel Moreira")
    trocar_texto(app, [218, 332, 440, 376], "Senior Designer", "Mestrando UFMT", fonte=FONTE_LEVE)
    dados = [{"o_que": "nome do usuário", "regiao": [220, 278, 300, 45]},
             {"o_que": "cargo do usuário", "regiao": [222, 337, 220, 34]}]
    _, _, (sx1, sy1, sx2, sy2) = tinta(fig, [100, 1125, 420, 1170])
    trocar_texto(app, [sx1 - 4, sy1 - 6, sx2 + 6, sy2 + 8], "Settings", "Configurações", fonte=FONTE_LEVE)
    apagar(app, [660, 793, 706, 841])
    defeitos = [{"tipo": "texto", "o_que": "menu Settings virou Configurações", "regiao": caixa_xywh([sx1, sy1, sx2, sy2])},
                {"tipo": "removido", "o_que": "selo de notificações (2) não aparece", "regiao": caixa_xywh([665, 798, 701, 836])}]
    return fig, app, defeitos, dados


def tela_historico():
    fig = ler(FIGMA / "Transaction History.png"); app = fig.copy()
    girar_lista(app, 322, 1460, 128, 0, 730)
    trocar_texto(app, [560, 355, 712, 415], "- $12,99", "- $15,90", direita=True)
    dados = [{"o_que": "lista com outros itens e valores", "regiao": [30, 330, 690, 1120]}]
    apagar(app, [608, 242, 716, 292])
    ampliar(app, fig, [185, 112, 568, 176], 1.2)
    defeitos = [{"tipo": "removido", "o_que": "link See All não aparece", "regiao": caixa_xywh([615, 247, 711, 286])},
                {"tipo": "tamanho", "o_que": "título 20% maior", "regiao": caixa_xywh([189, 118, 563, 170])}]
    return fig, app, defeitos, dados


def main():
    PARES.mkdir(exist_ok=True); GT.mkdir(exist_ok=True)
    # par 1: a Home do exemplo (gerar_exemplo_real.py)
    base.main()
    shutil.copy(base.EX / "home_real_figma.png", PARES / "par1_figma.png")
    shutil.copy(base.EX / "home_real_app.png", PARES / "par1_app.png")
    h = json.loads((base.EX / "home_real.json").read_text(encoding="utf-8"))
    (GT / "par1.json").write_text(json.dumps({"tela": "Home", "defeitos": [{**e, "regiao": e["caixa"]} for e in h["erros"]],
                                              "dados": [{**d, "regiao": d["caixa"]} for d in h["dados_diferentes"]]},
                                             indent=2, ensure_ascii=False), encoding="utf-8")
    for i, (nome, f) in enumerate([("Sign-In", tela_signin), ("Profile", tela_profile),
                                   ("Transaction History", tela_historico)], 2):
        fig, app, defeitos, dados = f()
        cv2.imencode(".png", fig)[1].tofile(str(PARES / f"par{i}_figma.png"))
        cv2.imencode(".png", foto_do_celular(app))[1].tofile(str(PARES / f"par{i}_app.png"))
        (GT / f"par{i}.json").write_text(json.dumps({"tela": nome, "defeitos": defeitos, "dados": dados},
                                                    indent=2, ensure_ascii=False), encoding="utf-8")
    print("ok:", PARES)


if __name__ == "__main__":
    main()
