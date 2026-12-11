"""Linha de comando do GoldenTest.

  python -m goldentest                      abre a interface (o mesmo que "interface")
  python -m goldentest comparar FIGMA.png APP.png [--saida PASTA] [--config ARQ.yaml] [--abrir]
  python -m goldentest lote PASTA [--saida PASTA]       (pares NOME_figma.png + NOME_app.png)

Código de saída: 0 = aprovado, 1 = reprovado, 2 = erro (como um golden test na esteira de CI).
"""
import argparse, sys, webbrowser
from pathlib import Path
from . import config
from .nucleo import comparar_telas
from .relatorio import item_geral, pagina_geral, salvar


def _imprimir(res, destino):
    print(("✔ APROVADO" if res.aprovado else "✘ REPROVADO") + f"  ({len(res.divergencias)} divergência(s))")
    for d in res.divergencias:
        print(f"  {d.numero:>2}. [{ {'erro': 'REPROVA', 'aviso': 'aviso', 'info': 'dado'}[d.severidade] }] {d.descricao}")
    print(f"Relatório: {destino}")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] == "interface":
        from .app import main as interface
        return interface(argv[1:])
    ap = argparse.ArgumentParser(prog="goldentest", description="Compara a tela do Figma com o print do app.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("interface", help="abre a interface gráfica (padrão sem argumentos)")
    c = sub.add_parser("comparar", help="compara um par de telas")
    c.add_argument("figma"); c.add_argument("app")
    c.add_argument("--saida", default=None, help="pasta do relatório (padrão: relatorios/<nome>)")
    c.add_argument("--config", default=None)
    c.add_argument("--abrir", action="store_true", help="abre o relatório no navegador")
    l = sub.add_parser("lote", help="compara todos os pares NOME_figma.* + NOME_app.* de uma pasta")
    l.add_argument("pasta"); l.add_argument("--saida", default="relatorios"); l.add_argument("--config", default=None)
    a = ap.parse_args(argv)

    try:
        from . import modelos
        if not modelos.prontos():                # primeira vez (executável): baixa os modelos da Release
            print(f"Baixando os modelos ({modelos.estado['total'] / 1e6:.0f} MB) para {modelos.pasta()} ...",
                  flush=True)
            if not modelos.garantir():
                raise RuntimeError(f"não consegui baixar os modelos: {modelos.estado['erro']}")
        cfg = config.carregar(a.config)
        if a.cmd == "comparar":
            saida = a.saida or str(Path("relatorios") / Path(a.app).stem)
            res, telas = comparar_telas(a.figma, a.app, cfg)
            pagina = salvar(res, telas, saida, Path(a.figma).name, Path(a.app).name)
            _imprimir(res, pagina)
            if a.abrir:
                webbrowser.open(Path(pagina).resolve().as_uri())
            return 0 if res.aprovado else 1
        reprovados, itens, sem_par = 0, [], []
        figs = sorted(p for p in Path(a.pasta).iterdir() if p.stem.endswith("_figma"))
        for f in figs:
            base = f.stem[: -len("_figma")]
            apps = [p for p in Path(a.pasta).glob(base + "_app.*")]
            if not apps:
                print(f"(sem app para {f.name})"); sem_par.append(base); continue
            res, telas = comparar_telas(f, apps[0], cfg)
            salvar(res, telas, Path(a.saida) / base, f.name, apps[0].name)
            itens.append(item_geral(res, telas, f.name, apps[0].name, f"tela-{len(itens) + 1}"))
            reprovados += not res.aprovado
            print(f"{base:30s} {'APROVADO ' if res.aprovado else 'REPROVADO'}  {len(res.divergencias)} divergência(s)")
        if itens:
            Path(a.saida).mkdir(parents=True, exist_ok=True)
            (Path(a.saida) / "relatorio_geral.html").write_text(pagina_geral(itens, sem_par), encoding="utf-8")
        print(f"\n{len(itens) - reprovados} aprovado(s), {reprovados} reprovado(s). "
              f"Relatórios em {a.saida} (resumo: relatorio_geral.html)")
        return 0 if reprovados == 0 else 1
    except Exception as e:                       # erro de uso/arquivo: código 2
        print(f"Erro: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
