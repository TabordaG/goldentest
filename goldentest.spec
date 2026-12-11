# Receita do PyInstaller para o GoldenTest.
#
#   pip install -r requirements.txt pyinstaller
#   pyinstaller goldentest.spec --noconfirm
#
# Gera dist/GoldenTest/ com dois programas que dividem as mesmas bibliotecas:
#   GoldenTest(.exe)      abre a interface (no Windows, sem janela de console)
#   goldentest-cli(.exe)  linha de comando: comparar / lote (com console; código de saída 0/1/2)
# Os modelos NÃO vão dentro: na primeira vez o programa baixa da Release do GitHub (modelos.json),
# confere o SHA-256 e guarda na pasta de dados do usuário.
import sys
from PyInstaller.utils.hooks import collect_submodules

eh_windows = sys.platform == "win32"

dados = [
    ("goldentest/web", "goldentest/web"),
    ("config/tolerancias.yaml", "config"),
    ("modelos.json", "."),
    ("exemplos/home_real_figma.png", "exemplos"),
    ("exemplos/home_real_app.png", "exemplos"),
]

ocultos = collect_submodules("uvicorn") + ["goldentest.app", "goldentest.api"]
fora = ["torch", "torchvision", "ultralytics", "easyocr", "skimage", "scipy", "matplotlib", "pandas",
        "tkinter", "IPython", "pytest", "httpx", "onnx", "onnxslim"]

a = Analysis(["ferramentas/entrada.py"], pathex=["."], datas=dados, hiddenimports=ocultos, excludes=fora,
             noarchive=False)
a.binaries = [b for b in a.binaries if "videoio_ffmpeg" not in b[0]]    # vídeo não é usado (−40 MB)
pyz = PYZ(a.pure)

janela = EXE(pyz, a.scripts, [], exclude_binaries=True, name="GoldenTest", console=False,
             icon="ferramentas/icone.ico" if eh_windows else None, upx=False)
cli = EXE(pyz, a.scripts, [], exclude_binaries=True, name="goldentest-cli", console=True,
          icon="ferramentas/icone.ico" if eh_windows else None, upx=False)

coll = COLLECT(janela, cli, a.binaries, a.datas, name="GoldenTest", upx=False)
