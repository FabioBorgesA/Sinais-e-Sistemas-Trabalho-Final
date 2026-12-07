import numpy as np

from receptor.calibracao_de_atraso import RAIO_DA_BUSCA_DE_ATRASO, CalibracaoDoAtraso, atrasos_a_testar


def test_busca_nao_testa_atraso_negativo():
    atrasos = atrasos_a_testar(atraso_central=5, maior_atraso=431)

    assert atrasos[0] == 0
    assert atrasos[-1] == 5 + RAIO_DA_BUSCA_DE_ATRASO


def test_busca_nao_passa_do_maior_atraso_aceito():
    assert atrasos_a_testar(atraso_central=420, maior_atraso=431)[-1] == 431


def test_melhor_atraso_e_o_de_maior_fator_q():
    calibracao = CalibracaoDoAtraso(40.9, np.array([39, 40, 41, 42]), np.array([7.9, 8.4, 8.5, 8.0]))

    assert calibracao.melhor_atraso == 41
