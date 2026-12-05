import pytest

from receptor.configuracao import caminho_dos_parametros
from receptor.parametros import ErroNosParametros, interpretar_parametros, ler_parametros

TEXTO_DE_EXEMPLO = """Projeto Final TI0116 -- parametros do grupo G99
Taxa de amostragem fs = 48000 Hz
Taxa de simbolos Rs = 1000 simbolos/s (BPSK, cosseno levantado, beta = 0.35)
Portadoras (Hz): 3000, 4500, 6000
SEU CANAL: canal 3, portadora fc = 6000 Hz
Fase da sua portadora: phi = 1.25 rad
"""


def test_interpreta_todos_os_campos():
    parametros = interpretar_parametros(TEXTO_DE_EXEMPLO)

    assert parametros.taxa_de_amostragem_hz == 48000
    assert parametros.taxa_de_simbolos_hz == 1000
    assert parametros.fator_de_excesso_de_banda == 0.35
    assert parametros.portadoras_hz == (3000, 4500, 6000)
    assert parametros.portadora_do_grupo_hz == 6000
    assert parametros.fase_da_portadora_rad == 1.25


def test_meia_largura_de_banda_e_675_hz():
    parametros = interpretar_parametros(TEXTO_DE_EXEMPLO)

    assert parametros.meia_largura_de_banda_hz == pytest.approx(675)


def test_campo_ausente_gera_erro_explicito():
    texto_sem_fase = TEXTO_DE_EXEMPLO.replace("phi = 1.25 rad", "")

    with pytest.raises(ErroNosParametros):
        interpretar_parametros(texto_sem_fase)


def test_le_o_arquivo_do_grupo_g07():
    parametros = ler_parametros(caminho_dos_parametros("G07"))

    assert parametros.portadoras_hz == (4800, 6300, 7800, 9300, 10800)
    assert parametros.portadora_do_grupo_hz == 6300
    assert parametros.fase_da_portadora_rad == pytest.approx(-2.632)
