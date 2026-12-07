"""Escolha do atraso informado ao demodulador quando o atraso de grupo não é constante (IIR).

Parte do atraso de grupo médio na faixa onde está a maior parte da energia do pulso e
procura, na vizinhança, o atraso que dá o maior fator Q nas amostras de decisão.
"""
from dataclasses import dataclass

import numpy as np

from receptor.recepcao import fator_q_por_atraso, maior_atraso_suportado
from receptor.resposta import RespostaEmFrequencia

FAIXA_UTIL_DO_ATRASO_HZ = 300
RAIO_DA_BUSCA_DE_ATRASO = 24


@dataclass(frozen=True)
class CalibracaoDoAtraso:
    atraso_de_grupo_medio: float
    atrasos_testados: np.ndarray
    fatores_q: np.ndarray

    @property
    def melhor_atraso(self) -> int:
        return int(self.atrasos_testados[np.argmax(self.fatores_q)])


def calibrar_atraso(
    sinal_filtrado: np.ndarray,
    resposta: RespostaEmFrequencia,
    bits_de_referencia: np.ndarray,
    comprimento_do_sinal: int,
) -> CalibracaoDoAtraso:
    atraso_medio = atraso_de_grupo_medio(resposta, FAIXA_UTIL_DO_ATRASO_HZ)
    atrasos = atrasos_a_testar(round(atraso_medio), maior_atraso_suportado(comprimento_do_sinal))
    fatores_q = fator_q_por_atraso(sinal_filtrado, atrasos, bits_de_referencia)
    return CalibracaoDoAtraso(atraso_medio, atrasos, fatores_q)


def atraso_de_grupo_medio(resposta: RespostaEmFrequencia, frequencia_maxima_hz: float) -> float:
    ate_o_limite = resposta.frequencias_hz <= frequencia_maxima_hz
    return float(np.mean(resposta.atraso_de_grupo_amostras[ate_o_limite]))


def atrasos_a_testar(atraso_central: int, maior_atraso: int) -> np.ndarray:
    """Vizinhança do centro, sem atraso negativo nem maior que o demodulador aceita."""
    inicio = max(0, atraso_central - RAIO_DA_BUSCA_DE_ATRASO)
    fim = min(maior_atraso, atraso_central + RAIO_DA_BUSCA_DE_ATRASO)
    return np.arange(inicio, fim + 1)
