"""API local do GoldenTest (FastAPI). Só atende o próprio computador (127.0.0.1) e exige o token da sessão.

  GET  /api/status                      versão, modelos (download), se está pronto
  GET  /api/config | PUT | DELETE       configuração (ajustes do usuário por cima do padrão)
  POST /api/comparar                    multipart: figma, app, [ignorar | dinamicas = JSON [[x,y,w,h], ...]]
  GET  /api/resultados                  comparações guardadas (as mais novas primeiro), para escolher qual ver
  POST /api/comparar/{id}/refazer       JSON {"ignorar": [...], "dinamicas": [...]}: recompara com novas regiões
  GET  /api/exemplo                     compara o par de exemplo (para mostrar o software funcionando)
  GET  /api/imagem/{id}/{figma|app}     imagem original ([?altura=N]: miniatura)
  GET  /api/relatorio/{id}.html|.json|.zip   relatório de uma tela para baixar
  GET  /api/relatorio/geral.html|.zip   relatório de todas as telas guardadas (resumo + uma seção por tela)
  POST /api/lote                        multipart: arquivos NOME_figma.* + NOME_app.* → id da tarefa
  GET  /api/lote/{id}                   progresso e resultado do lote
"""
import io, json, secrets, tempfile, threading, uuid, zipfile
from collections import OrderedDict
from dataclasses import asdict
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import __version__, config, modelos
from .nucleo import comparar_telas
from .preparar import decodificar, ler_imagem
from .relatorio import detalhar, item_geral, pagina_geral, salvar

WEB = modelos.RAIZ / "goldentest" / "web"
TOKEN = secrets.token_urlsafe(24)
_trava_modelo = threading.Lock()          # YOLO e OCR não são seguros para rodar em paralelo
_resultados = OrderedDict()               # id → dados da comparação (guarda as 30 últimas)
_lotes = {}
MAX_RESULTADOS = 30

app = FastAPI(title="GoldenTest", version=__version__, docs_url=None, redoc_url=None)


# ---------------- segurança: só localhost e só com o token desta sessão ----------------
@app.middleware("http")
async def _seguranca(request: Request, call_next):
    host = (request.headers.get("host") or "").split(":")[0]
    if host not in ("127.0.0.1", "localhost"):
        return JSONResponse({"erro": "acesso só pelo próprio computador"}, status_code=403)
    if request.url.path.startswith("/api/"):
        dado = request.headers.get("x-token") or request.query_params.get("t")
        if not dado or not secrets.compare_digest(dado, TOKEN):
            return JSONResponse({"erro": "token inválido"}, status_code=401)
    return await call_next(request)


def _json(obj):
    """Converte tipos do NumPy para JSON."""
    if isinstance(obj, dict):
        return {k: _json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json(v) for v in obj]
    if isinstance(obj, np.generic):
        return obj.item()
    return obj


def _exigir_modelos():
    if not modelos.prontos():
        raise HTTPException(503, "Os modelos ainda estão sendo baixados. Aguarde a barra de progresso terminar.")


def _rodar(fig, app_img, nome_f, nome_a, ignorar=None, id_=None, dinamicas=None):
    cfg = config.carregar()
    if ignorar is not None:
        cfg["ignorar_regioes"] = [list(map(int, r)) for r in ignorar]
    if dinamicas is not None:
        cfg["regioes_dinamicas"] = [list(map(int, r)) for r in dinamicas]
    with _trava_modelo:
        res, telas = comparar_telas(fig, app_img, cfg)
    id_ = id_ or uuid.uuid4().hex[:12]
    _resultados[id_] = {"res": res, "telas": telas, "figma": fig, "app": app_img,
                        "nome_figma": nome_f, "nome_app": nome_a, "ignorar": cfg["ignorar_regioes"],
                        "dinamicas": cfg.get("regioes_dinamicas") or []}
    _resultados.move_to_end(id_)
    while len(_resultados) > MAX_RESULTADOS:
        _resultados.popitem(last=False)
    return id_, _resumo(id_)


def _resumo(id_):
    r = _resultados[id_]
    res = r["res"]
    return _json({
        "id": id_, "aprovado": res.aprovado,
        "erros": sum(d.severidade == "erro" for d in res.divergencias),
        "avisos": sum(d.severidade == "aviso" for d in res.divergencias),
        "dados": sum(d.severidade == "info" for d in res.divergencias),
        "figma": {"nome": r["nome_figma"], "largura": r["figma"].shape[1], "altura": r["figma"].shape[0]},
        "app": {"nome": r["nome_app"], "largura": r["app"].shape[1], "altura": r["app"].shape[0]},
        "ignorar": r["ignorar"], "dinamicas": r["dinamicas"],
        "divergencias": [{**asdict(d), **dict(zip(("titulo", "linhas"), detalhar(d.descricao)))} for d in res.divergencias],
        "info": {k: v for k, v in res.info.items() if not isinstance(v, (list, dict)) or k == "desloc"},
    })


def _pegar(id_):
    if id_ not in _resultados:
        raise HTTPException(404, "Comparação não encontrada (o programa guarda só as 30 últimas).")
    return _resultados[id_]


async def _ler_upload(arq: UploadFile):
    try:
        return decodificar(await arq.read(), arq.filename)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ---------------- rotas ----------------
@app.get("/api/status")
def status():
    return {"versao": __version__, "modelos": modelos.estado, "prontos": modelos.prontos(),
            "pasta_modelos": str(modelos.pasta()), "versao_modelos": modelos.MANIFESTO["versao"]}


@app.post("/api/modelos/baixar")
def baixar_modelos():
    modelos.iniciar_download()
    return modelos.estado


EDITAVEIS = ("tolerancias", "texto", "dinamico", "secao", "barra_status", "ignorar_regioes", "regioes_dinamicas",
             "conf_minima")


@app.get("/api/config")
def ler_config():
    atual, padrao = config.carregar(), config.padrao()
    return {"atual": {k: atual.get(k) for k in EDITAVEIS}, "padrao": {k: padrao.get(k) for k in EDITAVEIS}}


@app.put("/api/config")
async def gravar_config(request: Request):
    novo = await request.json()
    config.salvar_usuario({k: v for k, v in novo.items() if k in EDITAVEIS})
    return ler_config()


@app.delete("/api/config")
def restaurar_config():
    config.USUARIO().unlink(missing_ok=True)
    return ler_config()


@app.post("/api/comparar")
async def comparar(figma: UploadFile = File(...), app_: UploadFile = File(..., alias="app"),
                   ignorar: str = Form(None), dinamicas: str = Form(None)):
    _exigir_modelos()
    f, a = await _ler_upload(figma), await _ler_upload(app_)
    regs = json.loads(ignorar) if ignorar else None
    dins = json.loads(dinamicas) if dinamicas else None
    try:
        _, resumo = await _em_thread(_rodar, f, a, figma.filename, app_.filename, regs, None, dins)
    except Exception as e:
        raise HTTPException(500, f"Erro ao comparar: {e}")
    return resumo


@app.get("/api/resultados")
def resultados():
    saida = []
    for id_, r in reversed(list(_resultados.items())):     # cópia: o lote grava em paralelo
        res = r["res"]
        saida.append({"id": id_, "nome_figma": r["nome_figma"], "nome_app": r["nome_app"], "aprovado": res.aprovado,
                      "erros": sum(d.severidade == "erro" for d in res.divergencias),
                      "avisos": sum(d.severidade == "aviso" for d in res.divergencias)})
    return saida


@app.get("/api/comparar/{id_}")
def ver(id_: str):
    _pegar(id_)
    return _resumo(id_)


@app.post("/api/comparar/{id_}/refazer")
async def refazer(id_: str, request: Request):
    _exigir_modelos()
    r = _pegar(id_)
    corpo = await request.json()
    _, resumo = await _em_thread(_rodar, r["figma"], r["app"], r["nome_figma"], r["nome_app"],
                                 corpo.get("ignorar", []), id_, corpo.get("dinamicas", []))
    return resumo


@app.get("/api/exemplo")
async def exemplo():
    _exigir_modelos()
    ex = modelos.RAIZ / "exemplos"
    _, resumo = await _em_thread(_rodar, ler_imagem(ex / "home_real_figma.png"), ler_imagem(ex / "home_real_app.png"),
                                 "home_real_figma.png (exemplo)", "home_real_app.png (exemplo)")
    return resumo


@app.get("/api/imagem/{id_}/{lado}")
def imagem(id_: str, lado: str, altura: int = 0):
    """altura > 0: miniatura com essa altura em px (para a faixa de telas da interface)."""
    r = _pegar(id_)
    if lado not in ("figma", "app"):
        raise HTTPException(404)
    img = r[lado]
    if 0 < altura < img.shape[0]:
        img = cv2.resize(img, (max(1, round(img.shape[1] * altura / img.shape[0])), altura), interpolation=cv2.INTER_AREA)
    ok, png = cv2.imencode(".png", img)
    return Response(png.tobytes(), media_type="image/png", headers={"Cache-Control": "max-age=3600"})


@app.get("/api/relatorio/geral.{fmt}")          # antes da rota {id_}, senão "geral" vira um id
def relatorio_geral(fmt: str):
    if fmt not in ("html", "zip"):
        raise HTTPException(404)
    guardados = sorted(list(_resultados.items()), key=lambda kv: kv[1]["nome_figma"].lower())
    if not guardados:
        raise HTTPException(404, "Nenhuma tela analisada ainda.")
    itens = [item_geral(r["res"], r["telas"], r["nome_figma"], r["nome_app"], f"tela-{n + 1}")
             for n, (_, r) in enumerate(guardados)]
    pagina = pagina_geral(itens)
    if fmt == "html":
        return Response(pagina, media_type="text/html",
                        headers={"Content-Disposition": 'attachment; filename="relatorio_geral.html"'})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("relatorio_geral.html", pagina)
        for n, (_, r) in enumerate(guardados):
            pasta = Path(tempfile.mkdtemp(prefix="goldentest_"))
            salvar(r["res"], r["telas"], pasta, r["nome_figma"], r["nome_app"])
            sub = f"{n + 1:02d}_{Path(r['nome_figma']).stem.replace(' ', '_')}"
            for arq in pasta.iterdir():
                z.write(arq, f"{sub}/{arq.name}")
    return Response(buf.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": 'attachment; filename="relatorio_geral.zip"'})


@app.get("/api/relatorio/{id_}.{fmt}")
def relatorio(id_: str, fmt: str):
    r = _pegar(id_)
    if fmt not in ("html", "json", "zip"):
        raise HTTPException(404)
    pasta = Path(tempfile.mkdtemp(prefix="goldentest_"))
    pagina = salvar(r["res"], r["telas"], pasta, r["nome_figma"], r["nome_app"])
    nome = Path(r["nome_app"]).stem.replace(" ", "_")
    if fmt == "html":
        return FileResponse(pagina, media_type="text/html", filename=f"relatorio_{nome}.html")
    if fmt == "json":
        return FileResponse(pasta / "resultado.json", media_type="application/json", filename=f"resultado_{nome}.json")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for p in pasta.iterdir():
            z.write(p, p.name)
    return Response(buf.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="relatorio_{nome}.zip"'})


# ---------------- lote (roda em segundo plano, a interface acompanha o progresso) ----------------
def _parear(arquivos):
    """{'nome': {'figma': (arquivo, bytes), 'app': (...)}} a partir de NOME_figma.* e NOME_app.*"""
    pares = {}
    for nome, dados in arquivos:
        base = Path(nome).stem
        for lado in ("figma", "app"):
            if base.lower().endswith("_" + lado):
                pares.setdefault(base[: -len(lado) - 1], {})[lado] = (nome, dados)
    return dict(sorted(pares.items()))


def _rodar_lote(id_, pares):
    lote = _lotes[id_]
    for nome, p in pares.items():
        item = {"nome": nome, "estado": "rodando"}
        lote["itens"].append(item)
        if "figma" not in p or "app" not in p:
            item.update(estado="incompleto", erro="falta o " + ("app" if "figma" in p else "Figma"))
            continue
        try:
            f = decodificar(p["figma"][1], p["figma"][0]); a = decodificar(p["app"][1], p["app"][0])
            rid, resumo = _rodar(f, a, p["figma"][0], p["app"][0])
            item.update(estado="ok", id=rid, aprovado=resumo["aprovado"], erros=resumo["erros"], avisos=resumo["avisos"],
                        dados=resumo["dados"])
        except Exception as e:
            item.update(estado="erro", erro=str(e))
    lote["fim"] = True


@app.post("/api/lote")
async def lote(arquivos: list[UploadFile] = File(...)):
    _exigir_modelos()
    pares = _parear([(a.filename, await a.read()) for a in arquivos])
    if not pares:
        raise HTTPException(400, "Nenhum par encontrado. Use nomes como TELA_figma.png e TELA_app.png.")
    id_ = uuid.uuid4().hex[:12]
    _lotes[id_] = {"total": len(pares), "itens": [], "fim": False}
    threading.Thread(target=_rodar_lote, args=(id_, pares), daemon=True).start()
    return {"id": id_, "total": len(pares)}


@app.get("/api/lote/{id_}")
def progresso_lote(id_: str):
    if id_ not in _lotes:
        raise HTTPException(404)
    return _lotes[id_]


async def _em_thread(fn, *args):
    from starlette.concurrency import run_in_threadpool
    return await run_in_threadpool(fn, *args)


# a interface (arquivos estáticos) — por último, para não esconder as rotas da API
app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
