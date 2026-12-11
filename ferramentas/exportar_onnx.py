"""Converte os modelos para ONNX (roda uma vez, no ambiente de desenvolvimento, que tem PyTorch).

    python ferramentas/exportar_onnx.py

Gera, em modelos/:
  v5_etapa2.onnx       YOLO (entrada dinâmica: 1×3×H×W, H e W múltiplos de 32)
  ocr/latin_g2.onnx    reconhecedor do EasyOCR (entrada 1×1×64×W)
  ocr/latin_g2.json    lista de caracteres e quais ignorar (só português + inglês)

Depois disso o programa não precisa mais de PyTorch, ultralytics nem easyocr: só do onnxruntime.
"""
import json, shutil, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MODELOS = RAIZ / "modelos"


def exportar_yolo():
    from ultralytics import YOLO
    pt = MODELOS / "v5_etapa2.pt"
    saida = YOLO(str(pt)).export(format="onnx", imgsz=800, dynamic=True, simplify=True, opset=17)
    destino = MODELOS / "v5_etapa2.onnx"
    if Path(saida).resolve() != destino.resolve():
        shutil.move(saida, destino)
    print("YOLO ->", destino)


def exportar_ocr():
    import torch, easyocr
    leitor = easyocr.Reader(["pt", "en"], gpu=False, quantize=False, detector=False, verbose=False,
                            model_storage_directory=str(MODELOS / "ocr"), download_enabled=False)
    modelo = leitor.recognizer.eval()

    class SemPool(torch.nn.Module):
        """O mesmo forward do EasyOCR, trocando o AdaptiveAvgPool por uma média (exporta com largura livre)."""
        def __init__(self, m):
            super().__init__()
            self.m = m

        def forward(self, x):
            f = self.m.FeatureExtraction(x)                 # N, C, H', W'
            f = f.permute(0, 3, 1, 2).mean(dim=3)           # N, W', C
            f = self.m.SequenceModeling(f)
            return self.m.Prediction(f.contiguous())        # N, W', classes

    rede = SemPool(modelo).eval()
    exemplo = torch.randn(1, 1, 64, 256)
    with torch.no_grad():
        ref = modelo(exemplo, None)
        meu = rede(exemplo)
    assert torch.allclose(ref, meu, atol=1e-4), "a troca do pool mudou o resultado"
    destino = MODELOS / "ocr" / "latin_g2.onnx"
    torch.onnx.export(rede, (exemplo,), str(destino), input_names=["imagem"], output_names=["logits"],
                      dynamic_axes={"imagem": {3: "largura"}, "logits": {1: "passos"}}, opset_version=17,
                      dynamo=False)
    ignorar = sorted({leitor.character.index(c) + 1 for c in set(leitor.character) - set(leitor.lang_char)})
    (MODELOS / "ocr" / "latin_g2.json").write_text(json.dumps(
        {"caracteres": leitor.character, "ignorar": ignorar, "altura": 64}, ensure_ascii=False), encoding="utf-8")
    print("OCR  ->", destino)


if __name__ == "__main__":
    alvo = sys.argv[1:] or ["yolo", "ocr"]
    if "yolo" in alvo:
        exportar_yolo()
    if "ocr" in alvo:
        exportar_ocr()
