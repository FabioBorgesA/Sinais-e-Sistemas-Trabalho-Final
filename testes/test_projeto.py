"""Teste de ponta a ponta com os dados reais do grupo: o entregável principal precisa funcionar."""
import numpy as np

from filtro_iir import calibrar_atraso
from receptor.projeto import carregar_dados_do_grupo, fir_adotado
from receptor.recepcao import receber
from receptor.iir import projetar_iir_eliptico
from receptor.mascara import MASCARA_PROVISORIA
from receptor.resposta import resposta_de_secoes

CODIGO_DE_VERIFICACAO_G07 = "BP3G-NBY9"


def test_fir_adotado_cabe_no_arquivo():
    dados = carregar_dados_do_grupo()

    assert fir_adotado(dados).numero_de_coeficientes <= dados.maximo_de_coeficientes_fir


def test_recupera_a_mensagem_com_os_tres_crcs_corretos():
    dados = carregar_dados_do_grupo()
    filtro = fir_adotado(dados)

    resultado = receber(filtro.filtrar(dados.em_banda_base), filtro.atraso_amostras)

    assert resultado.todos_os_blocos_corretos
    assert CODIGO_DE_VERIFICACAO_G07 in resultado.mensagem


def test_iir_adotado_recupera_os_tres_blocos_iguais_ao_fir():
    dados = carregar_dados_do_grupo()
    filtro_fir = fir_adotado(dados)
    bits_de_referencia = receber(
        filtro_fir.filtrar(dados.em_banda_base), filtro_fir.atraso_amostras
    ).bits
    filtro_iir = projetar_iir_eliptico(MASCARA_PROVISORIA, dados.taxa_de_amostragem_hz)
    filtrado = filtro_iir.filtrar(dados.em_banda_base)
    resposta = resposta_de_secoes(filtro_iir.secoes, dados.taxa_de_amostragem_hz)
    _, atrasos, fatores_q = calibrar_atraso(
        filtrado, resposta, bits_de_referencia, len(dados.sinal_recebido)
    )
    resultado = receber(filtrado, int(atrasos[np.argmax(fatores_q)]))

    assert resultado.todos_os_blocos_corretos
    np.testing.assert_array_equal(resultado.bits, bits_de_referencia)
