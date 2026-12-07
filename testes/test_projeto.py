"""Teste de ponta a ponta com os dados reais do grupo: o entregável principal precisa funcionar."""
from pathlib import Path

import numpy as np

from etapa6_estudo_de_ordem_iir import resumir_estudo
from etapa5_recepcao_iir import calibrar_atraso
from receptor.estudo_de_ordem import PontoDoEstudo
from receptor.projeto import carregar_dados_do_grupo, fir_adotado, iir_adotado
from receptor.recepcao import receber
from receptor.resposta import resposta_de_secoes

CODIGO_DE_VERIFICACAO_G07 = "BP3G-NBY9"


def test_resumo_iir_usa_razao_de_ordens_e_caminhos_portaveis():
    minimo = PontoDoEstudo(4, 30, 0.0, True, 6.2, 11.1, 0.5)
    falha = PontoDoEstudo(3, 23, 0.15, False, 1.1, 4.5, 0.5)
    adotado = PontoDoEstudo(6, 41, 0.0, True, 8.5, 45.0, 0.5)
    caminhos = (Path("iir_ber_ordem.png"), Path("iir_fator_q_por_ordem.png"))

    resumo = resumir_estudo([adotado, minimo, falha], minimo, falha, adotado, 48000, caminhos)

    assert resumo["margem_de_ordem"] == 1.5
    assert resumo["figuras"] == ["figuras/iir_ber_ordem.png", "figuras/iir_fator_q_por_ordem.png"]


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
    filtro_iir = iir_adotado(dados)
    filtrado = filtro_iir.filtrar(dados.em_banda_base)
    resposta = resposta_de_secoes(filtro_iir.secoes, dados.taxa_de_amostragem_hz)
    _, atrasos, fatores_q = calibrar_atraso(
        filtrado, resposta, bits_de_referencia, len(dados.sinal_recebido)
    )
    resultado = receber(filtrado, int(atrasos[np.argmax(fatores_q)]))

    assert resultado.todos_os_blocos_corretos
    np.testing.assert_array_equal(resultado.bits, bits_de_referencia)
