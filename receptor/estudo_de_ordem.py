"""Estudo de ordem: até onde o filtro pode encolher e ainda recuperar a mensagem (serve para FIR e IIR)."""
from dataclasses import dataclass

import numpy as np

from receptor.recepcao import fator_q, receber, taxa_de_erro_de_bit
from receptor.resposta import VerificacaoDaMascara


class ErroNoEstudoDeOrdem(ValueError):
    """Nenhum dos filtros testados recuperou os três blocos."""


@dataclass(frozen=True)
class PontoDoEstudo:
    tamanho: int  # N (coeficientes) no FIR, ordem no IIR
    atraso_amostras: float
    taxa_de_erro: float
    todos_os_crcs_ok: bool
    fator_q: float
    atenuacao_na_rejeicao_db: float
    ondulacao_na_passagem_db: float


def avaliar_ponto(tamanho: int, sinal_filtrado: np.ndarray, atraso_amostras: float,
                  bits_de_referencia: np.ndarray, verificacao: VerificacaoDaMascara) -> PontoDoEstudo:
    resultado = receber(sinal_filtrado, atraso_amostras)
    return PontoDoEstudo(
        tamanho=tamanho,
        atraso_amostras=atraso_amostras,
        taxa_de_erro=taxa_de_erro_de_bit(resultado.bits, bits_de_referencia),
        todos_os_crcs_ok=resultado.todos_os_blocos_corretos,
        fator_q=fator_q(resultado.amostras_de_decisao, bits_de_referencia),
        atenuacao_na_rejeicao_db=verificacao.atenuacao_na_rejeicao_db,
        ondulacao_na_passagem_db=verificacao.ondulacao_na_passagem_db,
    )


def menor_que_funciona(pontos: list[PontoDoEstudo]) -> PontoDoEstudo:
    """Menor tamanho a partir do qual todos os maiores também recuperam os três blocos.

    Exigir que todos os maiores funcionem evita escolher um acerto isolado abaixo da falha.
    """
    menor = None
    for ponto in sorted(pontos, key=lambda p: p.tamanho, reverse=True):
        if not ponto.todos_os_crcs_ok:
            break
        menor = ponto
    if menor is None:
        raise ErroNoEstudoDeOrdem("O maior filtro testado já falha: confira o projeto e o atraso.")
    return menor


def maior_que_falha(pontos: list[PontoDoEstudo]) -> PontoDoEstudo:
    """O primeiro tamanho, descendo, em que algum bloco falha (o ponto de falha)."""
    menor = menor_que_funciona(pontos)
    abaixo = [ponto for ponto in pontos if ponto.tamanho < menor.tamanho]
    return max(abaixo, key=lambda p: p.tamanho)
