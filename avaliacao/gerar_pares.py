"""Gera pares Figma x "app" sintético com defeitos sorteados (gabarito em gt/, não olhar antes de avaliar)."""
import json, os, random, sys
SUTIL = "sutil" in sys.argv
TEXTO = "texto" in sys.argv   # conjunto de defeitos de texto (cortado ou trocado)
VAL = "val" in sys.argv     # conjunto de validação: outras telas, intensidade sorteada por defeito
from pathlib import Path
import numpy as np, cv2

FIGMA = Path(os.environ.get("GOLDENTEST_FIGMA", r"G:\.shortcut-targets-by-id\1iHF-n4YAMzLa_HaMO40CE-5wEN9BN0mw\GoldenTest\figma_teste"))  # PNGs das telas do Figma
AQUI = Path(__file__).parent
SUF = "_texto" if TEXTO else ("_val" if VAL else ("_sutil" if SUTIL else ""))
PARES, GT = AQUI / f"pares{SUF}", AQUI / f"gt{SUF}"
PARES.mkdir(exist_ok=True); GT.mkdir(exist_ok=True)
TELAS = ["Sign-In", "Home", "Settings", "Send Money", "Profile", "Edit Profile"]   # a última é o controle (sem defeito)
rng = random.Random(99 if TEXTO else (4242 if VAL else (777 if SUTIL else 20261209)))
if TEXTO:
    TELAS = ["Sign-In", "Settings", "Profile", "Send Money", "Edit Profile", "Statistics", "Language",
             "Transaction History-1", "Add New Card", "Request Money", "History", "Search"]
if VAL:
    TELAS = ["Add New Card", "All Cards", "Edit Profile-1", "History-1", "Home-1", "Language-1", "Profile-1",
             "Request Money-1", "Search", "Send Money-1", "Statistics", "Transaction History", "Sign-In-1", "Sign-Up-1"]
CONTROLES = 2 if (VAL or TEXTO) else 1
if SUTIL:
    TELAS = ["Change Password", "History", "My-Cards", "Request Money", "Language", "Sign-Up"]

def candidatos(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    fundo = np.median(g)
    m = (np.abs(g.astype(int) - fundo) > 25).astype(np.uint8)
    m = cv2.dilate(m, np.ones((9, 15), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(m)
    H, W = g.shape
    out = []
    for x, y, w, h, a in st[1:]:
        if y < 0.06 * H or a < 300 or w > 0.9 * W or h > 0.25 * H or w < 20 or h < 14:
            continue
        out.append([int(x), int(y), int(w), int(h)])
    return out

def sobrepoe(a, b, folga=20):
    return not (a[0] + a[2] + folga < b[0] or b[0] + b[2] + folga < a[0] or a[1] + a[3] + folga < b[1] or b[1] + b[3] + folga < a[1])

def cor_fundo(img, x, y, w, h):
    H, W = img.shape[:2]
    x0, y0, x1, y1 = max(x - 4, 0), max(y - 4, 0), min(x + w + 4, W), min(y + h + 4, H)
    anel = np.concatenate([img[y0, x0:x1], img[y1 - 1, x0:x1], img[y0:y1, x0], img[y0:y1, x1 - 1]])
    return np.median(anel, axis=0)

def aplicar(img, tipo, b):
    x, y, w, h = b
    patch = img[y:y + h, x:x + w].copy()
    if tipo == "removido":
        img[y:y + h, x:x + w] = cor_fundo(img, *b); return b
    if tipo == "deslocado":
        dx, dy = ((rng.choice([-1, 1]) * rng.randint(3, 6), 0) if SUTIL and rng.random() < .5 else (0, rng.choice([-1, 1]) * rng.randint(3, 6))) if SUTIL else (rng.choice([-1, 1]) * rng.randint(10, 24), rng.choice([-1, 1]) * rng.randint(6, 16))
        img[y:y + h, x:x + w] = cor_fundo(img, *b)
        H, W = img.shape[:2]
        nx, ny = min(max(x + dx, 0), W - w), min(max(y + dy, 0), H - h)
        img[ny:ny + h, nx:nx + w] = patch
        return [min(x, nx), min(y, ny), w + abs(nx - x), h + abs(ny - y)]
    if tipo == "cor":
        hsv = cv2.cvtColor(patch, cv2.COLOR_BGR2HSV).astype(int)
        if SUTIL:   # tom levemente diferente: mais escuro/claro ~15%
            hsv[..., 2] = np.clip(hsv[..., 2] * rng.choice([0.8, 1.2]), 0, 255)
        else:
            hsv[..., 0] = (hsv[..., 0] + rng.randint(40, 80)) % 180
            hsv[..., 1] = np.clip(hsv[..., 1] + 90, 0, 255)
        img[y:y + h, x:x + w] = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR); return b
    if tipo == "tamanho":
        f = rng.choice([0.9, 1.1] if SUTIL else [0.75, 1.25])
        nw, nh = int(w * f), int(h * f)
        p2 = cv2.resize(patch, (nw, nh))
        img[y:y + h, x:x + w] = cor_fundo(img, *b)
        cx, cy = x + w // 2, y + h // 2
        H, W = img.shape[:2]
        nx, ny = min(max(cx - nw // 2, 0), W - nw), min(max(cy - nh // 2, 0), H - nh)
        img[ny:ny + nh, nx:nx + nw] = p2
        return [min(x, nx), min(y, ny), max(x + w, nx + nw) - min(x, nx), max(y + h, ny + nh) - min(y, ny)]

def eh_texto(b):
    return 16 <= b[3] <= 60 and b[2] / b[3] >= 2.2


def defeito_texto(img, b, outros):
    """'cortado': some o fim do texto. 'trocado': o rótulo vira o texto de outro componente."""
    x, y, w, h = b
    fundo = cor_fundo(img, *b)
    pares = [o for o in outros if o != b and abs(o[3] - h) <= 0.25 * h and o[2] >= 0.5 * w]
    if pares and rng.random() < 0.5:
        o = rng.choice(pares)
        p2 = img[o[1]:o[1] + o[3], o[0]:o[0] + o[2]].copy()
        p2 = cv2.resize(p2, (int(o[2] * h / o[3]), h))[:, :w]
        img[y:y + h, x:x + w] = fundo
        img[y:y + h, x:x + p2.shape[1]] = p2
        return "trocado"
    g = cv2.cvtColor(img[y:y + h, x:x + w], cv2.COLOR_BGR2GRAY).astype(int)
    tinta = np.nonzero((np.abs(g - int(np.mean(fundo))) > 40).any(axis=0))[0]
    if len(tinta) < 4:
        return None
    corte = tinta[0] + int((tinta[-1] - tinta[0]) * rng.uniform(0.45, 0.75))
    img[y:y + h, x + corte:x + w] = fundo
    return "cortado"


def ruido(img):
    """Diferenças inofensivas de renderização: um bloco desce 2 px, desfoque leve, escala do aparelho, JPEG."""
    H, W = img.shape[:2]
    y0 = int(0.70 * H)
    img[y0 + 2:] = img[y0:-2].copy()
    img = cv2.GaussianBlur(img, (0, 0), 0.7)
    img = cv2.resize(img, (1080, int(1080 * H / W)), interpolation=cv2.INTER_CUBIC)
    ok, enc = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 82])
    return cv2.imdecode(enc, cv2.IMREAD_COLOR)

for i, nome in enumerate(TELAS, 1):
    fig = cv2.imdecode(np.fromfile(str(FIGMA / f"{nome}.png"), np.uint8), cv2.IMREAD_COLOR)
    app = fig.copy()
    defeitos = []
    if TEXTO and i <= len(TELAS) - CONTROLES:
        cands = candidatos(fig); rng.shuffle(cands)
        textos = [c for c in cands if eh_texto(c)]
        escolhidos = []
        for c in textos:
            if len(escolhidos) == 2: break
            if all(not sobrepoe(c, e) for e in escolhidos):
                escolhidos.append(c)
        for b in escolhidos:
            modo = defeito_texto(app, b, textos)
            if modo:
                defeitos.append({"tipo": "texto", "modo": modo, "caixa_original": b, "regiao": b})
    elif i <= len(TELAS) - CONTROLES:
        cands = candidatos(fig); rng.shuffle(cands)
        tipos = rng.sample(["removido", "deslocado", "cor", "tamanho"], 3)
        escolhidos = []
        for c in cands:
            if len(escolhidos) == 3: break
            if all(not sobrepoe(c, e) for e in escolhidos):
                escolhidos.append(c)
        for t, b in zip(tipos, escolhidos):
            if VAL:
                SUTIL = rng.random() < 0.5
                globals()["SUTIL"] = SUTIL
            defeitos.append({"tipo": t, "sutil": SUTIL, "caixa_original": b, "regiao": aplicar(app, t, b)})
    cv2.imencode(".png", fig)[1].tofile(str(PARES / f"par{i}_figma.png"))
    cv2.imencode(".png", ruido(app))[1].tofile(str(PARES / f"par{i}_app.png"))
    (GT / f"par{i}.json").write_text(json.dumps({"tela": nome, "defeitos": defeitos}, indent=1))
print("ok:", len(TELAS), "pares em", PARES)
