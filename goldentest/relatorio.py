"""Etapa 9: relatório HTML (telas lado a lado com as divergências marcadas) e JSON.

salvar()        relatório de uma tela: relatorio.html, resultado.json e as duas telas marcadas em PNG
secao()         o bloco HTML de uma tela (usado no relatório da tela e no geral)
pagina_geral()  relatório de várias telas: resumo no topo e um bloco por tela
detalhar()      quebra a descrição em título + linhas (a interface usa a mesma regra)
"""
import base64, html, json, re
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
import cv2

# Uma paleta só para os tipos (a interface usa os mesmos tons, em web/app.js)
CORES_HEX = {   # tom 600 das cores complementares do TrustDS (o mesmo de web/app.js)
    "removido": "#DC2626", "novo": "#7C3AED", "deslocado": "#EA580C", "secao_deslocada": "#CA8A04",
    "tamanho": "#2563EB", "cor": "#DB2777", "conteudo": "#63991D", "texto": "#45556C",
    "estilo": "#0D9488", "estrutura": "#9D174D", "dado": "#8394AC",
}
CORES = {t: ((int(h[5:7], 16), int(h[3:5], 16), int(h[1:3], 16)), h) for t, h in CORES_HEX.items()}  # (BGR, hex)
ROTULOS = {"removido": "Removido", "novo": "Novo", "deslocado": "Deslocado", "secao_deslocada": "Seção deslocada",
           "tamanho": "Tamanho", "cor": "Cor", "conteudo": "Conteúdo", "texto": "Texto",
           "estilo": "Estilo do dado", "estrutura": "Estrutura da lista", "dado": "Dado do cenário"}
EFEITO = {"erro": "reprova", "aviso": "aviso", "info": "dado"}
NOMES_MEDIDAS = {"dx": "Δx (px)", "dy": "Δy (px)", "distancia_px": "Distância (px)", "escala": "Escala", "deltaE": "ΔE (cor)",
                 "semelhanca": "Semelhança", "confianca": "Confiança do OCR", "texto_figma": "Texto no Figma",
                 "texto_app": "Texto no app", "motivo": "Tipo de dado", "problemas": "Problemas"}

# Ícones Material (Google, Apache 2.0), 24×24
ICONES = {
    "aprovado": "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z",
    "reprovado": "M12 2C6.47 2 2 6.47 2 12s4.47 10 10 10 10-4.47 10-10S17.53 2 12 2zm5 13.59L15.59 17 12 13.41 8.41 17 7 15.59 "
                 "10.59 12 7 8.41 8.41 7 12 10.59 15.59 7 17 8.41 13.41 12 17 15.59z",
    "check": "M9 16.17 4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z",
}


def _icone(nome, tam=20):
    return (f'<svg class="ic" viewBox="0 0 24 24" width="{tam}" height="{tam}" aria-hidden="true">'
            f'<path d="{ICONES[nome]}"/></svg>')


# ---------------- descrição → título + linhas ----------------
def _dividir(s, sep):
    """Divide nos separadores que estão fora das aspas “ ” (o texto lido pode ter ';' ou ':')."""
    partes, prof, ini, i = [], 0, 0, 0
    while i < len(s):
        if s[i] == "“":
            prof += 1
        elif s[i] == "”":
            prof = max(0, prof - 1)
        elif not prof and s.startswith(sep, i):
            partes.append(s[ini:i]); ini = i + len(sep); i += len(sep); continue
        i += 1
    partes.append(s[ini:])
    return [p.strip() for p in partes if p.strip()]


def _maiuscula(t):
    return t[:1].upper() + t[1:]


def detalhar(desc):
    """'Data (…) com estilo diferente do Figma: linha de base 823 px acima; cor (ΔE 46) — Figma “…”, app “…”'
    → ('Data (…) com estilo diferente do Figma', [{'v': 'Linha de base…'}, …, {'k': 'Figma', 'v': '“…”'}, {'k': 'App', …}])"""
    s = str(desc or "")
    p1, p2 = _dividir(s, ": "), _dividir(s, " — ")
    if not p1:
        return s, []
    corte = p1 if len(p1[0]) <= len(p2[0]) else p2            # o primeiro separador que aparece
    if len(corte) < 2:
        return s, []
    titulo = corte[0]
    resto = s[s.index(corte[1], len(titulo)):]
    linhas = []
    for parte in (x for p in _dividir(resto, " — ") for x in _dividir(p, "; ")):
        par = re.match(r"^(?:([^“]+?):\s)?Figma (“[^”]*”|\S.*?), app (.+)$", parte)
        chave = re.match(r"^(Figma|app):\s(.+)$", parte, re.I)
        if par:
            if par[1]:
                linhas.append({"v": _maiuscula(par[1])})
            linhas += [{"k": "Figma", "v": par[2]}, {"k": "App", "v": par[3]}]
        elif chave:
            linhas.append({"k": _maiuscula(chave[1]), "v": chave[2]})
        else:
            linhas.append({"v": _maiuscula(parte)})
    return titulo, linhas


# ---------------- imagens marcadas ----------------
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


# ---------------- HTML ----------------
CSS = """
:root{--fundo:#F1F5F9;--cartao:#fff;--borda:#E2E8F0;--texto:#0F172B;--fraco:#62748E;--topo:#003330;--logo:#FACC15;
 --sutil:#F8FAFC;--linha:#F1F5F9;--acento:#007535;
 --ok:#007535;--ok-claro:#E6F1EB;--erro:#DC2626;--erro-claro:#FEF2F2;--aviso:#A16207;--aviso-claro:#FEFCE8;--raio:10px;
 --sombra:0 1px 2px #0f172b0f,0 2px 8px #0f172b0a}
*{box-sizing:border-box}
body{margin:0;font:14px/1.5 "Segoe UI",system-ui,-apple-system,Roboto,sans-serif;color:var(--texto);background:var(--fundo)}
.ic{fill:currentColor;flex:none;vertical-align:middle}
.topo{background:var(--topo);color:#fff;padding:0 32px;height:54px;display:flex;align-items:center;gap:10px}
.logo{display:inline-grid;place-items:center;width:28px;height:28px;border-radius:7px;background:var(--logo);color:var(--topo)}
.topo b{font-size:16px} .topo span{color:#C8E3D4;font-size:13px} .topo .data{margin-left:auto}
main{max-width:1240px;margin:0 auto;padding:28px 32px 48px}
.cab{display:flex;align-items:flex-start;justify-content:space-between;gap:20px;flex-wrap:wrap}
h1{font-size:24px;margin:0 0 2px} h2{font-size:15px;margin:0}
.arquivos{color:var(--fraco);font-size:13px}
.veredito{display:inline-flex;align-items:center;gap:8px;padding:8px 16px 8px 12px;border-radius:999px;font-weight:700;font-size:15px;
 letter-spacing:.3px}
.veredito.ok{background:var(--ok-claro);color:var(--ok)} .veredito.nok{background:var(--erro-claro);color:var(--erro)}
.numeros{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:20px 0 24px}
.numero{background:var(--cartao);border:1px solid var(--borda);border-radius:var(--raio);padding:12px 16px;box-shadow:var(--sombra)}
.numero b{display:block;font-size:24px;line-height:1.15} .numero span{color:var(--fraco);font-size:12.5px}
.numero.erro b{color:var(--erro)} .numero.aviso b{color:var(--aviso)} .numero.ok b{color:var(--ok)}
.corpo{display:grid;grid-template-columns:auto minmax(0,1fr);gap:24px;align-items:start}
.telas{display:flex;gap:14px}
.tela{margin:0;background:var(--cartao);border:1px solid var(--borda);border-radius:var(--raio);padding:10px;box-shadow:var(--sombra)}
.tela figcaption{font-weight:600;font-size:12.5px;margin:0 2px 8px;display:flex;gap:6px;align-items:baseline}
.tela figcaption small{color:var(--fraco);font-weight:400}
.tela img{width:290px;display:block;border-radius:6px}
.lista{display:flex;flex-direction:column;gap:10px}
.lista-titulo{font-weight:700;font-size:12px;text-transform:uppercase;letter-spacing:.5px;color:var(--fraco);margin:6px 2px 0}
.lista-titulo small{text-transform:none;letter-spacing:0;font-weight:500}
.div{background:var(--cartao);border:1px solid var(--borda);border-radius:var(--raio);padding:12px 14px;box-shadow:var(--sombra)}
.div header{display:flex;align-items:center;gap:8px}
.n{min-width:22px;height:22px;border-radius:6px;color:#fff;font-weight:700;font-size:12px;display:grid;place-items:center}
.tipo{font-size:11.5px;font-weight:700;text-transform:uppercase;letter-spacing:.4px}
.chip{font-size:11px;font-weight:600;padding:1px 8px;border-radius:10px}
.chip.erro{background:var(--erro-claro);color:var(--erro)} .chip.aviso{background:var(--aviso-claro);color:var(--aviso)}
.chip.info{background:var(--linha);color:var(--fraco)}
.div .titulo{font-weight:600;margin:6px 0 0 30px}
.det{display:grid;grid-template-columns:auto 1fr;margin:8px 0 0 30px;font-size:13px;border:1px solid var(--borda);border-radius:8px;overflow:hidden}
.det>div{padding:5px 10px;border-bottom:1px solid var(--linha);margin-bottom:-1px;overflow-wrap:anywhere}
.det .k{font-weight:600;color:var(--fraco);background:var(--sutil)} .det .inteira{grid-column:1/-1}
details.med{margin:8px 0 0 30px;font-size:12.5px}
details.med summary{cursor:pointer;color:var(--fraco)}
details.med table{border-collapse:collapse;margin-top:6px;width:100%}
details.med td{padding:3px 8px;border-bottom:1px solid var(--linha);vertical-align:top;overflow-wrap:anywhere}
details.med td:first-child{color:var(--fraco);white-space:nowrap;width:1%}
.vazia{background:var(--cartao);border:1px solid var(--borda);border-radius:var(--raio);padding:16px;color:var(--fraco);
 display:flex;gap:8px;align-items:center}
.vazia .ic{color:var(--ok)}
.resumo{width:100%;border-collapse:collapse;background:var(--cartao);border:1px solid var(--borda);border-radius:var(--raio);
 overflow:hidden;box-shadow:var(--sombra);margin-bottom:36px}
.resumo th,.resumo td{text-align:left;padding:10px 14px;border-bottom:1px solid var(--borda)}
.resumo th{font-size:12px;text-transform:uppercase;letter-spacing:.4px;color:var(--fraco);background:var(--sutil)}
.resumo a{color:var(--texto);font-weight:600;text-decoration:none} .resumo a:hover{color:var(--acento)}
.selo{display:inline-flex;align-items:center;gap:4px;font-weight:700;font-size:12px;padding:2px 10px 2px 6px;border-radius:10px}
.selo.ok{background:var(--ok-claro);color:var(--ok)} .selo.nok{background:var(--erro-claro);color:var(--erro)}
.secao-tela{padding-top:28px;border-top:1px solid var(--borda);margin-top:12px}
main>.secao-tela:first-child{border-top:0;padding-top:0;margin-top:0}
.voltar{font-size:12.5px;color:var(--fraco);text-decoration:none} .voltar:hover{color:var(--acento)}
@media (max-width:1000px){.corpo{grid-template-columns:1fr}.tela img{width:100%}.telas>*{flex:1}}
@media print{body{background:#fff}.topo{-webkit-print-color-adjust:exact;print-color-adjust:exact}.secao-tela{break-before:page}}
"""


def _esc(t):
    return html.escape(str(t))


def _contagens(divs):
    return (sum(d.severidade == "erro" for d in divs), sum(d.severidade == "aviso" for d in divs),
            sum(d.severidade == "info" for d in divs))


def _vazio(v):
    return v is None or (isinstance(v, (str, list, tuple, dict)) and len(v) == 0) or (hasattr(v, "size") and v.size == 0)


def _valor(v):
    if hasattr(v, "tolist"):                       # numpy (escalar ou array)
        v = v.tolist()
    if isinstance(v, float):
        return f"{v:.2f}".rstrip("0").rstrip(".")
    if isinstance(v, (list, tuple)):
        return "; ".join(_valor(x) for x in v)
    return str(v)


def _cartao_div(d):
    cor = CORES_HEX.get(d.tipo, "#667085")
    titulo, linhas = detalhar(d.descricao)
    det = "".join(f'<div class="k">{_esc(l["k"])}</div><div>{_esc(l["v"])}</div>' if l.get("k")
                  else f'<div class="inteira">{_esc(l["v"])}</div>' for l in linhas)
    med = "".join(f"<tr><td>{_esc(NOMES_MEDIDAS.get(k, k))}</td><td>{_esc(_valor(v))}</td></tr>"
                  for k, v in d.medidas.items() if not _vazio(v))
    return (f'<article class="div"><header><span class="n" style="background:{cor}">{d.numero}</span>'
            f'<span class="tipo" style="color:{cor}">{_esc(ROTULOS.get(d.tipo, d.tipo))}</span>'
            f'<span class="chip {d.severidade}">{EFEITO[d.severidade]}</span></header>'
            f'<div class="titulo">{_esc(titulo)}</div>'
            + (f'<div class="det">{det}</div>' if det else "")
            + (f'<details class="med"><summary>Medidas técnicas</summary><table>{med}</table></details>' if med else "")
            + "</article>")


def _veredito(ok):
    return (f'<span class="veredito {"ok" if ok else "nok"}">{_icone("aprovado" if ok else "reprovado")}'
            f'{"APROVADO" if ok else "REPROVADO"}</span>')


def _nome_tela(nome_figma):
    return re.sub(r"_figma$", "", Path(str(nome_figma)).stem, flags=re.I) or str(nome_figma)


def secao(resultado, telas, nome_figma="figma", nome_app="app", ancora=None, voltar=False):
    """Bloco HTML de uma tela: cabeçalho, números, telas marcadas e as divergências, uma por cartão."""
    divs = resultado.divergencias
    erros, avisos, dados = _contagens(divs)
    i = resultado.info
    fig = desenhar(telas.figma_original, divs, "figma")
    app = desenhar(telas.app_original, divs, "app")
    problemas = [d for d in divs if d.severidade != "info"]
    cenario = [d for d in divs if d.severidade == "info"]
    lista = (f'<div class="lista-titulo">Erros e avisos</div>' + ("".join(_cartao_div(d) for d in problemas) or
             f'<div class="vazia">{_icone("check")}Nenhum erro: a tela do app segue o Figma.</div>'))
    if cenario:
        lista += ('<div class="lista-titulo">Dados do cenário <small>— não reprovam</small></div>'
                  + "".join(_cartao_div(d) for d in cenario))
    return f"""<section class="secao-tela"{f' id="{ancora}"' if ancora else ''}>
<div class="cab"><div><h1>{_esc(_nome_tela(nome_figma))}</h1>
<div class="arquivos">{_esc(nome_figma)} × {_esc(nome_app)}</div>
{'<a class="voltar" href="#topo">↑ voltar ao resumo</a>' if voltar else ''}</div>{_veredito(resultado.aprovado)}</div>
<div class="numeros">
<div class="numero erro"><b>{erros}</b><span>erro(s): reprovam</span></div>
<div class="numero aviso"><b>{avisos}</b><span>aviso(s)</span></div>
<div class="numero"><b>{dados}</b><span>dado(s) do cenário</span></div>
<div class="numero"><b>{i.get('componentes_figma', '–')} / {i.get('componentes_app', '–')}</b><span>componentes Figma / app</span></div>
<div class="numero"><b>{i.get('tempo_s', '–')} s</b><span>tempo de análise</span></div>
</div>
<div class="corpo">
<div class="telas">
<figure class="tela"><figcaption>Figma <small>referência</small></figcaption><img src="data:image/jpeg;base64,{_b64(fig)}" alt="Tela do Figma"></figure>
<figure class="tela"><figcaption>App <small>print</small></figcaption><img src="data:image/jpeg;base64,{_b64(app)}" alt="Print do app"></figure>
</div>
<div class="lista">{lista}</div>
</div></section>"""


def _pagina(titulo, corpo, data):
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{_esc(titulo)}</title><style>{CSS}</style></head>
<body><header class="topo" id="topo"><span class="logo">{_icone("check", 18)}</span><b>GoldenTest</b>
<span>Relatório de comparação visual</span><span class="data">{_esc(data)}</span></header>
<main>{corpo}</main></body></html>"""


def _data():
    return datetime.now().strftime("%d/%m/%Y %H:%M")


def salvar(resultado, telas, pasta, nome_figma="figma", nome_app="app"):
    pasta = Path(pasta); pasta.mkdir(parents=True, exist_ok=True)
    divs = resultado.divergencias
    cv2.imencode(".png", desenhar(telas.figma_original, divs, "figma"))[1].tofile(str(pasta / "figma_marcado.png"))
    cv2.imencode(".png", desenhar(telas.app_original, divs, "app"))[1].tofile(str(pasta / "app_marcado.png"))
    erros, avisos, dados_ = _contagens(divs)
    dados = {"veredito": "APROVADO" if resultado.aprovado else "REPROVADO",
             "figma": nome_figma, "app": nome_app, "data": datetime.now().isoformat(timespec="seconds"),
             "erros": erros, "avisos": avisos, "dados": dados_,
             "info": {k: (list(v) if isinstance(v, tuple) else v) for k, v in resultado.info.items()},
             "divergencias": [asdict(d) for d in divs]}
    (pasta / "resultado.json").write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding="utf-8")
    titulo = f"GoldenTest · {_nome_tela(nome_figma)}: {dados['veredito']}"
    (pasta / "relatorio.html").write_text(_pagina(titulo, secao(resultado, telas, nome_figma, nome_app), _data()),
                                          encoding="utf-8")
    return pasta / "relatorio.html"


def item_geral(resultado, telas, nome_figma, nome_app, ancora):
    """O que pagina_geral precisa de uma tela (o bloco HTML já pronto, para não guardar as imagens)."""
    erros, avisos, dados = _contagens(resultado.divergencias)
    return {"nome": _nome_tela(nome_figma), "aprovado": resultado.aprovado, "erros": erros, "avisos": avisos,
            "dados": dados, "ancora": ancora, "html": secao(resultado, telas, nome_figma, nome_app, ancora, voltar=True)}


def pagina_geral(itens, incompletos=()):
    """itens: lista de item_geral(); incompletos: nomes de telas sem par. Devolve o HTML."""
    aprov = sum(i["aprovado"] for i in itens)
    linhas = "".join(
        f'<tr><td><a href="#{i["ancora"]}">{_esc(i["nome"])}</a></td>'
        f'<td><span class="selo {"ok" if i["aprovado"] else "nok"}">{_icone("aprovado" if i["aprovado"] else "reprovado", 15)}'
        f'{"APROVADO" if i["aprovado"] else "REPROVADO"}</span></td>'
        f'<td>{i["erros"]}</td><td>{i["avisos"]}</td><td>{i["dados"]}</td></tr>' for i in itens)
    linhas += "".join(f'<tr><td>{_esc(n)}</td><td colspan="4" class="arquivos">sem par: não foi comparada</td></tr>'
                      for n in incompletos)
    corpo = f"""<div class="cab"><div><h1>Relatório geral</h1><div class="arquivos">{len(itens)} tela(s) comparada(s)</div></div>
{_veredito(aprov == len(itens) and not incompletos)}</div>
<div class="numeros">
<div class="numero"><b>{len(itens)}</b><span>tela(s)</span></div>
<div class="numero ok"><b>{aprov}</b><span>aprovada(s)</span></div>
<div class="numero erro"><b>{len(itens) - aprov}</b><span>reprovada(s)</span></div>
<div class="numero erro"><b>{sum(i['erros'] for i in itens)}</b><span>erro(s) no total</span></div>
<div class="numero aviso"><b>{sum(i['avisos'] for i in itens)}</b><span>aviso(s) no total</span></div>
</div>
<table class="resumo"><thead><tr><th>Tela</th><th>Veredito</th><th>Erros</th><th>Avisos</th><th>Dados</th></tr></thead>
<tbody>{linhas}</tbody></table>
{''.join(i['html'] for i in itens)}"""
    return _pagina("GoldenTest · Relatório geral", corpo, _data())
