"""Reconhecedor de texto do EasyOCR (latin_g2) em ONNX, sem PyTorch nem easyocr.

Reproduz o `Reader.recognize(..., decoder="greedy")` do EasyOCR para caixas horizontais:
recorte → altura 64 (cv2 linear) → PIL bicúbico → [-1, 1] com borda repetida → rede →
softmax, zera os caracteres fora de pt/en, decodificação gulosa CTC e a mesma nota de confiança.
Se a confiança ficar abaixo de 0,1, tenta de novo com o contraste aumentado (como o EasyOCR).
"""
import json, math
from pathlib import Path
import numpy as np
import cv2
from PIL import Image

from .onnx_yolo import sessao


class Leitor:
    def __init__(self, caminho_onnx):
        self.caminho = str(caminho_onnx)
        meta = json.loads(Path(caminho_onnx).with_suffix(".json").read_text(encoding="utf-8"))
        self.caracteres = ["[blank]"] + list(meta["caracteres"])
        self.ignorar = np.array(meta["ignorar"], dtype=int)
        self.altura = int(meta.get("altura", 64))

    # ---------- preparação ----------
    def _recorte(self, cinza, caixa):
        x1, x2, y1, y2 = caixa
        H, W = cinza.shape
        x1, x2, y1, y2 = max(0, x1), min(x2, W), max(0, y1), min(y2, H)
        img = cinza[y1:y2, x1:x2]
        w, h = x2 - x1, y2 - y1
        if w <= 0 or h <= 0:
            return None, None
        razao = w / h
        if razao < 1.0:
            img = cv2.resize(img, (self.altura, int(self.altura / razao)), interpolation=cv2.INTER_LINEAR)
            razao = 1.0 / razao
        else:
            if int(self.altura * razao) == 0:
                return None, None
            img = cv2.resize(img, (int(self.altura * razao), self.altura), interpolation=cv2.INTER_LINEAR)
        return img, razao

    @staticmethod
    def _contraste(img, alvo=0.5):
        alto, baixo = np.percentile(img, 90), np.percentile(img, 10)
        if (alto - baixo) / np.maximum(10, alto + baixo) < alvo:
            img = (img.astype(int) - baixo + 25) * (200.0 / np.maximum(10, alto - baixo))
            img = np.clip(img, 0, 255).astype(np.uint8)
        return img

    def _tensor(self, img, largura_max, contraste):
        if contraste:
            img = self._contraste(img)
        pil = Image.fromarray(img, "L")
        w, h = pil.size
        nw = min(largura_max, math.ceil(self.altura * w / float(h)))
        a = np.asarray(pil.resize((nw, self.altura), Image.BICUBIC), dtype=np.float32) / 255.0
        a = (a - 0.5) / 0.5
        t = np.empty((1, 1, self.altura, largura_max), np.float32)
        t[0, 0, :, :nw] = a
        if nw < largura_max:
            t[0, 0, :, nw:] = a[:, nw - 1:nw]
        return t

    # ---------- rede + decodificação ----------
    def _prever(self, t):
        s = sessao(self.caminho)
        logits = s.run(None, {s.get_inputs()[0].name: t})[0][0]           # passos × classes
        e = np.exp(logits - logits.max(1, keepdims=True))
        p = e / e.sum(1, keepdims=True)
        p[:, self.ignorar] = 0.0
        p = p / p.sum(1, keepdims=True)
        idx = p.argmax(1)
        novo = np.insert(idx[1:] != idx[:-1], 0, True) & (idx != 0)
        texto = "".join(self.caracteres[i] for i in idx[novo])
        maxp = p.max(1)[idx != 0]
        if not len(maxp):
            maxp = np.array([0.0])
        conf = float(maxp.prod() ** (2.0 / np.sqrt(len(maxp))))
        return texto, conf

    def recognize(self, cinza, horizontal_list=None, free_list=None, detail=1, paragraph=False, **_):
        """Mesmo formato do EasyOCR: [(caixa 4 pontos, texto, confiança)], ordenado de cima para baixo."""
        if not horizontal_list:
            horizontal_list = [[0, cinza.shape[1], 0, cinza.shape[0]]]
        saida = []
        for caixa in horizontal_list:
            img, razao = self._recorte(cinza, [int(v) for v in caixa])
            if img is None:
                continue
            largura_max = math.ceil(max(1, razao)) * self.altura
            largura_max = math.ceil(largura_max / self.altura) * self.altura   # como o EasyOCR (ceil da razão)
            texto, conf = self._prever(self._tensor(img, largura_max, False))
            if conf < 0.1:
                t2, c2 = self._prever(self._tensor(img, largura_max, True))
                if c2 >= conf:
                    texto, conf = t2, c2
            x1, x2, y1, y2 = caixa
            saida.append(([[x1, y1], [x2, y1], [x2, y2], [x1, y2]], texto, conf))
        saida.sort(key=lambda r: r[0][0][1])
        return saida if detail else [r[1] for r in saida]
