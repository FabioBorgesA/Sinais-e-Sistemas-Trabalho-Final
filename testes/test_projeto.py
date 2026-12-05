"""Teste de ponta a ponta com os dados reais do grupo: o entregável principal precisa funcionar."""
from receptor.projeto import carregar_dados_do_grupo, fir_adotado
from receptor.recepcao import receber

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
