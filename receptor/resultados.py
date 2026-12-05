"""Registro dos números do projeto em resultados.json, uma seção por etapa."""
import json
from pathlib import Path

from receptor.configuracao import ARQUIVO_DE_RESULTADOS


def ler_resultados(arquivo: Path = ARQUIVO_DE_RESULTADOS) -> dict:
    if not arquivo.exists():
        return {}
    return json.loads(arquivo.read_text(encoding="utf-8"))


def registrar_secao(secao: str, dados: dict, arquivo: Path = ARQUIVO_DE_RESULTADOS) -> None:
    """Grava uma seção preservando as demais (cada ramo escreve só a sua)."""
    resultados = ler_resultados(arquivo)
    resultados[secao] = dados
    arquivo.write_text(json.dumps(resultados, indent=2, ensure_ascii=False), encoding="utf-8")
