"""Testes rápidos do GoldenTest (rodar: python tests/teste_basico.py)."""
import sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import numpy as np
import cv2
from goldentest import comparar_telas, carregar_config
from goldentest.preparar import ler_imagem, preparar

FIG = RAIZ / "exemplos" / "signin_figma.png"
cfg = carregar_config(usuario=False)
falhas = 0


def checar(nome, cond):
    global falhas
    print(("  ok   " if cond else "  FALHA ") + nome)
    falhas += not cond


fig = ler_imagem(FIG)

print("Preparação")
app = cv2.resize(fig, (1080, int(1080 * fig.shape[0] / fig.shape[1])))
t = preparar(fig, app, cfg)
checar("escala do app para a largura do Figma", abs(t.escala_app - fig.shape[1] / 1080) < 1e-6)
checar("sem deslocamento global numa cópia", t.desloc == (0, 0))
caixa = [100, 200, 300, 260]
fx, fy, fw, fh = t.para_figma(caixa)
ax, ay, aw, ah = t.para_app(caixa)
checar("coordenadas voltam ao Figma original", (fx, fy) == (100, 200 + t.corte_figma))
checar("coordenadas voltam ao app original", abs(ax - 100 / t.escala_app) <= 1 and abs(aw - 200 / t.escala_app) <= 1)
desc = np.full_like(fig, 255); desc[:-10] = fig[10:]        # conteúdo do app 10 px mais alto
t2 = preparar(fig, desc, cfg)
checar("alinhamento global acha o deslocamento de 10 px", abs(t2.desloc[1] + 10) <= 1)

print("Veredito")
res, _ = comparar_telas(fig, fig.copy(), cfg)
checar("tela idêntica é APROVADA", res.aprovado and not res.divergencias)
res, _ = comparar_telas(FIG, RAIZ / "exemplos" / "signin_app_ok.png", cfg)
checar("print fiel em outra proporção é APROVADO", res.aprovado)
res, _ = comparar_telas(FIG, RAIZ / "exemplos" / "signin_app_bug.png", cfg)
checar("botão 14 px mais baixo é REPROVADO", not res.aprovado)
checar("…e vira 1 divergência 'deslocado' de ~14 px",
       len(res.divergencias) == 1 and res.divergencias[0].tipo == "deslocado"
       and abs(res.divergencias[0].medidas["dy"] - 14) <= 2)
sem_email = fig.copy(); sem_email[440:475, 35:250] = 255      # some o rótulo "Email Address"
res, _ = comparar_telas(fig, sem_email, cfg)
checar("rótulo apagado é REPROVADO como 'removido'",
       not res.aprovado and any(d.tipo == "removido" for d in res.divergencias))
ignorado = carregar_config(usuario=False, ignorar_regioes=[[30, 430, 230, 50]])
res, _ = comparar_telas(fig, sem_email, ignorado)
checar("região ignorada não reprova", res.aprovado)

print("Texto (OCR)")
from goldentest import ocr
if ocr.disponivel():
    checar("OCR lê o título 'Sign In'", ocr.ler(fig, [40, 295, 260, 365])[0] == "Sign In")
    trocado = fig.copy(); trocado[440:475, 35:250] = 255
    cv2.putText(trocado, "Email Adress", (42, 466), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (40, 40, 40), 2, cv2.LINE_AA)
    res, _ = comparar_telas(fig, trocado, cfg)
    checar("rótulo com texto trocado é REPROVADO", not res.aprovado)
    checar("…e aparece como divergência de 'texto'", any(d.tipo == "texto" for d in res.divergencias))
    res, _ = comparar_telas(fig, fig.copy(), carregar_config(usuario=False))
    checar("tela idêntica com OCR ligado continua APROVADA", res.aprovado)
else:
    print("  (pulado: modelo de OCR não encontrado em modelos/ocr)")

print("Erro × dado do cenário")
from goldentest.dinamico import tipo_de_dado
checar("e-mail diferente é dado", tipo_de_dado("tanya@gmail.com", "gabriel@ufmt.br", set()) == "e-mail")
checar("valor diferente é dado", tipo_de_dado("- $5,99", "- $7,49", set()) == "valor")
checar("nome próprio diferente é dado", tipo_de_dado("Tanya Myroniuk", "Gabriel Moreira", set()) == "nome")
checar("rótulo fixo trocado NÃO é dado", tipo_de_dado("Settings", "Configurações", set()) is None)
checar("texto cortado NÃO é dado", tipo_de_dado("Transaction History", "Transaction Hist…", set()) is None)
checar("trocar por outro rótulo da tela NÃO é dado",
       tipo_de_dado("Tanya Myroniuk", "Edit Profile", {"editprofile"}) is None)

print("Relatório: descrição em título + linhas")
from goldentest.relatorio import detalhar
t, l = detalhar("Data (dado do cenário) com estilo diferente do Figma: linha de base 823 px acima; cor do texto diferente (ΔE 46)"
                " — Figma “15.4 By using this Application; y…”, app “15.4 By using; y…”")
checar("estilo do dado: título e 4 linhas, ';' dentro das aspas não quebra",
       t == "Data (dado do cenário) com estilo diferente do Figma" and len(l) == 4
       and l[2] == {"k": "Figma", "v": "“15.4 By using this Application; y…”"} and l[3]["k"] == "App")
checar("texto trocado: Figma e App em linhas próprias",
       detalhar("Texto: texto diferente: Figma “Settings”, app “Configurações”")
       == ("Texto", [{"v": "Texto diferente"}, {"k": "Figma", "v": "“Settings”"}, {"k": "App", "v": "“Configurações”"}]))
checar("lista: corta no travessão antes do 'Figma:'",
       detalhar("Lista com dados do cenário (ícones) — Figma: “A”, “B”; app: “C” — estrutura confere em 3 de 3 linha(s)")[0]
       == "Lista com dados do cenário (ícones)")
checar("sem separador: só o título", detalhar("Seção com 4 componentes deslocada 3 px para baixo")[1] == [])

print(f"\n{'TUDO OK' if not falhas else f'{falhas} FALHA(S)'}")
sys.exit(1 if falhas else 0)
