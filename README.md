# GoldenTest: a tela do app segue o Figma?

Recebe o **PNG da tela no Figma** e o **print do app rodando**, aponta o que está diferente e dá o veredito
**APROVADO / REPROVADO**, como um golden test. Versão 0.3: layout, cor e texto, com interface gráfica.

## Instalação
```powershell
git clone https://github.com/TabordaG/goldentest
cd goldentest
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
$env:GOLDENTEST_PYTHON = "$PWD\.venv\Scripts\python.exe"
```
Os modelos já vêm em `modelos/`: o YOLO (`v5_etapa2.pt`) e o OCR (`ocr/latin_g2.pth`). GPU NVIDIA é opcional; na CPU fica mais lento.

## Interface gráfica
```powershell
.\goldentest.bat
```
(ou dois cliques em `goldentest.bat`, ou `python -m goldentest`). Abre uma janela com:

> Existe também `goldentest.ps1`, mas o Windows bloqueia scripts `.ps1` por padrão ("a execução de scripts foi desabilitada").
> O `.bat` faz o mesmo e não depende dessa configuração.

- **Comparar:** arraste a tela do Figma e o print do app e clique em Comparar. As duas telas aparecem lado a lado com as divergências numeradas; clique numa divergência para dar zoom nela. Dá para desenhar com o mouse **regiões a ignorar** (hora, foto, nome) e recomparar. Exporta o relatório em HTML, JSON ou ZIP.
- **Lote:** arraste vários arquivos ou uma pasta (`TELA_figma.png` + `TELA_app.png`) e veja aprovado/reprovado por tela.
- **Configurações:** tolerâncias de posição, tamanho, cor e texto, salvas no seu computador.

Na primeira vez a interface mostra um exemplo já comparado. Se os modelos não estiverem na pasta `modelos/`, o programa os baixa da
[Release modelos-v1](https://github.com/TabordaG/goldentest/releases/tag/modelos-v1) (cerca de 35 MB, com verificação SHA-256).

Por dentro, a interface é uma página servida por uma **API local** (FastAPI) que só atende o próprio computador (127.0.0.1)
e exige um token gerado a cada execução. A janela usa o motor de navegador do sistema (pywebview); sem ele, abre no navegador padrão.
Opções: `python -m goldentest interface --navegador` ou `--sem-janela` (só a API).

## Linha de comando
No PowerShell, dentro da pasta do projeto:

```powershell
.\goldentest.bat comparar exemplos\signin_figma.png exemplos\signin_app_bug.png --abrir
```

- Saída no terminal: veredito e lista de divergências.
- Relatório em `relatorios\<nome do app>\`:
  - `relatorio.html`: as duas telas lado a lado com as caixas numeradas, mais a tabela;
  - `resultado.json`: tudo em formato de dados, para outra ferramenta ler;
  - `figma_marcado.png` e `app_marcado.png`.
- **Código de saída:** 0 = aprovado, 1 = reprovado, 2 = erro. Dá para usar direto numa esteira de CI.

Vários pares de uma vez (arquivos `NOME_figma.png` + `NOME_app.png` na mesma pasta):

```powershell
.\goldentest.bat lote avaliacao\pares --saida relatorios\lote
```

Outra configuração (tolerâncias, regiões a ignorar): copie `config\tolerancias.yaml`, edite e passe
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
| 7 | Veredito (`veredito.py`) | Junta componentes que andaram igual numa "seção deslocada", tira duplicatas (pai e filho), aplica as regiões ignoradas e as tolerâncias |
| 8 | Relatório (`relatorio.py`) | HTML, JSON e PNGs marcados |

**Tipos de divergência:** `removido`, `novo`, `deslocado`, `tamanho`, `cor`, `conteudo`, `texto`, `secao_deslocada`.

**Tolerâncias padrão** (`config/tolerancias.yaml`):
- posição: até 3 px;
- tamanho: até 7%;
- cor: ΔE até 6;
- seção deslocada até 8 px: só aviso;
- texto: `ignorar_maiusculas` (padrão não) e `confianca_min` 0,3 para a leitura valer.
  O OCR precisa de `modelos/ocr/latin_g2.pth`; sem esse arquivo a etapa é pulada.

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
- **Conteúdo dinâmico** (hora, nomes, fotos) precisa de `ignorar_regioes`.
- **A barra de status é cortada por fração fixa** (padrão 5,5%); ajuste `barra_status.app` para prints Android (cerca de 0,03–0,04).

## Estrutura
```
goldentest/   preparar · detectar · casar · comparar · residual · ocr · veredito · relatorio · nucleo · __main__
              api (API local) · app (abre a janela) · modelos (onde estão / download) · web/ (a interface)
config/       tolerancias.yaml
modelos.json  versão, endereço e SHA-256 dos modelos da Release
modelos/      v5_etapa2.pt (YOLO11s treinado na V5) · ocr/latin_g2.pth (EasyOCR)
avaliacao/    gerar_pares.py · rodar_avaliacao.py · pares*/ gt*/ (gabarito) · relatorios/
exemplos/     signin_* (print em outra proporção, fiel e com bug) · home_*
tests/        teste_basico.py · teste_api.py
```
