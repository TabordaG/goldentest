"""Avalia o GoldenTest nos pares sintéticos com gabarito (gt/ e gt_sutil/).

Mede, por conjunto:
- veredito: acertos (pares com defeito devem REPROVAR; o par de controle deve APROVAR);
- divergências: defeitos achados (revocação) e alarmes falsos;
- no conjunto "dados reais": quantos dados do cenário foram reconhecidos como dado (e não como erro).
Uso:  python avaliacao/rodar_avaliacao.py [--relatorios]
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from goldentest import comparar_telas, carregar_config
from goldentest.relatorio import salvar

AQUI = Path(__file__).parent


def toca(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    return max(0, x2 - x1) * max(0, y2 - y1) >= 0.25 * min(a[2] * a[3], b[2] * b[3])


def avaliar(conjunto, cfg, relatorios=False):
    pares, gts = AQUI / f"pares{conjunto}", AQUI / f"gt{conjunto}"
    tot = dict(defeitos=0, achados=0, falsos=0, veredito_ok=0, pares=0, tempo=0.0, dados=0, dados_ok=0)
    por_tipo = {}
    for g in sorted(gts.glob("par*.json")):
        gt = json.loads(g.read_text(encoding="utf-8"))
        res, telas = comparar_telas(pares / f"{g.stem}_figma.png", pares / f"{g.stem}_app.png", cfg)
        if relatorios:
            salvar(res, telas, AQUI / "relatorios" / f"{conjunto.strip('_') or 'gritante'}_{g.stem}")
        caixas = [d.caixa_figma for d in res.divergencias if d.severidade == "erro"]
        achados = [any(toca(c, d["regiao"]) for c in caixas) for d in gt["defeitos"]]
        falsos = [c for c in caixas if not any(toca(c, d["regiao"]) for d in gt["defeitos"])]
        infos = [d.caixa_figma for d in res.divergencias if d.severidade == "info"]
        dados_ok = [any(toca(c, d["regiao"]) for c in infos) for d in gt.get("dados", [])]
        tot["dados"] += len(dados_ok); tot["dados_ok"] += sum(dados_ok)
        deve_reprovar = len(gt["defeitos"]) > 0
        ok = (not res.aprovado) == deve_reprovar
        for d, a in zip(gt["defeitos"], achados):
            t = por_tipo.setdefault(d["tipo"], [0, 0]); t[0] += a; t[1] += 1
            if "sutil" in d:
                t = por_tipo.setdefault("(sutis)" if d["sutil"] else "(gritantes)", [0, 0]); t[0] += a; t[1] += 1
        tot["defeitos"] += len(achados); tot["achados"] += sum(achados); tot["falsos"] += len(falsos)
        tot["veredito_ok"] += ok; tot["pares"] += 1; tot["tempo"] += res.info["tempo_s"]
        perdidos = [d["tipo"] for d, a in zip(gt["defeitos"], achados) if not a]
        print(f"  {g.stem} {gt['tela']:16s} {'REPROVADO' if not res.aprovado else 'APROVADO '} "
              f"{'✔' if ok else '✘'} | achou {sum(achados)}/{len(achados)} {perdidos or ''} | falsos {len(falsos)}"
              + (f" | dados reconhecidos {sum(dados_ok)}/{len(dados_ok)}" if dados_ok else ""))
    print(f"  → veredito certo {tot['veredito_ok']}/{tot['pares']} | defeitos achados {tot['achados']}/{tot['defeitos']} "
          f"| alarmes falsos {tot['falsos']} | {tot['tempo'] / tot['pares']:.1f} s por par"
          + (f" | dados reconhecidos {tot['dados_ok']}/{tot['dados']}" if tot["dados"] else ""))
    print("    por tipo: " + ", ".join(f"{k} {a}/{n}" for k, (a, n) in sorted(por_tipo.items())))
    return tot


if __name__ == "__main__":
    cfg = carregar_config(usuario=False)        # padrão do projeto (ignora ajustes salvos pela interface)
    conjuntos = [("GRITANTE", ""), ("SUTIL", "_sutil"), ("VALIDAÇÃO (telas e sorteio novos)", "_val"),
                 ("TEXTO (cortado ou trocado)", "_texto"), ("DADOS REAIS (erro × dado do cenário)", "_dinamico")]
    if "--so-dinamico" in sys.argv:
        conjuntos = conjuntos[4:]
    if "--so-texto" in sys.argv:
        conjuntos = conjuntos[3:4]
    if "--so-val" in sys.argv:
        conjuntos = conjuntos[2:3]
    for nome, suf in conjuntos:
        print(nome)
        avaliar(suf, cfg, "--relatorios" in sys.argv)
