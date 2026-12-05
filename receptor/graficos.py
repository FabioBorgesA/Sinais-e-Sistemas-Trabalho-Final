"""Estilo comum dos gráficos do relatório e gravação em figuras/."""
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402  (o backend precisa ser escolhido antes)
from matplotlib.ticker import ScalarFormatter  # noqa: E402

from receptor.configuracao import PASTA_DE_FIGURAS  # noqa: E402

CENTIMETROS_POR_POLEGADA = 2.54
LARGURA_DA_PAGINA_CM = 16.0  # largura útil de uma página ABNT (21 - 3 - 2 cm)
RESOLUCAO_DPI = 200

COR_DO_TEXTO = "#1a1a1a"
COR_DA_CURVA = "#3b3b3b"
COR_DO_NOSSO_CANAL = "#2a6fdb"
COR_DOS_OUTROS_CANAIS = "#9a9a9a"
COR_DA_GRADE = "#e3e3e3"

plt.rcParams.update({
    "font.family": "serif",
    "mathtext.fontset": "stix",
    "font.size": 9,
    "axes.edgecolor": COR_DO_TEXTO,
    "axes.labelcolor": COR_DO_TEXTO,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": COR_DA_GRADE,
    "grid.linewidth": 0.6,
    "xtick.color": COR_DO_TEXTO,
    "ytick.color": COR_DO_TEXTO,
    "lines.linewidth": 1.0,
})


class FormatadorComVirgula(ScalarFormatter):
    """Marcas dos eixos com vírgula decimal, como pede a ABNT."""

    def __call__(self, valor, posicao=None):
        return super().__call__(valor, posicao).replace(".", ",")


def nova_figura(altura_cm: float):
    tamanho = (LARGURA_DA_PAGINA_CM / CENTIMETROS_POR_POLEGADA, altura_cm / CENTIMETROS_POR_POLEGADA)
    figura, eixo = plt.subplots(figsize=tamanho, layout="constrained")
    usar_virgula_decimal(eixo)
    return figura, eixo


def usar_virgula_decimal(eixo) -> None:
    eixo.xaxis.set_major_formatter(FormatadorComVirgula())
    eixo.yaxis.set_major_formatter(FormatadorComVirgula())


def salvar_figura(figura, nome_do_arquivo: str):
    PASTA_DE_FIGURAS.mkdir(exist_ok=True)
    caminho = PASTA_DE_FIGURAS / nome_do_arquivo
    figura.savefig(caminho, dpi=RESOLUCAO_DPI)
    plt.close(figura)
    return caminho


def numero_com_virgula(valor: float, casas_decimais: int = 1) -> str:
    return f"{valor:.{casas_decimais}f}".replace(".", ",").replace("-", "−")


def numero_com_sinal(valor: float, casas_decimais: int = 1) -> str:
    return f"{valor:+.{casas_decimais}f}".replace(".", ",").replace("-", "−")
