import numpy as np
import pytest

from demodulador import ATRASO_PULSO, N_SIMBOLOS, SPS
from receptor.recepcao import (
    abertura_do_olho,
    fator_q,
    trechos_do_olho,
    instantes_de_decisao,
    maior_atraso_suportado,
    maior_fir_suportado,
    taxa_de_erro_de_bit,
)

COMPRIMENTO_DO_SINAL_G07 = 76800


def test_primeira_decisao_considera_o_atraso_do_pulso_e_do_filtro():
    instantes = instantes_de_decisao(atraso=10)

    assert instantes[0] == ATRASO_PULSO + 10
    assert np.all(np.diff(instantes) == SPS)
    assert len(instantes) == N_SIMBOLOS


def test_limites_do_arquivo_g07():
    assert maior_atraso_suportado(COMPRIMENTO_DO_SINAL_G07) == 431
    assert maior_fir_suportado(COMPRIMENTO_DO_SINAL_G07) == 863


def test_taxa_de_erro_conta_bits_diferentes():
    referencia = np.array([1, 0, 1, 1])
    recebidos = np.array([1, 1, 1, 0])

    assert taxa_de_erro_de_bit(recebidos, referencia) == pytest.approx(0.5)


def test_olho_perfeito_tem_abertura_unitaria():
    bits = np.array([1, 0, 0, 1])
    amostras = np.array([0.9, -0.9, -0.9, 0.9])

    assert abertura_do_olho(amostras, bits) == pytest.approx(1.0)


def test_bit_errado_deixa_abertura_negativa():
    bits = np.array([1, 0, 0, 1])
    amostras = np.array([0.9, 0.1, -0.9, 0.9])

    assert abertura_do_olho(amostras, bits) < 0


def test_fator_q_e_o_inverso_do_ruido_relativo():
    gerador = np.random.default_rng(0)
    bits = gerador.integers(0, 2, 20000)
    desvio = 0.1
    amostras = (2.0 * bits - 1.0) + desvio * gerador.standard_normal(bits.size)

    assert fator_q(amostras, bits) == pytest.approx(1 / desvio, rel=0.05)


def test_trechos_do_olho_tem_dois_simbolos_centrados_na_decisao():
    sinal = np.arange(ATRASO_PULSO + SPS * N_SIMBOLOS + SPS, dtype=float)

    trechos = trechos_do_olho(sinal, atraso=0)

    assert trechos.shape[1] == 2 * SPS + 1
    assert trechos[0, SPS] == ATRASO_PULSO
