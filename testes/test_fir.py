import numpy as np
import pytest

from receptor.fir import (
    JANELAS_CLASSICAS, ErroNoProjetoFIR, FiltroFIR, menor_fir_kaiser_que_atende, projetar_fir_kaiser, proximo_impar,
)
from receptor.mascara import MascaraDoFiltro
from receptor.resposta import resposta_de_coeficientes, verificar_mascara

TAXA_DE_AMOSTRAGEM_HZ = 48000.0
SEM_DENOMINADOR = np.array([1.0])
MASCARA = MascaraDoFiltro(fim_da_passagem_hz=675, inicio_da_rejeicao_hz=825,
                          ondulacao_maxima_db=0.5, atenuacao_minima_db=45)


def test_atraso_e_multiplicacoes_de_um_fir_de_cinco_coeficientes():
    filtro = FiltroFIR(np.array([1.0, 2.0, 3.0, 2.0, 1.0]), beta_de_kaiser=0.0, frequencia_de_corte_hz=0.0)

    assert filtro.atraso_amostras == 2
    assert filtro.multiplicacoes_por_amostra == 3


def test_proximo_impar():
    assert proximo_impar(826) == 827
    assert proximo_impar(827) == 827


def test_projeto_tem_fase_linear():
    filtro = projetar_fir_kaiser(MASCARA, TAXA_DE_AMOSTRAGEM_HZ, numero_de_coeficientes=101)

    np.testing.assert_allclose(filtro.coeficientes, filtro.coeficientes[::-1])


def test_menor_fir_atende_a_mascara_dentro_do_limite_do_arquivo():
    filtro = menor_fir_kaiser_que_atende(MASCARA, TAXA_DE_AMOSTRAGEM_HZ, maximo_de_coeficientes=863)
    resposta = resposta_de_coeficientes(filtro.coeficientes, SEM_DENOMINADOR, TAXA_DE_AMOSTRAGEM_HZ)

    assert filtro.numero_de_coeficientes <= 863
    assert filtro.numero_de_coeficientes % 2 == 1
    assert verificar_mascara(resposta, MASCARA).atende


def test_limite_pequeno_demais_gera_erro():
    with pytest.raises(ErroNoProjetoFIR):
        menor_fir_kaiser_que_atende(MASCARA, TAXA_DE_AMOSTRAGEM_HZ, maximo_de_coeficientes=301)


def test_hamming_precisaria_de_mais_coeficientes_que_o_arquivo_permite():
    hamming = next(janela for janela in JANELAS_CLASSICAS if janela.nome == "Hamming")

    assert hamming.coeficientes_necessarios(150, TAXA_DE_AMOSTRAGEM_HZ) > 863


def test_filtrar_preserva_o_tamanho_do_sinal():
    filtro = projetar_fir_kaiser(MASCARA, TAXA_DE_AMOSTRAGEM_HZ, numero_de_coeficientes=101)
    sinal = np.ones(1000)

    assert len(filtro.filtrar(sinal)) == len(sinal)
