"""O main.py precisa executar todas as etapas; esquecer uma quebra o entregável (b)."""
from pathlib import Path

import main
from receptor.configuracao import RAIZ_DO_PROJETO


def test_main_executa_todos_os_scripts_de_etapa():
    scripts_de_etapa = {caminho.stem for caminho in Path(RAIZ_DO_PROJETO).glob("etapa*.py")}
    executados = {executar.__module__ for _, executar in main.ETAPAS}

    assert executados == scripts_de_etapa


def test_etapas_estao_em_ordem_numerica():
    numeros = [executar.__module__.split("_")[0] for _, executar in main.ETAPAS]

    assert numeros == sorted(numeros)
