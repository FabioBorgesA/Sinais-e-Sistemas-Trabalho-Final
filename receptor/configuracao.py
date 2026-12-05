"""Onde ficam os arquivos do projeto e qual grupo está sendo processado."""
from pathlib import Path

GRUPO = "G07"

RAIZ_DO_PROJETO = Path(__file__).resolve().parent.parent
PASTA_DE_DADOS = RAIZ_DO_PROJETO / "dados"
PASTA_DE_FIGURAS = RAIZ_DO_PROJETO / "figuras"
ARQUIVO_DE_RESULTADOS = RAIZ_DO_PROJETO / "resultados.json"
ARQUIVO_DOS_BITS_DE_REFERENCIA = RAIZ_DO_PROJETO / "bits_de_referencia.npy"
ARQUIVO_DO_TEXTO_DECODIFICADO = RAIZ_DO_PROJETO / "texto_decodificado.txt"


def caminho_do_sinal(grupo: str = GRUPO) -> Path:
    return PASTA_DE_DADOS / f"canal_{grupo}.csv"


def caminho_dos_parametros(grupo: str = GRUPO) -> Path:
    return PASTA_DE_DADOS / f"parametros_{grupo}.txt"
