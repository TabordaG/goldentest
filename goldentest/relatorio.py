"""Etapa 9: relatório HTML (telas lado a lado com as divergências marcadas) e JSON."""
import base64, html, json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
import cv2
import numpy as np

CORES = {  # BGR para desenhar, e o mesmo em hexadecimal para a tabela
    "removido": ((40, 40, 220), "#dc2828"),
    "novo": ((200, 60, 160), "#a03cc8"),
    "deslocado": ((0, 140, 255), "#ff8c00"),
    "secao_deslocada": ((0, 190, 255), "#ffbe00"),
    "tamanho": ((220, 120, 0), "#0078dc"),
    "cor": ((160, 0, 220), "#dc00a0"),
    "conteudo": ((0, 150, 110), "#6e9600"),
    "texto": ((90, 90, 90), "#5a5a5a"),
    "estilo": ((30, 105, 210), "#d2691e"),
    "estrutura": ((60, 20, 160), "#a0143c"),
    "dado": ((170, 160, 150), "#96a0aa"),
}
ROTULOS = {"removido": "Removido", "novo": "Novo", "deslocado": "Deslocado", "secao_deslocada": "Seção deslocada",
           "tamanho": "Tamanho", "cor": "Cor", "conteudo": "Conteúdo", "texto": "Texto",
           "estilo": "Estilo do dado", "estrutura": "Estrutura da lista", "dado": "Dado do cenário"}


EFEITO = {"erro": "reprova", "aviso": "aviso", "info": "ok (dado)"}


def desenhar(img, divs, lado):
    out = img.copy()
    esp = max(2, img.shape[1] // 300)
    for d in divs:
        c = d.caixa_figma if lado == "figma" else d.caixa_app
        if c is None or (lado == "app" and d.tipo == "removido") or (lado == "figma" and d.tipo == "novo"):
            continue
        bgr = CORES[d.tipo][0]
        x, y, w, h = c
        if d.severidade == "info":                       # dado do cenário: tracejado fino
            for i in range(x, x + w, 14):
                cv2.line(out, (i, y), (min(i + 7, x + w), y), bgr, max(1, esp // 2))
                cv2.line(out, (i, y + h), (min(i + 7, x + w), y + h), bgr, max(1, esp // 2))
            for j in range(y, y + h, 14):
                cv2.line(out, (x, j), (x, min(j + 7, y + h)), bgr, max(1, esp // 2))
                cv2.line(out, (x + w, j), (x + w, min(j + 7, y + h)), bgr, max(1, esp // 2))
        else:
            cv2.rectangle(out, (x, y), (x + w, y + h), bgr, esp if d.severidade == "erro" else max(1, esp // 2))
        rot = str(d.numero)
        esc = max(0.5, img.shape[1] / 900)
        (tw, th), _ = cv2.getTextSize(rot, cv2.FONT_HERSHEY_SIMPLEX, esc, 2)
        ty = y - 4 if y - th - 8 > 0 else y + h + th + 4
        cv2.rectangle(out, (x, ty - th - 4), (x + tw + 6, ty + 4), bgr, -1)
        cv2.putText(out, rot, (x + 3, ty), cv2.FONT_HERSHEY_SIMPLEX, esc, (255, 255, 255), 2, cv2.LINE_AA)
    return out


def _b64(img):
    ok, enc = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 88])
    return base64.b64encode(enc.tobytes()).decode()


def salvar(resultado, telas, pasta, nome_figma="figma", nome_app="app"):
    pasta = Path(pasta); pasta.mkdir(parents=True, exist_ok=True)
    divs = resultado.divergencias
    fig = desenhar(telas.figma_original, divs, "figma")
    app = desenhar(telas.app_original, divs, "app")
    cv2.imencode(".png", fig)[1].tofile(str(pasta / "figma_marcado.png"))
    cv2.imencode(".png", app)[1].tofile(str(pasta / "app_marcado.png"))

    dados = {"veredito": "APROVADO" if resultado.aprovado else "REPROVADO",
             "figma": nome_figma, "app": nome_app, "data": datetime.now().isoformat(timespec="seconds"),
             "erros": sum(d.severidade == "erro" for d in divs),
             "avisos": sum(d.severidade == "aviso" for d in divs),
             "dados": sum(d.severidade == "info" for d in divs),
             "info": {k: (list(v) if isinstance(v, tuple) else v) for k, v in resultado.info.items()},
             "divergencias": [asdict(d) for d in divs]}
    (pasta / "resultado.json").write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding="utf-8")

    linhas = "".join(
        f"<tr><td><span class='n' style='background:{CORES[d.tipo][1]}'>{d.numero}</span></td>"
        f"<td>{ROTULOS[d.tipo]}</td><td>{html.escape(d.descricao)}</td>"
        f"<td class='{d.severidade}'>{EFEITO[d.severidade]}</td>"
        f"<td class='m'>{html.escape(', '.join(f'{k}={v}' for k, v in d.medidas.items()))}</td></tr>"
        for d in divs) or "<tr><td colspan=5>Nenhuma divergência encontrada.</td></tr>"
    ok = resultado.aprovado
    i = resultado.info
    pagina = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>GoldenTest: {'APROVADO' if ok else 'REPROVADO'}</title>
<style>
body{{font-family:system-ui,Segoe UI,sans-serif;margin:24px;color:#1d2330;background:#f6f7f9}}
.v{{display:inline-block;padding:10px 22px;border-radius:8px;font-size:26px;font-weight:700;color:#fff;
   background:{'#1f9d55' if ok else '#d93025'}}}
.sub{{color:#5b6270;margin:8px 0 20px}}
.telas{{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}}
.telas figure{{margin:0;background:#fff;padding:10px;border-radius:8px;box-shadow:0 1px 3px #0002}}
.telas img{{width:360px;display:block}} figcaption{{font-weight:600;margin-bottom:6px}}
table{{border-collapse:collapse;margin-top:24px;background:#fff;width:100%;max-width:1100px}}
td,th{{border-bottom:1px solid #e3e6ea;padding:8px 10px;text-align:left;vertical-align:top}}
th{{background:#eef0f3}} .n{{display:inline-block;min-width:22px;text-align:center;color:#fff;border-radius:4px;font-weight:700}}
.erro{{color:#d93025;font-weight:600}} .aviso{{color:#b8860b}} .info{{color:#6b7480}} .m{{font-family:Consolas,monospace;font-size:12px;color:#5b6270}}
</style></head><body>
<div class="v">{'✔ APROVADO' if ok else '✘ REPROVADO'}</div>
<div class="sub">{dados['erros']} erro(s), {dados['avisos']} aviso(s), {dados['dados']} dado(s) do cenário · {html.escape(nome_figma)} × {html.escape(nome_app)} ·
{i['componentes_figma']} componentes no Figma, {i['componentes_app']} no app · {i['tempo_s']} s · {dados['data']}</div>
<div class="telas">
<figure><figcaption>Figma (referência)</figcaption><img src="data:image/jpeg;base64,{_b64(fig)}"></figure>
<figure><figcaption>App</figcaption><img src="data:image/jpeg;base64,{_b64(app)}"></figure>
</div>
<table><tr><th>#</th><th>Tipo</th><th>O que mudou</th><th>Efeito</th><th>Medidas</th></tr>{linhas}</table>
</body></html>"""
    (pasta / "relatorio.html").write_text(pagina, encoding="utf-8")
    return pasta / "relatorio.html"
