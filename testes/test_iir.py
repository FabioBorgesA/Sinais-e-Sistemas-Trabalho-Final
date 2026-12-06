import numpy as np

from receptor.iir import (
    ordens_minimas_por_familia,
    projetar_iir_eliptico,
    projetar_iir_eliptico_de_ordem,
)
from receptor.mascara import MASCARA_PROVISORIA
from receptor.resposta import resposta_de_secoes, verificar_mascara

TAXA_DE_AMOSTRAGEM_HZ = 48000.0


def test_projeto_eliptico_em_sos_atende_a_mascara():
    filtro = projetar_iir_eliptico(MASCARA_PROVISORIA, TAXA_DE_AMOSTRAGEM_HZ)
    resposta = resposta_de_secoes(filtro.secoes, TAXA_DE_AMOSTRAGEM_HZ)

    assert filtro.ordem == 6
    assert filtro.secoes.shape == (3, 6)
    assert verificar_mascara(resposta, MASCARA_PROVISORIA).atende


def test_filtro_iir_causal_preserva_o_comprimento_do_sinal():
    filtro = projetar_iir_eliptico(MASCARA_PROVISORIA, TAXA_DE_AMOSTRAGEM_HZ)
    impulso = np.zeros(1000)
    impulso[0] = 1.0

    filtrado = filtro.filtrar(impulso)

    assert len(filtrado) == len(impulso)
    assert filtrado[0] != 0


def test_ordem_reduzida_mantem_o_corte_nominal():
    nominal = projetar_iir_eliptico(MASCARA_PROVISORIA, TAXA_DE_AMOSTRAGEM_HZ)
    reduzido = projetar_iir_eliptico_de_ordem(nominal, nominal.ordem - 1)

    assert reduzido.ordem == nominal.ordem - 1
    assert reduzido.frequencia_de_corte_normalizada == nominal.frequencia_de_corte_normalizada


def test_comparacao_de_familias_retorna_ordens_inteiras():
    ordens = ordens_minimas_por_familia(MASCARA_PROVISORIA, TAXA_DE_AMOSTRAGEM_HZ)

    assert set(ordens) == {"butterworth", "chebyshev_1", "chebyshev_2", "eliptico"}
    assert all(isinstance(ordem, int) for ordem in ordens.values())
