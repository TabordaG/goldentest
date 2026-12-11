"""Testes da API local (rodar: python tests/teste_api.py)."""
import sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import os, tempfile
os.environ["GOLDENTEST_DADOS"] = tempfile.mkdtemp()        # não mexe na configuração real
from fastapi.testclient import TestClient
from goldentest.api import app, TOKEN

c = TestClient(app, base_url="http://127.0.0.1")
H = {"X-Token": TOKEN}
falhas = 0


def checar(nome, cond):
    global falhas
    print(("  ok   " if cond else "  FALHA ") + nome)
    falhas += not cond


print("Segurança")
checar("sem token → 401", c.get("/api/status").status_code == 401)
checar("outro host → 403", TestClient(app, base_url="http://exemplo.com").get("/", headers=H).status_code == 403)
checar("interface abre", c.get("/").status_code == 200 and "GoldenTest" in c.get("/").text)

print("Comparação")
checar("status: modelos prontos", c.get("/api/status", headers=H).json()["prontos"])
ex = RAIZ / "exemplos"
with open(ex / "signin_figma.png", "rb") as f, open(ex / "signin_app_bug.png", "rb") as a:
    r = c.post("/api/comparar", headers=H, files={"figma": ("f.png", f, "image/png"), "app": ("a.png", a, "image/png")}).json()
checar("par com bug é REPROVADO", r["aprovado"] is False and r["divergencias"][0]["tipo"] == "deslocado")
caixa = r["divergencias"][0]["caixa_figma"]
r2 = c.post(f"/api/comparar/{r['id']}/refazer", headers=H, json={"ignorar": [[caixa[0] - 5, caixa[1] - 5, caixa[2] + 10, caixa[3] + 10]]}).json()
checar("ignorando a região do botão vira APROVADO", r2["aprovado"] is True)
checar("imagem original é servida", c.get(f"/api/imagem/{r['id']}/app", headers=H).headers["content-type"] == "image/png")
checar("relatório HTML para baixar", "APROVADO" in c.get(f"/api/relatorio/{r['id']}.html", headers=H).text)
with open(ex / "home_figma.png", "rb") as f:
    ruim = c.post("/api/comparar", headers=H, files={"figma": ("f.png", f, "image/png"), "app": ("a.png", b"xx", "image/png")})
checar("arquivo que não é imagem → erro 400", ruim.status_code == 400)

print("Configuração")
cfg = c.get("/api/config", headers=H).json()["atual"]
cfg["tolerancias"]["posicao_px"] = 30
c.put("/api/config", headers=H, json=cfg)
checar("tolerância maior aprova o exemplo", c.get("/api/exemplo", headers=H).json()["aprovado"] is True)
c.delete("/api/config", headers=H)
checar("restaurar padrão volta a reprovar", c.get("/api/exemplo", headers=H).json()["aprovado"] is False)

print(f"\n{'TUDO OK' if not falhas else f'{falhas} FALHA(S)'}")
sys.exit(1 if falhas else 0)
