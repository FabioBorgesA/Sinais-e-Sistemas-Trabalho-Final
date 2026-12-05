import pytest

from receptor.estudo_de_ordem import ErroNoEstudoDeOrdem, PontoDoEstudo, maior_que_falha, menor_que_funciona


def ponto(tamanho: int, funciona: bool) -> PontoDoEstudo:
    return PontoDoEstudo(tamanho=tamanho, atraso_amostras=0, taxa_de_erro=0.0 if funciona else 0.1,
                         todos_os_crcs_ok=funciona, fator_q=1.0, atenuacao_na_rejeicao_db=0.0,
                         ondulacao_na_passagem_db=0.0)


def test_minimo_e_o_menor_de_uma_sequencia_continua_que_funciona():
    pontos = [ponto(5, False), ponto(7, True), ponto(9, False), ponto(11, True), ponto(13, True)]

    assert menor_que_funciona(pontos).tamanho == 11


def test_ponto_de_falha_e_o_primeiro_abaixo_do_minimo():
    pontos = [ponto(5, False), ponto(7, True), ponto(9, False), ponto(11, True), ponto(13, True)]

    assert maior_que_falha(pontos).tamanho == 9


def test_erro_quando_nem_o_maior_funciona():
    with pytest.raises(ErroNoEstudoDeOrdem):
        menor_que_funciona([ponto(5, True), ponto(7, False)])
