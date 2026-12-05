import numpy as np
import pytest

from receptor.configuracao import caminho_dos_parametros
from receptor.espectro import estimar_espectro
from receptor.parametros import ler_parametros
from receptor.sinal import frequencia_digital_rad, transladar_para_banda_base
from receptor.translacao import distancia_entre_bordas_hz, prever_componentes


@pytest.fixture
def parametros_g07():
    return ler_parametros(caminho_dos_parametros("G07"))


def test_centros_previstos_para_o_g07(parametros_g07):
    centros = [componente.centro_hz for componente in prever_componentes(parametros_g07)]

    assert centros == [0, 1500, 3000, 4500, 11100, 12600, 14100, 15600, 17100]


def test_os_dois_vizinhos_caem_juntos_em_1500_hz(parametros_g07):
    em_1500 = next(c for c in prever_componentes(parametros_g07) if c.centro_hz == 1500)

    assert set(em_1500.portadoras_de_origem_hz) == {4800, 7800}
    assert not em_1500.e_termo_de_soma


def test_apenas_o_nosso_canal_fica_em_banda_base(parametros_g07):
    em_banda_base = [c for c in prever_componentes(parametros_g07) if c.e_o_nosso_canal_em_banda_base]

    assert len(em_banda_base) == 1
    assert em_banda_base[0].portadoras_de_origem_hz == (6300,)


def test_copia_do_nosso_canal_fica_em_2fc(parametros_g07):
    copias = [c for c in prever_componentes(parametros_g07) if c.e_a_copia_do_nosso_canal_em_2fc]

    assert [c.centro_hz for c in copias] == [12600]


def test_distancia_entre_bordas_e_150_hz(parametros_g07):
    assert distancia_entre_bordas_hz(parametros_g07) == pytest.approx(150)


def test_vizinho_transladado_aparece_na_frequencia_diferenca(parametros_g07):
    taxa = parametros_g07.taxa_de_amostragem_hz
    vizinho = np.cos(frequencia_digital_rad(7800, taxa) * np.arange(int(taxa)))

    espectro = estimar_espectro(transladar_para_banda_base(vizinho, parametros_g07), taxa)
    pico_hz = espectro.frequencias_hz[np.argmax(espectro.densidade[espectro.frequencias_hz < 5000])]

    assert pico_hz == pytest.approx(1500, abs=espectro.resolucao_hz)
