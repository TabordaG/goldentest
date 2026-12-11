# GoldenTest: a tela do app segue o Figma?

Recebe o **PNG da tela no Figma** e o **print do app rodando**, aponta o que está diferente e dá o veredito
**APROVADO / REPROVADO**, como um golden test. Versão 0.4: layout, cor e texto, com interface gráfica, e separa
**erro de verdade** de **dado do cenário** (outro nome, outro e-mail, outros itens numa lista).

## Erro × dado do cenário
O Figma mostra a estrutura da tela com dados de exemplo; o app roda com uma conta real. Um golden test pixel a pixel
reprova tudo o que muda. O GoldenTest separa três níveis:

| Nível | Reprova? | Exemplos |
|---|---|---|
| **erro** | sim | botão de outra cor, elemento que sumiu, ícone maior, rótulo fixo trocado (“Settings” → “Configurações”) |
| **aviso** | não | seção inteira deslocada poucos pixels |
| **dado do cenário** | não | nome, e-mail, valores, datas, número do cartão, uma lista com outros itens ou um item a mais |

Como decide:
- **Textos de dados:** quando o texto lido pelo OCR mudou, o tipo do conteúdo diz se é dado (e-mail, valor, data, hora,
  telefone, número ou nome próprio). Não é dado quando o texto do app é um rótulo que já existe na tela, quando é o texto do
  Figma cortado, ou quando é uma palavra comum. Mesmo sendo dado, **o estilo tem de conferir**: tamanho da letra,
  alinhamento, linha de base e cor. Um nome com a letra 40% maior reprova (`estilo`).
- **Listas:** uma coluna de ícones com o mesmo passo vira uma lista. Se as linhas trazem valores e o app mostra outros
  itens, a lista é de dados. Nesse caso o GoldenTest confere só a **estrutura de cada linha** contra o molde do Figma:
  altura, ícone, alinhamento, quantidade de linhas de texto e tamanho da letra (`estrutura`).
- **Marcar conteúdo dinâmico:** na interface, o botão ◆ desenha uma região onde o conteúdo pode mudar (foto, gráfico,
  anúncio). Ali, conteúdo diferente, elemento a mais ou a menos viram dado; cor e estilo continuam sendo conferidos.
  Diferente de **Ignorar região**, que não confere nada.

## Instalação
```powershell
git clone https://github.com/TabordaG/goldentest
cd goldentest
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
$env:GOLDENTEST_PYTHON = "$PWD\.venv\Scripts\python.exe"
```
Os modelos já vêm em `modelos/`, em **ONNX**: o YOLO (`v5_etapa2.onnx`) e o OCR (`ocr/latin_g2.onnx` + `latin_g2.json`).
Eles rodam com o `onnxruntime`, na CPU, **sem PyTorch**. A instalação fica leve: cerca de 270 MB em vez de vários GB.
Uma comparação leva de 1,5 a 2,5 s.

### Por que ONNX
ONNX é um formato aberto de rede neural. O treino foi feito em PyTorch (`v5_etapa2.pt`, EasyOCR `latin_g2.pth`), e
`ferramentas/exportar_onnx.py` converte os dois modelos. O pré e o pós-processamento foram reescritos em NumPy
(`goldentest/onnx_yolo.py`, `goldentest/onnx_ocr.py`) para dar **o mesmo resultado** do original. Em 47 telas, as caixas
do YOLO saíram idênticas (diferença 0,00 px) e o OCR leu os mesmos 550 de 550 textos, com a mesma confiança.
A avaliação completa dá os mesmos números.
Para converter de novo (por exemplo, depois de treinar outro modelo): `pip install -r requirements-dev.txt` e
`python ferramentas/exportar_onnx.py`. Um `.pt` ainda funciona em `modelo:` (config), se o ultralytics estiver instalado.

## Executável (sem instalar Python)
Baixe em **Releases** o arquivo do seu sistema: `GoldenTest-windows-x64.zip` ou `GoldenTest-linux-x64.tar.gz`.
Descompacte o arquivo. A pasta `GoldenTest/` traz dois programas:
- **`GoldenTest`**: abre a interface. No Linux sem motor de janela (GTK/Qt), abre no navegador.
- **`goldentest-cli`**: linha de comando, com os mesmos comandos `comparar` e `lote` da seção abaixo.
  O código de saída é 0 = aprovado, 1 = reprovado e 2 = erro, para usar na esteira de CI.

Os modelos não vão dentro do arquivo. Na primeira vez o programa baixa 54 MB da Release `modelos-v2`, confere o
SHA-256 e guarda os modelos na pasta do usuário: `%LOCALAPPDATA%\GoldenTest\modelos` no Windows,
`~/.local/share/goldentest/modelos` no Linux. Descompactada, a pasta tem cerca de 220 MB.

Os executáveis são gerados pelo GitHub Actions (`.github/workflows/executaveis.yml`) em todo push na `main`, como
artefato da execução. Uma tag `v*` publica também numa Release. Antes de gerar, o workflow roda os testes; depois,
testa o próprio executável, que baixa os modelos e compara dois exemplos. Para gerar localmente:
```powershell
pip install -r requirements.txt pyinstaller
pyinstaller goldentest.spec --noconfirm      # resultado em dist/GoldenTest/
```

## Interface gráfica
```powershell
.\goldentest.bat
```
(ou dois cliques em `goldentest.bat`, ou `python -m goldentest`). Abre uma janela com:

> Existe também `goldentest.ps1`, mas o Windows bloqueia scripts `.ps1` por padrão ("a execução de scripts foi desabilitada").
> O `.bat` faz o mesmo e não depende dessa configuração.

- **Comparar:** arraste a tela do Figma e o print do app e clique em Comparar. As duas telas aparecem lado a lado com as divergências numeradas; clique numa divergência para dar zoom nela. A lista separa **erros e avisos** dos **dados do cenário** (caixas tracejadas em cinza). Dá para desenhar com o mouse **regiões a ignorar** ou **conteúdo dinâmico** e recomparar. Exporta o relatório em HTML, JSON ou ZIP.
- **Lote:** arraste vários arquivos ou uma pasta (`TELA_figma.png` + `TELA_app.png`) e veja aprovado/reprovado por tela.
- **Configurações:** tolerâncias de posição, tamanho, cor, texto e dados do cenário, salvas no seu computador.

Na primeira vez a interface mostra um exemplo já comparado: a Home com outro usuário, outro cartão e outra lista de
transações (4 dados do cenário) e 3 erros de verdade (“Sell All” de outra cor, botão “Receive” sumiu, botão de busca maior). Se os modelos não estiverem na pasta `modelos/`, o programa os baixa da
[Release modelos-v1](https://github.com/TabordaG/goldentest/releases/tag/modelos-v1) (cerca de 35 MB, com verificação SHA-256).

Por dentro, a interface é uma página servida por uma **API local** (FastAPI) que só atende o próprio computador (127.0.0.1)
e exige um token gerado a cada execução. A janela usa o motor de navegador do sistema (pywebview); sem ele, abre no navegador padrão.
Opções: `python -m goldentest interface --navegador` ou `--sem-janela` (só a API).

## Linha de comando
No PowerShell, dentro da pasta do projeto:

```powershell
.\goldentest.bat comparar exemplos\home_real_figma.png exemplos\home_real_app.png --abrir
```

- Saída no terminal: veredito e lista de divergências (`[REPROVA]`, `[aviso]` ou `[dado]`).
- Relatório em `relatorios\<nome do app>\`:
  - `relatorio.html`: as duas telas lado a lado com as caixas numeradas, mais a tabela;
  - `resultado.json`: tudo em formato de dados, para outra ferramenta ler;
  - `figma_marcado.png` e `app_marcado.png`.
- **Código de saída:** 0 = aprovado, 1 = reprovado, 2 = erro. Dá para usar direto numa esteira de CI.

Vários pares de uma vez (arquivos `NOME_figma.png` + `NOME_app.png` na mesma pasta):

```powershell
.\goldentest.bat lote avaliacao\pares --saida relatorios\lote
```

Outra configuração (tolerâncias, `ignorar_regioes`, `regioes_dinamicas`): copie `config\tolerancias.yaml`, edite e passe
`--config meu.yaml`.

Em Python:
```python
from goldentest import comparar_telas
resultado, telas = comparar_telas("figma.png", "app.png")
resultado.aprovado, [d.descricao for d in resultado.divergencias]
```

## Como funciona
| # | Etapa | O que faz |
|---|---|---|
| 1 | Preparar (`preparar.py`) | Põe o print na largura do Figma, corta a barra de status das duas imagens, corrige um deslocamento global pequeno (correlação de fase) e compara só a altura comum |
| 2 | Detectar (`detectar.py`) | O YOLO V5 acha os componentes (Texto, Botão, Ícone, Imagem, Campo, Seleção, Barra, Contêiner) |
| 3 | Casar (`casar.py`) | Cada componente do Figma é procurado no app por correlação de imagem, perto da posição esperada e em várias escalas (0,80 a 1,25). Se não acha, tenta um componente detectado por perto. Sobras: candidatos a "removido" ou "novo" |
| 4 | Medir (`nucleo.py`, `comparar.py`) | Para cada par: deslocamento em px, tamanho em %, cor (ΔE2000 do fundo e do conteúdo) |
| 5 | Análise residual (`residual.py`) | Compensa o movimento de cada componente e analisa o que ainda mudou. Pega o que o detector não separou sozinho: setas, ícones dentro de linhas, textos pequenos |
| 5b | Texto (`ocr.py`) | Nos componentes de texto (Texto, Botão, Campo, Seleção, Barra) cujos pixels mudaram, o OCR (EasyOCR, modelo latino pt/en) lê os dois lados e compara só letras e números. Também distingue "texto trocado" de "removido" |
| 6 | Confirmar | Só vale divergência em que os pixels mudaram de verdade, o que filtra compressão e desfoque |
| 6b | Dados do cenário (`dinamico.py`) | Acha listas e classifica textos: o que é dado vira `dado` (não reprova) se o estilo ou a estrutura confere; senão `estilo` ou `estrutura` |
| 7 | Veredito (`veredito.py`) | Junta componentes que andaram igual numa "seção deslocada", tira duplicatas (pai e filho), junta pedaços vizinhos do mesmo problema (ícone + rótulo de um botão que sumiu), aplica as regiões ignoradas e as tolerâncias |
| 8 | Relatório (`relatorio.py`) | HTML, JSON e PNGs marcados |

**Tipos de divergência:** `removido`, `novo`, `deslocado`, `tamanho`, `cor`, `conteudo`, `texto`, `estilo`, `estrutura`, `secao_deslocada` e `dado` (não reprova).

**Tolerâncias padrão** (`config/tolerancias.yaml`):
- posição: até 3 px;
- tamanho: até 7%;
- cor: ΔE até 6;
- seção deslocada até 8 px: só aviso;
- texto: `ignorar_maiusculas` (padrão não) e `confianca_min` 0,3 para a leitura valer.
  O OCR precisa de `modelos/ocr/latin_g2.onnx` e `latin_g2.json`; sem eles a etapa é pulada.

## Avaliação (pares sintéticos com gabarito)
```powershell
& E:\GoldenTest_local\.venv\Scripts\python.exe avaliacao\rodar_avaliacao.py --relatorios
& E:\GoldenTest_local\.venv\Scripts\python.exe tests\teste_basico.py
& E:\GoldenTest_local\.venv\Scripts\python.exe tests\teste_api.py
```

| Conjunto | Pares | Veredito certo | Defeitos achados | Alarmes falsos |
|---|---|---|---|---|
| Gritantes (desvio de 10–24 px, cor trocada, ±25%) | 6 | 6/6 | 15/15 | 0 |
| Sutis (3–6 px, brilho ±20%, ±10%) | 6 | 6/6 | 11/15 | 0 |
| **Validação: telas e sorteio novos** | 14 | **14/14** | **33/36 (92%)** | 1 |
| Texto (cortado ou trocado por outro rótulo) | 12 | 12/12 | 20/20 | 0 |
| **Dados reais** (outro usuário/lista + erros de verdade) | 4 | 4/4 | 9/9 | 0 |

No conjunto "dados reais" (`avaliacao/gerar_dinamico.py`), os 8 dados do cenário (nome, cargo, e-mail, titular, número do
cartão, listas com outros itens) saem todos como `dado`, e nenhum vira erro. Antes dessa etapa, a mesma Home dava 23
divergências, 20 delas só por causa dos dados.

No conjunto de texto, 15 dos 20 defeitos saem descritos como `texto` com as duas leituras
(ex.: Figma “Biometric”, app “Biome”); os outros 5 são reprovados como `removido` ou `conteudo`.
Sem OCR o software também reprovava os 20, mas descrevia todos como cor, removido ou conteúdo.

- Para gerar pares de novo, aponte `GOLDENTEST_FIGMA` para a pasta com os PNGs das telas do Figma.
- Os pares são gerados por `avaliacao/gerar_pares.py` (`python gerar_pares.py`, `... sutil`, `... val`, `... texto`).
- Cada par aplica defeitos a uma tela do Figma e simula a renderização do app: escala 1080 px, desfoque, JPEG e um bloco deslocado 2 px, que deve ser ignorado.
- **Cuidado ao citar:** as tolerâncias foram escolhidas olhando os conjuntos "gritante" e "sutil", e duas correções (cor em recortes finos e borda inferior) vieram de erros vistos na validação. O número que vale é o de **pares reais** (fase F3).

## Limitações conhecidas (próximas fases)
- **OCR erra em texto muito pequeno, fino ou estilizado.** Leitura com pouca confiança não reprova, e o conteúdo vira só "conteúdo diferente" quando os pixels mudam.
- **O OCR é só latino (pt/en).** Diferença só de maiúsculas reprova, a menos que `ignorar_maiusculas: true`.
- **Mudanças muito sutis de cor** (brilho ±20% em ícone claro sobre fundo claro) ficam abaixo do limiar de ruído.
- **Componente que andou mais de 70 px** é procurado só pelo detector; se o detector não o achar, vira removido + novo.
- **Telas com rolagem:** só a altura comum é comparada.
- **Dados do cenário:** "nome próprio" é uma heurística (2 a 4 palavras com inicial maiúscula). Um rótulo fixo de duas
  palavras trocado por outro nome pode passar como dado; nesse caso, só o estilo é conferido. Fotos, gráficos e textos
  livres sem padrão precisam ser marcados como **conteúdo dinâmico**.
- **Listas** precisam de uma coluna de ícones (3 ou mais) com o mesmo passo; listas sem ícone ainda não são reconhecidas.
- **A barra de status é cortada por fração fixa** (padrão 5,5%); ajuste `barra_status.app` para prints Android (cerca de 0,03–0,04).

## Estrutura
```
goldentest/   preparar · detectar (+ onnx_yolo) · casar · comparar · residual · cor (ΔE2000) · ocr (+ onnx_ocr) · veredito · relatorio · nucleo · __main__
              dinamico (erro × dado do cenário) · api (API local) · app (abre a janela) · modelos · web/ (a interface)
config/       tolerancias.yaml
modelos.json  versão, endereço e SHA-256 dos modelos da Release
modelos/      v5_etapa2.onnx (YOLO11s treinado na V5) · ocr/latin_g2.onnx + .json (EasyOCR) — usados pelo programa
              v5_etapa2.pt · ocr/latin_g2.pth — originais em PyTorch, só para converter de novo
ferramentas/  exportar_onnx.py (PyTorch → ONNX) · entrada.py (início do executável) · icone.ico/.png
goldentest.spec  receita do PyInstaller · .github/workflows/executaveis.yml (Windows e Linux)
avaliacao/    gerar_pares.py · gerar_exemplo_real.py · gerar_dinamico.py · rodar_avaliacao.py · pares*/ gt*/ (gabarito)
exemplos/     home_real_* (exemplo inicial: dados reais + 3 erros) · signin_* (outra proporção, fiel e com bug) · home_*
tests/        teste_basico.py · teste_api.py
```
