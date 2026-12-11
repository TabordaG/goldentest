"""Estruturas de dados do GoldenTest."""
from dataclasses import dataclass, field

CLASSES = ["Texto", "Botao", "Icone", "Imagem", "Campo", "Selecao", "Barra", "Conteiner"]
NOMES = {"Texto": "Texto", "Botao": "Botão", "Icone": "Ícone", "Imagem": "Imagem", "Campo": "Campo",
         "Selecao": "Seleção", "Barra": "Barra", "Conteiner": "Contêiner"}


@dataclass
class Componente:
    """Componente detectado. caixa = [x1, y1, x2, y2] em pixels da imagem normalizada."""
    caixa: list
    classe: str
    conf: float

    @property
    def nome(self):
        return NOMES.get(self.classe, self.classe)

    @property
    def largura(self):
        return self.caixa[2] - self.caixa[0]

    @property
    def altura(self):
        return self.caixa[3] - self.caixa[1]

    @property
    def centro(self):
        return ((self.caixa[0] + self.caixa[2]) / 2, (self.caixa[1] + self.caixa[3]) / 2)


@dataclass
class Divergencia:
    tipo: str                   # removido, novo, deslocado, tamanho, cor, conteudo, secao_deslocada
    descricao: str
    classe: str = ""
    caixa_figma: list = None    # [x, y, largura, altura] no PNG original do Figma
    caixa_app: list = None      # [x, y, largura, altura] no print original do app
    medidas: dict = field(default_factory=dict)
    severidade: str = "erro"    # erro (reprova) ou aviso
    numero: int = 0


@dataclass
class Resultado:
    aprovado: bool
    divergencias: list
    info: dict
