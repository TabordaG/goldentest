"""Abre o GoldenTest: sobe a API local, garante os modelos e mostra a interface numa janela.

  python -m goldentest                 (ou o executável GoldenTest)
  python -m goldentest interface --navegador     abre no navegador padrão em vez da janela própria
  python -m goldentest interface --sem-janela    só o servidor (mostra o endereço)
"""
import argparse, socket, sys, threading, time, webbrowser


def _porta_livre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="goldentest interface")
    ap.add_argument("--navegador", action="store_true", help="abre no navegador padrão")
    ap.add_argument("--sem-janela", action="store_true", help="só sobe o servidor")
    ap.add_argument("--porta", type=int, default=0)
    a = ap.parse_args(argv)

    import uvicorn
    from . import modelos
    from .api import app, TOKEN

    modelos.iniciar_download()                     # primeira vez: baixa os modelos do GitHub
    modelos.aquecer()                              # carrega os modelos enquanto a janela abre
    porta = a.porta or _porta_livre()
    servidor = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=porta, log_level="warning"))
    threading.Thread(target=servidor.run, daemon=True).start()
    while not servidor.started:
        time.sleep(0.05)
    endereco = f"http://127.0.0.1:{porta}/?t={TOKEN}"

    janela = not (a.navegador or a.sem_janela)
    if janela:
        try:
            import webview
            webview.settings["ALLOW_DOWNLOADS"] = True
            webview.create_window("GoldenTest", endereco, width=1440, height=920, min_size=(1000, 640))
            webview.start()                        # bloqueia até a janela fechar
            servidor.should_exit = True
            return 0
        except Exception as e:                     # sem motor de janela no sistema: usa o navegador
            print(f"(janela própria indisponível: {e}; abrindo no navegador)")
    print(f"GoldenTest rodando em {endereco}\nFeche com Ctrl+C.", flush=True)
    if not a.sem_janela:
        webbrowser.open(endereco)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        servidor.should_exit = True
    return 0


if __name__ == "__main__":
    sys.exit(main())
