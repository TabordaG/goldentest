# Construção do modelo

Este documento explica como o detector de componentes de tela do GoldenTest foi construído: com quais dados,
como esses dados foram preparados, como o modelo foi treinado e como foi avaliado. O código está na pasta
[`treino/`](../treino); o modelo resultante é o `modelos/v5_etapa2.pt` usado pela aplicação.

| Arquivo | Conteúdo |
|---|---|
| `treino/GoldenTestV5_treino.ipynb` | o fluxo de treino que gerou o modelo final: bases → etapa 1 → etapa 2 → avaliação → exportação |

O notebook é a V5 do projeto sem as seções de teste usadas durante o desenvolvimento (gabarito próprio, plugin do
Figma, `uiautomator`, CVAT, treino em etapa única, comparação com o Figma e OCR).

A avaliação do **sistema completo** (veredito APROVADO/REPROVADO em pares sintéticos) está em `avaliacao/` e no README.

---

## 1. O que o modelo faz

O GoldenTest compara a tela do Figma com o print do app. Comparar pixel a pixel não funciona, porque o design usa
dados de exemplo e o app mostra dados reais; por isso a comparação é feita pela **estrutura**: quais componentes
existem, onde estão, de que tamanho e de que cor.

O detector é a parte de visão computacional dessa comparação. Ele recebe a imagem de uma tela e devolve cada
componente com classe, caixa e confiança. O mesmo modelo roda nos dois lados (Figma e app), para que as classes sejam
as mesmas.

```mermaid
flowchart LR
    F[PNG do Figma] --> D
    A[Print do app] --> D
    D[Detector YOLO11s<br/>8 classes] --> C[Casar, medir, OCR,<br/>veredito]
```

---

## 2. Arquitetura

- **Modelo:** YOLO11s (Ultralytics), 9,4 milhões de parâmetros.
- **Transfer learning:** parte dos pesos pré-treinados no COCO. Backbone, neck e a parte de localização da cabeça
  vêm prontos; a camada de classificação é refeita para as 8 classes (no COCO eram 80).
- **Fine-tuning completo:** todas as camadas são ajustadas, porque telas de app (texto pequeno, ícones chapados,
  fundos lisos) são muito diferentes de fotos.
- **Na aplicação:** o `.pt` foi convertido para ONNX (`ferramentas/exportar_onnx.py`) e roda na CPU, ~90 ms por tela.

---

## 3. Classes

8 classes, definidas **pelo que se vê na tela**. A mesma regra vale para todas as bases.

| Classe | O que é | Não é |
|---|---|---|
| Texto | trecho de texto solto (título, parágrafo, rótulo, link) | texto ou ícone **dentro** de um botão (o botão é a unidade) |
| Botao | área clicável com texto e/ou fundo próprio (inclui abas e FAB) | ícone solto clicável (é Icone) |
| Icone | pictograma pequeno (até ~12% da largura da tela) | foto, logo, avatar (é Imagem) |
| Imagem | foto, ilustração, logo, avatar, mapa | imagem de fundo da tela inteira (descartada) |
| Campo | entrada de texto, busca, dropdown/spinner | |
| Selecao | checkbox, switch/toggle, radio | |
| Barra | barra superior do app, tab bar, navegação inferior | barra de status do sistema (cortada da imagem) |
| Conteiner | card, modal/diálogo, bottom sheet, menu lateral | item de lista sem borda/sombra (descartado) |

As primeiras versões usavam 10 classes; navegação inferior, seleção e modal tinham poucos exemplos e resultados
instáveis. Como o sistema usa a posição dos componentes, uma barra do topo e uma de baixo não precisam ser classes
diferentes.

---

## 4. Dados

| Base | Origem | Telas (treino / val / teste) | Etapa |
|---|---|---|---|
| [CLAY](https://github.com/google-research-datasets/clay) | Rico (Android, 2017) com rótulos revisados (Li et al., CHI 2022) | 43.567 / 6.005 / 8.359 | 1 |
| [VINS](https://github.com/sbunian/VINS) | Android, iOS e designs (Bunian et al., CHI 2021), sem as telas do Rico | 2.048 / 251 / 251 | 1 e 2 |
| [MUD](https://github.com/sidongfeng/MUD) | Android atual (Feng et al., CHI 2024) | 11.708 / 1.535 / 1.531 | 2 |
| [iOS-1K](https://huggingface.co/datasets/atharparvezce/iOS-1K-Mobile-UI-Dataset) | iOS atual (Parvez et al., 2026) | 709 / 107 / 181 | 2 |

As bases não são redistribuídas aqui (cada uma segue a licença dos autores; a iOS-1K é CC BY-NC 4.0). O notebook 01
baixa cada base da fonte original e converte para o formato YOLO.

**Por que essas bases.**
- **CLAY** em vez dos rótulos semânticos do Rico, que vêm da árvore de views e têm ruído (elementos invisíveis,
  nós duplicados, componentes sem rótulo).
- **VINS original** em vez da cópia do Roboflow, que tinha telas esticadas para 640×640 e espelhadas. As telas da VINS
  que vieram do Rico ficaram de fora, para não aparecerem no treino de uma base e no teste de outra.
- **MUD e iOS-1K** porque o modelo treinado só com Rico e VINS não reconhecia o estilo atual (barras inferiores
  flutuantes, cabeçalhos sem faixa, switches modernos), que é o estilo das telas do Figma do projeto.

**Conversão de classes** (tabelas `MAPA_CLAY`, `MAPA_VINS`, `MAPA_IOS` e função `tipo_android` no notebook, Etapas 4 e A1 a A4):

| Classe | CLAY | VINS | iOS-1K |
|---|---|---|---|
| Texto | TEXT, LABEL | Text | Label, Plain Text, Text, Clickable Text |
| Botao | BUTTON | TextButton | Button, Floating Action Button, Tab, Chip |
| Icone | PICTOGRAM | Icon | Icon |
| Imagem | IMAGE, MAP | Image, Map | Image, Illustration, Logo, Avatar, Map View, Gallery |
| Campo | TEXT_INPUT, SPINNER | EditText, Spinner | Text Field, Search Bar, Dropdown Menu |
| Selecao | CHECK_BOX, SWITCH, RADIO_BUTTON | CheckBox, CheckedTextView, Switch, Remember | Switch, Toggle, Checkbox, Radio Button |
| Barra | TOOLBAR, NAVIGATION_BAR | Toolbar, BottomNavigation, MultiTab | Tab Bar, Top Navigation Bar, Toolbar |
| Conteiner | CARD_VIEW, DRAWER | Card, Modal, Drawer | Card, Dialog, Bottom Sheet, Side Navigation |

Na **MUD** não há o tipo de cada elemento, só a árvore de views do Android. O tipo é inferido do nome da classe Java
(`EditText` → Campo, `Switch` → Selecao, `Toolbar`/`BottomNavigationView` → Barra, `CardView` → Conteiner, `ImageView`
pequeno e quadrado → Icone, maior → Imagem, `TextView` clicável → Botao). Por ser aproximado, a MUD entra só no ajuste
fino. Telas em paisagem, com menos de 3 elementos ou com mais de 50% de nós genéricos (`View`, `WebView`) são descartadas.

---

## 5. Pré-processamento

Igual para todas as bases (funções `limpar_caixas` e `salvar_tela`):

1. **Corte das barras do sistema.** A barra de status e a navegação do Android (◁ ○ □) não são do app; sem o corte,
   uma versão anterior passou a marcar a barra de status como barra do app. Corte do topo: 3,75% (Android), 5% (iOS e
   design). Embaixo: 7,5% no Rico/CLAY; na MUD, calculado pela árvore de views.
2. **Regra única.** Texto, Ícone ou Imagem com 90% da área dentro de um Botão é removido. Caixas com menos de 4 px,
   com mais de 90% da tela ou duplicadas são removidas.
3. **Tamanho.** Lado maior em 960 px, sem esticar.
4. **Divisão.** CLAY: divisão oficial. Demais: fixa por *hash* do nome (80/10/10; iOS-1K 70/10/20). MUD: **por app**,
   para não vazar telas do mesmo app entre treino e teste.

---

## 6. Treino

Duas etapas, a partir do YOLO11s do COCO. Configuração usada no modelo final (GPU GTX 1660 SUPER):

| | Etapa 1: pré-treino amplo | Etapa 2: ajuste fino no estilo atual |
|---|---|---|
| Ponto de partida | YOLO11s (COCO) | melhor modelo da etapa 1 |
| Treino | CLAY + VINS | MUD + iOS-1K (3×) + VINS |
| Validação | CLAY + VINS | MUD + iOS-1K + VINS |
| Épocas | 10 | 12 |
| Otimizador | AdamW, lr 7,1·10⁻⁴ | AdamW, lr 3·10⁻⁴, 1 época de warmup |
| Comuns | 800 px, lote 4, momentum 0,9, `fliplr=0`, mosaic | idem |

**Por que cada base entrou.** O caminho até aqui foi testar bases e ver o que funcionava nas telas do Figma:

| Base | Por que entrou | O que mostrou |
|---|---|---|
| Rico (V2) | base grande, primeiro treino | funciona, mas é de 2017: não reconhecia barra inferior moderna nem switches |
| VINS (V3) | trazer design e iOS | ajudou pouco no Figma; é de 2021 e parte dela veio do próprio Rico |
| CLAY (V5) | o mesmo Rico, com rótulos revisados | base grande e limpa para aprender o que é cada componente |
| MUD e iOS-1K (V5) | telas atuais (2024 e 2026) | é o estilo das telas do Figma do projeto |

As bases antigas ensinam o que é um botão, um texto, um ícone; as atuais trazem o visual de hoje.

**Por que duas etapas em vez de misturar tudo.** As bases têm tamanhos muito diferentes: o CLAY tem 43 mil telas de
treino, e MUD + iOS-1K somam 12 mil. Misturando tudo, o estilo antigo dominaria o treino. Separando, a etapa 1 aprende
o que é cada componente na base maior e mais limpa, e a etapa 2 parte desse modelo e ajusta ao estilo atual, com taxa
de aprendizado menor para não perder o que foi aprendido. A iOS-1K é repetida 3× para pesar mais. A tabela da seção 7
mostra o efeito: da etapa 1 para a etapa 2, o mAP50 foi de 0,300 para 0,630 na iOS-1K e de 0,208 para 0,477 na MUD.

Essa comparação mostra que a etapa 2 funcionou, mas não que duas etapas são melhores do que misturar tudo numa etapa
só: esse treino de comparação não foi feito e fica como trabalho futuro.

**Outras escolhas:** `fliplr=0` (telas espelhadas não existem na prática); 800 px em vez de 640 (telas altas e
estreitas deixam textos e ícones pequenos demais); otimizador fixo, para os treinos serem comparáveis.

O notebook também tem a configuração completa para o Colab (T4): etapa 1 com 15 épocas e etapa 2 com 960 px e
20 épocas. O treino continua sozinho se a sessão cair (pesos copiados para o Drive a cada época).

---

## 7. Resultados

**Modelo final** (validação da etapa 2): precisão **0,737**, revocação **0,555**, mAP50 **0,630**, mAP50-95 **0,506**.

Por base de teste:

| Base de teste | mAP50 | mAP50-95 | Texto | Botao | Icone | Imagem | Campo | Selecao | Barra | Conteiner |
|---|---|---|---|---|---|---|---|---|---|---|
| VINS | **0,739** | 0,611 | 0,909 | 0,976 | 0,836 | 0,770 | 0,882 | 0,353 | — | 0,449 |
| iOS-1K | **0,630** | 0,436 | 0,714 | 0,676 | 0,605 | 0,607 | 0,468 | 0,727 | 0,863 | 0,376 |
| MUD | **0,477** | 0,382 | 0,606 | 0,656 | 0,617 | 0,421 | 0,815 | 0,664 | 0,005 | 0,034 |
| CLAY | 0,292 | 0,223 | 0,478 | 0,347 | 0,478 | 0,452 | 0,012 | 0,438 | 0,002 | 0,130 |

**Comparação com o modelo anterior e entre as etapas** (mAP50, mesmas telas de teste):

| Modelo | VINS | iOS-1K | MUD | CLAY |
|---|---|---|---|---|
| V4 (Rico + VINS, 10 classes) — baseline | 0,535 | 0,263 | 0,295 | 0,366 |
| V5 etapa 1 (CLAY + VINS) | 0,688 | 0,300 | 0,208 | **0,613** |
| **V5 etapa 2 (final)** | **0,739** | **0,630** | **0,477** | 0,292 |

- O ajuste fino ganhou muito em telas atuais (iOS-1K +0,33, MUD +0,27) e perdeu no Android antigo (CLAY). A troca foi
  proposital: as telas do Figma do projeto seguem o estilo atual.
- O modelo final supera o anterior (V4) nas três bases de estilo atual ou misto.
- As confusões mais comuns (matriz de confusão em `docs/matriz_confusao.png`) são Barra → Botao, Conteiner →
  Imagem/Icone e textos detectados que não têm rótulo no gabarito.

**Histórico.** As versões anteriores (V1 a V4) usavam Rico + VINS do Roboflow, 10 classes e 640 px. No teste do Rico,
o modelo só com Rico teve mAP50 0,711 e o Rico + VINS, 0,717; nas telas do Figma, porém, ele não detectava navegação
inferior nem seleção e marcava a barra de status como barra do app. Essas observações motivaram a V5.

---

## 8. Limitações

- Rótulos aproximados na MUD (pelo nome da classe Android).
- Cortes fixos: a altura da barra de status varia entre aparelhos.
- iOS-1K pequena (1.000 telas) e de uso não comercial.
- Desempenho baixo em Android antigo (CLAY: mAP50 0,29) e nas classes Barra e Conteiner da MUD (AP50 0,005 e 0,034).
- O treino final usou a configuração reduzida (GPU de 6 GB); a configuração completa pode melhorar os números.

---

## 9. Como reproduzir

1. Abra `treino/GoldenTestV5_treino.ipynb` no Colab (ou no Jupyter, com os caminhos da Etapa 3 ajustados).
2. Rode a Parte 0 (preparação) e a Parte A (bases, sem GPU, 2 a 3 h na primeira vez).
3. Com GPU, rode a Parte B: B1 (funções), B2 (etapa 1) e B3 (etapa 2).
4. Rode a Parte C: C1 (avaliação por base) e C2 (exportação do modelo final).

---

## Referências

- Deka et al. *Rico: A Mobile App Dataset for Building Data-Driven Design Applications.* UIST 2017.
- Li et al. *Learning to Denoise Raw Mobile UI Layouts for Improving Datasets at Scale* (CLAY). CHI 2022.
- Bunian et al. *VINS: Visual Search for Mobile User Interface Design.* CHI 2021.
- Feng et al. *MUD: Towards a Large-Scale and Noise-Filtered UI Dataset for Modern Style UI Modeling.* CHI 2024.
- Parvez, Mufti, Gull, Hammad. *MUIAnno: An Expert-Annotated Dataset and Evaluation Benchmark for Mobile UI Understanding.* arXiv:2605.17656, 2026.
- Jocher, Qiu. *Ultralytics YOLO11.* 2024.
