"""Onde ficam os modelos e como baixá-los (GitHub Releases, com verificação SHA-256).

Ordem de busca da pasta de modelos:
  1. variável GOLDENTEST_MODELOS;
  2. pasta modelos/ do projeto (quando roda do código-fonte e os arquivos estão lá);
  3. pasta de dados do usuário (Windows: %LOCALAPPDATA%\\GoldenTest\\modelos; Linux: ~/.local/share/goldentest/modelos;
     Mac: ~/Library/Application Support/GoldenTest/modelos) — é para onde o executável baixa.
"""
import hashlib, json, os, sys, threading, urllib.request
from pathlib import Path

RAIZ = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))   # _MEIPASS: dentro do executável
MANIFESTO = json.loads((RAIZ / "modelos.json").read_text(encoding="utf-8"))


def pasta_dados():
    """Pasta de dados do usuário (modelos baixados, configuração salva). GOLDENTEST_DADOS muda o lugar."""
    if os.environ.get("GOLDENTEST_DADOS"):
        return Path(os.environ["GOLDENTEST_DADOS"])
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "GoldenTest"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / "GoldenTest"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "goldentest"
    return base


def _pasta_usuario():
    return pasta_dados() / "modelos"


def _completa(pasta):
    return all((pasta / a["caminho"]).exists() for a in MANIFESTO["arquivos"])


def pasta():
    if os.environ.get("GOLDENTEST_MODELOS"):
        return Path(os.environ["GOLDENTEST_MODELOS"])
    local = RAIZ / "modelos"
    if _completa(local):
        return local
    return _pasta_usuario()


def caminho(nome):
    """Caminho de um arquivo do manifesto ('yolo' ou 'ocr')."""
    a = next(a for a in MANIFESTO["arquivos"] if a["nome"] == nome)
    return pasta() / a["caminho"]


def prontos():
    return _completa(pasta())


# ---------- download (com progresso, para a interface mostrar) ----------
estado = {"fase": "verificando", "baixado": 0, "total": sum(a["tamanho"] for a in MANIFESTO["arquivos"]),
          "arquivo": "", "erro": None}
_trava = threading.Lock()


def _sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def garantir():
    """Baixa o que faltar (bloqueante). Atualiza `estado`. Devolve True se tudo ficou pronto."""
    with _trava:
        destino = pasta()
        try:
            ja = 0
            for a in MANIFESTO["arquivos"]:
                alvo = destino / a["caminho"]
                if alvo.exists():
                    ja += a["tamanho"]; estado["baixado"] = ja
                    continue
                estado.update(fase="baixando", arquivo=a["caminho"])
                alvo.parent.mkdir(parents=True, exist_ok=True)
                tmp = alvo.with_suffix(alvo.suffix + ".parcial")
                req = urllib.request.Request(a["url"], headers={"User-Agent": "GoldenTest"})
                with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
                    while bloco := r.read(1 << 16):
                        f.write(bloco)
                        estado["baixado"] = ja + f.tell()
                if _sha256(tmp) != a["sha256"]:
                    tmp.unlink(missing_ok=True)
                    raise RuntimeError(f"{a['caminho']}: arquivo baixado não confere (SHA-256)")
                tmp.replace(alvo)
                ja += a["tamanho"]
            estado.update(fase="pronto", arquivo="", baixado=estado["total"], erro=None)
            return True
        except Exception as e:
            estado.update(fase="erro", erro=str(e))
            return False


def iniciar_download():
    """Baixa em segundo plano (a interface acompanha por `estado`)."""
    if prontos():
        estado.update(fase="pronto", baixado=estado["total"])
        return
    if not _trava.locked():
        estado.update(fase="baixando", erro=None)
        threading.Thread(target=garantir, daemon=True).start()


def aquecer():
    """Carrega YOLO e OCR na memória (a primeira comparação fica rápida). Roda em segundo plano."""
    def _rodar():
        import time
        while not prontos():
            if estado["fase"] == "erro":
                return
            time.sleep(0.5)
        try:
            import numpy as np
            from . import config, detectar, ocr
            cfg = config.carregar()
            estado["aquecendo"] = True
            detectar.detectar(np.full((640, 360, 3), 255, np.uint8), cfg)
            if ocr.disponivel():
                ocr._leitor()
        except Exception:
            pass
        finally:
            estado["aquecendo"] = False
    threading.Thread(target=_rodar, daemon=True).start()
