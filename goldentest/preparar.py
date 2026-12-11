"""Etapa 1: deixa as duas telas na mesma escala, sem barra de status e alinhadas."""
from dataclasses import dataclass
from pathlib import Path
import numpy as np
import cv2


def ler_imagem(caminho):
    """Lê PNG/JPG (aceita acentos no caminho) como BGR."""
    return decodificar(np.fromfile(str(caminho), np.uint8), caminho)


def decodificar(dados, nome="imagem"):
    """Bytes de PNG/JPG/WebP → BGR (transparência vira fundo branco)."""
    img = cv2.imdecode(np.frombuffer(dados, np.uint8), cv2.IMREAD_UNCHANGED)
    if img is None:
        raise ValueError(f"Não consegui abrir a imagem: {nome}")
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    elif img.shape[2] == 4:                       # PNG com transparência: fundo branco
        alfa = img[..., 3:4].astype(np.float32) / 255
        img = (img[..., :3] * alfa + 255 * (1 - alfa)).astype(np.uint8)
    return img


@dataclass
class Telas:
    """Telas prontas para comparar e as contas para voltar às coordenadas originais."""
    figma: np.ndarray       # Figma sem a barra de status
    app: np.ndarray         # app na escala do Figma, sem barra de status, alinhado, mesma altura útil
    corte_figma: int        # px cortados do topo do Figma
    escala_app: float       # app original × escala = escala do Figma
    corte_app: int          # px cortados do topo do app (já na escala do Figma)
    desloc: tuple           # (dx, dy) do alinhamento global, na escala do Figma
    altura_util: int        # altura comum comparada
    figma_original: np.ndarray
    app_original: np.ndarray

    def para_figma(self, caixa):
        """[x1, y1, x2, y2] normalizada → [x, y, w, h] no PNG original do Figma."""
        x1, y1, x2, y2 = caixa
        return [int(round(x1)), int(round(y1 + self.corte_figma)), int(round(x2 - x1)), int(round(y2 - y1))]

    def para_app(self, caixa):
        """[x1, y1, x2, y2] normalizada → [x, y, w, h] no print original do app."""
        dx, dy = self.desloc
        s = self.escala_app
        x1, y1, x2, y2 = caixa
        return [int(round((x1 + dx) / s)), int(round((y1 + dy + self.corte_app) / s)),
                int(round((x2 - x1) / s)), int(round((y2 - y1) / s))]


def _deslocamento_global(a, b, limite=(24, 80)):
    """Deslocamento (dx, dy) do conteúdo de b em relação a a, por correlação de fase."""
    ga = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float32)
    gb = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY).astype(np.float32)
    janela = cv2.createHanningWindow((ga.shape[1], ga.shape[0]), cv2.CV_32F)
    (dx, dy), resposta = cv2.phaseCorrelate(ga, gb, janela)
    if resposta < 0.05 or abs(dx) > limite[0] or abs(dy) > limite[1]:
        return 0, 0
    return int(round(dx)), int(round(dy))


def preparar(figma_bgr, app_bgr, cfg):
    Hf, Wf = figma_bgr.shape[:2]
    Ha, Wa = app_bgr.shape[:2]
    s = Wf / Wa
    app_s = cv2.resize(app_bgr, (Wf, int(round(Ha * s))),
                       interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    cf = int(round(Hf * cfg["barra_status"]["figma"]))
    ca = int(round(app_s.shape[0] * cfg["barra_status"]["app"]))
    fig = figma_bgr[cf:]
    app = app_s[ca:]
    h = min(fig.shape[0], app.shape[0])
    dx = dy = 0
    if cfg.get("alinhar", True):
        dx, dy = _deslocamento_global(fig[:h], app[:h])
        if dx or dy:
            M = np.float32([[1, 0, -dx], [0, 1, -dy]])
            app = cv2.warpAffine(app, M, (app.shape[1], app.shape[0]), borderMode=cv2.BORDER_REPLICATE)
    return Telas(figma=fig[:h].copy(), app=app[:h].copy(), corte_figma=cf, escala_app=s, corte_app=ca,
                 desloc=(dx, dy), altura_util=h, figma_original=figma_bgr, app_original=app_bgr)
