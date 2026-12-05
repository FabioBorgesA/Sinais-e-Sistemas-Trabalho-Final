import numpy as np
import pytest

from receptor.mascara import MascaraDoFiltro
from receptor.resposta import resposta_de_coeficientes, resposta_de_secoes, verificar_mascara

TAXA_DE_AMOSTRAGEM_HZ = 48000.0
SEM_DENOMINADOR = np.array([1.0])
MASCARA = MascaraDoFiltro(fim_da_passagem_hz=675, inicio_da_rejeicao_hz=825,
                          ondulacao_maxima_db=0.5, atenuacao_minima_db=45)


def test_atraso_puro_de_tres_amostras_tem_atraso_de_grupo_tres():
    resposta = resposta_de_coeficientes(np.array([0, 0, 0, 1.0]), SEM_DENOMINADOR, TAXA_DE_AMOSTRAGEM_HZ)

    np.testing.assert_allclose(resposta.atraso_de_grupo_amostras, 3.0, atol=1e-6)


def test_passa_tudo_atende_a_passagem_mas_nao_a_rejeicao():
    resposta = resposta_de_coeficientes(np.array([1.0]), SEM_DENOMINADOR, TAXA_DE_AMOSTRAGEM_HZ)
    verificacao = verificar_mascara(resposta, MASCARA)

    assert verificacao.atende_a_passagem
    assert not verificacao.atende_a_rejeicao
    assert verificacao.atenuacao_na_rejeicao_db == pytest.approx(0.0)


def test_secoes_e_coeficientes_dao_a_mesma_resposta():
    secao_de_segunda_ordem = np.array([[0.2, 0.4, 0.2, 1.0, -0.3, 0.1]])
    por_secoes = resposta_de_secoes(secao_de_segunda_ordem, TAXA_DE_AMOSTRAGEM_HZ)
    por_coeficientes = resposta_de_coeficientes(secao_de_segunda_ordem[0, :3], secao_de_segunda_ordem[0, 3:],
                                                TAXA_DE_AMOSTRAGEM_HZ)

    np.testing.assert_allclose(por_secoes.valores, por_coeficientes.valores)
