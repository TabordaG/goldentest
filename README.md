<h1 align="center">
  <img src="ferramentas/icone.png" alt="GoldenTest" width="96"><br>
  GoldenTest
</h1>

<h4 align="center">A tela do app segue o Figma? Compara o design com o print do app e dá o veredito: APROVADO ou REPROVADO.</h4>

<p align="center">
  <a href="https://github.com/TabordaG/goldentest/releases/latest"><img src="https://img.shields.io/github/v/release/TabordaG/goldentest?label=vers%C3%A3o" alt="versão"></a>
  <a href="https://github.com/TabordaG/goldentest/actions/workflows/executaveis.yml"><img src="https://github.com/TabordaG/goldentest/actions/workflows/executaveis.yml/badge.svg" alt="build"></a>
  <img src="https://img.shields.io/badge/python-3.12-blue" alt="python 3.12">
  <img src="https://img.shields.io/badge/modelo-YOLO11s%20%C2%B7%20ONNX-orange" alt="YOLO11s ONNX">
  <img src="https://img.shields.io/badge/Windows%20%C2%B7%20Linux-lightgrey" alt="Windows e Linux">
</p>

<p align="center">
  <a href="#-destaques">Destaques</a> •
  <a href="#-começar">Começar</a> •
  <a href="#-como-funciona">Como funciona</a> •
  <a href="#-modelo">Modelo</a> •
  <a href="#-resultados">Resultados</a> •
  <a href="#️-limitações">Limitações</a> •
  <a href="#-licença-e-créditos">Licença</a>
</p>

<p align="center"><img src="docs/interface.jpg" alt="Interface do GoldenTest comparando a Home do Figma com o print do app" width="900"></p>

Golden test de interface com visão computacional. Você entrega o **PNG da tela no Figma** e o **print do app
rodando**. O GoldenTest acha cada componente com um detector **YOLO11s** treinado para interfaces móveis e lê os textos
com **OCR**. Depois mede posição, tamanho e cor de cada componente e aponta o que está fora do design.
Projeto da disciplina *Tópicos Avançados em IA* (mestrado, UFMT).

## ✨ Destaques
- **Veredito explicado:** cada divergência vem numerada, com uma caixa nas duas telas e uma frase. Exemplo: “Texto
  ‘Sell All’: cor diferente (ΔE 19)”.
- **Erro × dado do cenário:** o Figma usa dados de exemplo e o app usa dados reais. Nome, e-mail, valores e itens de
  lista diferentes **não reprovam**, desde que o estilo confira.
- **Layout, cor e texto:** componente deslocado, maior ou menor, removido ou novo, cor (ΔE2000) e texto trocado (OCR).
- **Interface, linha de comando e lote:** a CLI devolve código de saída 0/1/2, para usar na esteira de CI.
- **Leve:** os modelos são ONNX e rodam na CPU, sem PyTorch. Uma comparação leva 2 a 3 s.
- **Ajustável:** tolerâncias, regiões ignoradas e regiões de conteúdo dinâmico, pela interface ou por YAML.

## 🚀 Começar

**Executável (sem instalar nada):** baixe em [Releases](https://github.com/TabordaG/goldentest/releases/latest) o
`GoldenTest-windows-x64.zip` ou o `GoldenTest-linux-x64.tar.gz`. Descompacte e abra **`GoldenTest`**.
Na primeira vez ele baixa os modelos (54 MB) e confere o SHA-256.

**Pelo código-fonte:**
```bash
git clone https://github.com/TabordaG/goldentest && cd goldentest
pip install -r requirements.txt
python -m goldentest                     # abre a interface
```

**Linha de comando:**
```bash
python -m goldentest comparar figma.png app.png --abrir   # um par; --abrir mostra o relatório HTML
python -m goldentest lote pasta/                          # pares NOME_figma.png + NOME_app.png
```
O código de saída é `0` para aprovado, `1` para reprovado e `2` para erro. No executável, use `goldentest-cli` no lugar de `python -m goldentest`.

## 🧠 Como funciona

```mermaid
flowchart LR
  A[Figma PNG] --> P[Preparar<br/>escala · barra de status · alinhamento]
  B[Print do app] --> P
  P --> D[Detectar<br/>YOLO11s · 8 classes]
  D --> C[Casar<br/>correlação de imagem]
  C --> M[Medir<br/>posição · tamanho · ΔE2000]
  M --> R[Residual<br/>o que o detector não separou]
  R --> T[Texto<br/>OCR pt/en]
  T --> Z[Erro × dado<br/>do cenário]
  Z --> V{Veredito}
  V --> H[Relatório<br/>HTML · JSON · PNG]
```

Cada divergência recebe um de três níveis:

| Nível | Reprova? | Exemplos |
|---|---|---|
| **erro** | sim | botão de outra cor, elemento que sumiu, ícone 25% maior, rótulo fixo trocado (“Settings” → “Configurações”) |
| **aviso** | não | uma seção inteira deslocada poucos pixels |
| **dado do cenário** | não | nome, e-mail, valor, data, número do cartão, lista com outros itens, desde que o **estilo** confira |

<details>
<summary><b>Detalhes do pipeline e tolerâncias</b></summary>

| Etapa | Arquivo | O que faz |
|---|---|---|
| Preparar | `preparar.py` | Põe o print na largura do Figma, corta a barra de status e corrige um deslocamento global (correlação de fase) |
| Detectar | `detectar.py`, `onnx_yolo.py` | O YOLO acha os componentes |
| Casar | `casar.py` | Procura cada componente do Figma no app, perto da posição esperada, em escalas de 0,80 a 1,25 |
| Medir | `comparar.py`, `cor.py` | Deslocamento (px), tamanho (%), cor do fundo e do conteúdo (ΔE2000) |
| Residual | `residual.py` | Compensa o movimento e acha o que ainda mudou: setas, ícones dentro de linhas, textos pequenos |
| Texto | `ocr.py`, `onnx_ocr.py` | Lê os dois lados com o reconhecedor do EasyOCR e compara só letras e números |
| Dados | `dinamico.py` | Classifica textos (e-mail, valor, data, nome…) e listas. Um dado só passa se o estilo ou a estrutura da linha conferir |
| Veredito | `veredito.py` | Junta seções deslocadas, tira duplicatas, aplica regiões e tolerâncias |

Tolerâncias padrão (`config/tolerancias.yaml`):
- posição: 3 px;
- tamanho: 7%;
- cor: ΔE 6;
- seção deslocada de até 8 px: só aviso;
- leitura do OCR: só vale com confiança ≥ 0,3.

Na interface, **Ignorar região** desliga a conferência de uma área. **Marcar conteúdo dinâmico** confere só cor e
estilo nessa área (para foto, gráfico ou anúncio).
</details>

## 🤖 Modelo

### Detector de componentes
| | |
|---|---|
| **Tarefa** | detecção de objetos em telas de app (caixas + classe) |
| **Arquitetura** | YOLO11s, 9,4 M parâmetros, 33,6 GFLOPs. Parte do modelo pré-treinado no COCO |
| **Classes (8)** | `Texto` · `Botao` · `Icone` · `Imagem` · `Campo` · `Selecao` · `Barra` · `Conteiner` |
| **Entrada** | 800 px no lado maior, letterbox retangular (múltiplo de 32) |
| **Pós-processamento** | confiança ≥ 0,25, NMS por classe com IoU 0,5 |
| **Formato** | ONNX, opset 17, 38 MB ([Release `modelos-v2`](https://github.com/TabordaG/goldentest/releases/tag/modelos-v2)). O original `.pt` está em `modelos/` |
| **Velocidade** | ~90 ms por tela na CPU (Ryzen 7 2700, onnxruntime) |

**Dados de treino:** quatro bases públicas. Os rótulos de cada base foram convertidos para as mesmas 8 classes, por um
critério visual.

| Base | Origem | Telas (treino / val / teste) |
|---|---|---|
| [CLAY](https://github.com/google-research-datasets/clay) | Rico com rótulos revisados (Li et al., CHI 2022), Android | 43.567 / 6.005 / 8.359 |
| VINS | Bunian et al., CHI 2021: iOS, Android e designs, sem as telas do Rico | 2.048 / 251 / 251 |
| MUD | Feng et al., CHI 2024: Android atual; tipo do elemento inferido da classe Android | 11.708 / 1.535 / 1.531 |
| [iOS-1K](https://huggingface.co/datasets/atharparvezce/iOS-1K-Mobile-UI-Dataset) | iOS atual (2026) | 709 / 107 / 181 |

**Treino:** duas etapas, AdamW, `fliplr=0` (telas não se espelham), mosaic, 800 px, lote 4, GPU GTX 1660 SUPER.
1. **Pré-treino amplo** com CLAY + VINS, 10 épocas, `lr0` 7,1·10⁻⁴.
2. **Ajuste fino no estilo atual** com MUD + iOS-1K (repetida 3×) + VINS, 12 épocas, `lr0` 3·10⁻⁴.

**Métricas** (modelo final, validação da etapa 2): precisão **0,737**, revocação **0,555**, mAP50 **0,630** e
mAP50-95 **0,506**. Por base de teste:

| Base de teste | mAP50 | mAP50-95 | AP50 Texto | Botao | Icone | Imagem | Campo | Selecao | Barra | Conteiner |
|---|---|---|---|---|---|---|---|---|---|---|
| VINS | **0,739** | 0,611 | 0,909 | 0,976 | 0,836 | 0,770 | 0,882 | 0,353 | — | 0,449 |
| iOS-1K | **0,630** | 0,436 | 0,714 | 0,676 | 0,605 | 0,607 | 0,468 | 0,727 | 0,863 | 0,376 |
| MUD | **0,477** | 0,382 | 0,606 | 0,656 | 0,617 | 0,421 | 0,815 | 0,664 | 0,005 | 0,034 |
| CLAY | 0,292 | 0,223 | 0,478 | 0,347 | 0,478 | 0,452 | 0,012 | 0,438 | 0,002 | 0,130 |

<details>
<summary><b>Comparação com as versões anteriores e matriz de confusão</b></summary>

mAP50 nas mesmas telas de teste:

| Modelo | VINS | iOS-1K | MUD | CLAY |
|---|---|---|---|---|
| V4 (Rico + VINS) | 0,535 | 0,263 | 0,295 | 0,366 |
| V5 etapa 1 (CLAY + VINS) | 0,688 | 0,300 | 0,208 | **0,613** |
| **V5 etapa 2 (final)** | **0,739** | **0,630** | **0,477** | 0,292 |

O ajuste fino ganhou muito em telas atuais (iOS-1K +0,33, MUD +0,27) e perdeu no Android antigo do CLAY. A troca foi
proposital: as telas do Figma do projeto seguem o estilo atual.

<p align="center"><img src="docs/matriz_confusao.png" alt="Matriz de confusão normalizada do modelo final" width="640"></p>

As confusões mais comuns são `Barra` → `Botao`, `Conteiner` → `Imagem`/`Icone` e caixas de `Texto` sem rótulo no
gabarito (coluna *background*).
</details>

### OCR
O reconhecedor **latin_g2** do [EasyOCR](https://github.com/JaidedAI/EasyOCR) (CRNN: VGG + BiLSTM + CTC), limitado aos
caracteres de português e inglês. O YOLO já diz onde está cada texto, por isso só o reconhecedor roda.
Foi convertido para ONNX (15 MB), sem nenhuma mudança no resultado.

**Conversão para ONNX:** o pré e o pós-processamento foram reescritos em NumPy. Em 47 telas o resultado é **idêntico**
ao PyTorch: diferença de 0,00 px nas caixas e os mesmos textos em 550 de 550 leituras.
Para converter de novo: `pip install -r requirements-dev.txt` e `python ferramentas/exportar_onnx.py`.

## 📊 Resultados
O GoldenTest foi avaliado em pares sintéticos com gabarito. Cada par aplica defeitos conhecidos a uma tela do Figma e
simula o print de um celular: escala 1080 px, desfoque, JPEG e um bloco deslocado 2 px, que deve ser ignorado.

| Conjunto | Pares | Veredito certo | Defeitos achados | Alarmes falsos |
|---|---|---|---|---|
| Gritantes (10–24 px, cor trocada, ±25%) | 6 | 6/6 | 15/15 | 0 |
| Sutis (3–6 px, brilho ±20%, ±10%) | 6 | 6/6 | 11/15 | 0 |
| **Validação** (telas e sorteio novos) | 14 | **14/14** | **33/36** | 1 |
| Texto cortado ou trocado | 12 | 12/12 | 20/20 | 0 |
| **Dados reais** (outro usuário e outra lista, mais erros de verdade) | 4 | 4/4 | 9/9 | 0 |

No conjunto de dados reais, os 8 dados do cenário saíram como `dado`, e nenhum deles reprovou. As tolerâncias foram
escolhidas olhando os conjuntos gritante e sutil. O número que vale é o da **validação**.

## ⚠️ Limitações
- Mudança de cor muito sutil (brilho ±20% em ícone claro sobre fundo claro) fica abaixo do limiar de ruído.
- O OCR é só latino (pt/en) e erra em texto muito pequeno ou estilizado. Leitura pouco confiável não reprova.
- “Nome próprio” é uma heurística (2 a 4 palavras com inicial maiúscula). Fotos, gráficos e texto livre devem ser
  marcados como conteúdo dinâmico.
- Listas só são reconhecidas com uma coluna de 3 ou mais ícones no mesmo passo.
- Telas com rolagem: só a altura comum às duas é comparada.
- O detector perde qualidade em Android antigo (CLAY: mAP50 0,29).

<details>
<summary><b>🛠️ Desenvolvimento</b></summary>

```bash
pip install -r requirements-dev.txt          # inclui PyTorch, só para treinar/converter
python tests/teste_basico.py && python tests/teste_api.py
python avaliacao/rodar_avaliacao.py          # tabela de resultados acima
pyinstaller goldentest.spec --noconfirm      # executável em dist/GoldenTest/
```
Uma tag `v*` faz o GitHub Actions testar, gerar os executáveis de Windows e Linux e publicar numa Release.

```
goldentest/    o pacote: pipeline, API local (FastAPI), interface web (pywebview) e CLI
config/        tolerancias.yaml
modelos/       YOLO e OCR em ONNX (e os originais em PyTorch)
avaliacao/     gerador de pares sintéticos, gabaritos e avaliação
ferramentas/   conversão para ONNX, entrada do executável, ícone
exemplos/      pares de telas de exemplo
tests/         testes de unidade e da API
```
</details>

## 📄 Licença e créditos
- O detector foi treinado com o [Ultralytics YOLO11](https://github.com/ultralytics/ultralytics), e por isso os pesos
  herdam a licença **AGPL-3.0**.
- O EasyOCR usa a licença Apache-2.0.
- As bases de treino (Rico/CLAY, VINS, MUD, iOS-1K) seguem as licenças dos autores.

Obrigado aos autores dessas bases e às equipes do Ultralytics e do EasyOCR.
