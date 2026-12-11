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
lst = c.get("/api/resultados", headers=H).json()
checar("lista de resultados traz a comparação (uma vez, já recomparada)",
       [x["id"] for x in lst].count(r["id"]) == 1 and next(x for x in lst if x["id"] == r["id"])["aprovado"] is True)
checar("imagem original é servida", c.get(f"/api/imagem/{r['id']}/app", headers=H).headers["content-type"] == "image/png")
import cv2, numpy as np
mini = cv2.imdecode(np.frombuffer(c.get(f"/api/imagem/{r['id']}/app?altura=80", headers=H).content, np.uint8), cv2.IMREAD_COLOR)
checar("miniatura com a altura pedida", mini is not None and mini.shape[0] == 80)
checar("relatório HTML para baixar", "APROVADO" in c.get(f"/api/relatorio/{r['id']}.html", headers=H).text)
checar("divergência traz título e linhas para a interface", "titulo" in r["divergencias"][0] and "linhas" in r["divergencias"][0])
geral = c.get("/api/relatorio/geral.html", headers=H)
checar("relatório geral em HTML", geral.status_code == 200 and "Relatório geral" in geral.text and 'id="tela-1"' in geral.text)
import io, zipfile
zg = zipfile.ZipFile(io.BytesIO(c.get("/api/relatorio/geral.zip", headers=H).content))
checar("relatório geral em ZIP (resumo + pasta por tela)", "relatorio_geral.html" in zg.namelist()
       and any(n.endswith("/relatorio.html") for n in zg.namelist()))
with open(ex / "home_figma.png", "rb") as f:
    ruim = c.post("/api/comparar", headers=H, files={"figma": ("f.png", f, "image/png"), "app": ("a.png", b"xx", "image/png")})
checar("arquivo que não é imagem → erro 400", ruim.status_code == 400)

print("Erro × dado do cenário (exemplo Home)")
e = c.get("/api/exemplo", headers=H).json()
tipos_erro = sorted(d["tipo"] for d in e["divergencias"] if d["severidade"] == "erro")
checar("exemplo REPROVADO com os 3 erros reais (cor, removido, tamanho)", e["aprovado"] is False and tipos_erro == ["cor", "removido", "tamanho"])
checar("nome, titular, número e lista viram dado do cenário (4)", e["dados"] == 4)
rem = next(d for d in e["divergencias"] if d["tipo"] == "removido")["caixa_figma"]
e2 = c.post(f"/api/comparar/{e['id']}/refazer", headers=H, json={"ignorar": [], "dinamicas": [[rem[0] - 5, rem[1] - 5, rem[2] + 10, rem[3] + 10]]}).json()
checar("marcar o botão sumido como dinâmico tira esse erro", e2["erros"] == 2 and e2["dinamicas"])

print("Configuração")
cfg = c.get("/api/config", headers=H).json()["atual"]
cfg["dinamico"]["ativo"] = False
c.put("/api/config", headers=H, json=cfg)
checar("sem separar dados, os dados viram erro", c.get("/api/exemplo", headers=H).json()["erros"] > 6)
c.delete("/api/config", headers=H)
checar("restaurar padrão volta a separar", c.get("/api/exemplo", headers=H).json()["dados"] == 4)

print(f"\n{'TUDO OK' if not falhas else f'{falhas} FALHA(S)'}")
sys.exit(1 if falhas else 0)
