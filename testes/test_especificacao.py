import pytest

from receptor.especificacao import (
    ErroNaEspecificacao, atenuacao_maxima_de_kaiser_db, escolher_atenuacao_db, especificar_mascara,
    relacao_necessaria_para_o_bpsk_db,
)
from receptor.espectro import estimar_espectro
from receptor.mascara import MASCARA
from receptor.projeto import carregar_dados_do_grupo


def test_bpsk_precisa_de_cerca_de_10_5_db_para_ber_de_um_por_milhao():
    assert relacao_necessaria_para_o_bpsk_db(1e-6) == pytest.approx(10.53, abs=0.01)


def test_kaiser_com_863_coeficientes_e_transicao_de_150_hz_chega_a_46_7_db():
    assert atenuacao_maxima_de_kaiser_db(863, 150, 48000) == pytest.approx(46.7, abs=0.1)


def test_escolhe_o_maior_multiplo_de_5_db_viavel():
    assert escolher_atenuacao_db(minima_db=30.7, maxima_db=46.7) == 45


def test_erro_quando_o_minimo_nao_cabe_no_arquivo():
    with pytest.raises(ErroNaEspecificacao):
        escolher_atenuacao_db(minima_db=42.0, maxima_db=44.0)


def test_mascara_usada_pelos_filtros_e_a_deduzida_dos_dados():
    dados = carregar_dados_do_grupo()
    espectro = estimar_espectro(dados.em_banda_base, dados.taxa_de_amostragem_hz)

    especificacao = especificar_mascara(dados.parametros, espectro, dados.maximo_de_coeficientes_fir)

    assert especificacao.mascara == MASCARA
