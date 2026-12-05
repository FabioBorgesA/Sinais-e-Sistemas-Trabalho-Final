import numpy as np
import pytest

from receptor.espectro import estimar_espectro
from receptor.parametros import ParametrosDoGrupo
from receptor.sinal import frequencia_digital_rad, transladar_para_banda_base

TAXA_DE_AMOSTRAGEM_HZ = 48000.0
DURACAO_EM_AMOSTRAS = 48000


def parametros_com_portadora(frequencia_hz: float, fase_rad: float) -> ParametrosDoGrupo:
    return ParametrosDoGrupo(
        taxa_de_amostragem_hz=TAXA_DE_AMOSTRAGEM_HZ,
        taxa_de_simbolos_hz=1000.0,
        fator_de_excesso_de_banda=0.35,
        portadoras_hz=(frequencia_hz,),
        portadora_do_grupo_hz=frequencia_hz,
        fase_da_portadora_rad=fase_rad,
    )


def cosseno(frequencia_hz: float, fase_rad: float, amplitude: float = 1.0) -> np.ndarray:
    omega = frequencia_digital_rad(frequencia_hz, TAXA_DE_AMOSTRAGEM_HZ)
    return amplitude * np.cos(omega * np.arange(DURACAO_EM_AMOSTRAS) + fase_rad)


def test_frequencia_digital_de_fs_sobre_4_e_pi_sobre_2():
    assert frequencia_digital_rad(12000, 48000) == pytest.approx(np.pi / 2)


def test_portadora_em_fase_vira_nivel_dc_unitario():
    parametros = parametros_com_portadora(6300.0, -2.632)
    portadora = cosseno(6300.0, -2.632)

    em_banda_base = transladar_para_banda_base(portadora, parametros)

    assert np.mean(em_banda_base) == pytest.approx(1.0, abs=1e-3)


def test_potencia_de_um_cosseno_e_metade_do_quadrado_da_amplitude():
    amplitude = 2.0
    espectro = estimar_espectro(cosseno(6300.0, 0.0, amplitude), TAXA_DE_AMOSTRAGEM_HZ)

    potencia_esperada_db = 10 * np.log10(amplitude**2 / 2)

    assert espectro.potencia_na_banda_db(6300.0, 675.0) == pytest.approx(potencia_esperada_db, abs=0.1)
