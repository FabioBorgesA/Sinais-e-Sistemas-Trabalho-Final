"""Ponte com o demodulador fornecido (que não pode ser alterado) e métricas de qualidade."""
from dataclasses import dataclass

import numpy as np

from demodulador import ATRASO_PULSO, N_SIMBOLOS, SPS, demodula


@dataclass(frozen=True)
class ResultadoDaRecepcao:
    textos: list[str]
    crc_ok: list[bool]
    bits: np.ndarray
    amostras_de_decisao: np.ndarray

    @property
    def todos_os_blocos_corretos(self) -> bool:
        return all(self.crc_ok)

    @property
    def mensagem(self) -> str:
        return self.textos[0]


def receber(sinal_filtrado: np.ndarray, atraso: float) -> ResultadoDaRecepcao:
    textos, crc_ok, bits = demodula(sinal_filtrado, atraso, verbose=False)
    return ResultadoDaRecepcao(textos, crc_ok, bits, amostras_de_decisao(sinal_filtrado, atraso))


def instantes_de_decisao(atraso: float) -> np.ndarray:
    """Os mesmos índices que o demodulador amostra (centro de cada símbolo)."""
    primeiro_instante = ATRASO_PULSO + int(round(atraso))
    return primeiro_instante + SPS * np.arange(N_SIMBOLOS)


def amostras_de_decisao(sinal_filtrado: np.ndarray, atraso: float) -> np.ndarray:
    return np.asarray(sinal_filtrado)[instantes_de_decisao(atraso)]


def maior_atraso_suportado(comprimento_do_sinal: int) -> int:
    """Maior atraso cuja última amostra de decisão ainda cabe no sinal."""
    ultimo_instante_sem_atraso = int(instantes_de_decisao(0)[-1])
    return comprimento_do_sinal - 1 - ultimo_instante_sem_atraso


def maior_fir_suportado(comprimento_do_sinal: int) -> int:
    """FIR de fase linear com N coeficientes atrasa (N - 1)/2 amostras."""
    return 2 * maior_atraso_suportado(comprimento_do_sinal) + 1


def taxa_de_erro_de_bit(bits: np.ndarray, bits_de_referencia: np.ndarray) -> float:
    return float(np.mean(np.asarray(bits) != np.asarray(bits_de_referencia)))


def distancias_ao_limiar(amostras: np.ndarray, bits_de_referencia: np.ndarray) -> np.ndarray:
    """Amostra multiplicada pelo símbolo certo: positiva quando a decisão acerta."""
    simbolos_de_referencia = 2.0 * np.asarray(bits_de_referencia) - 1.0
    return np.asarray(amostras) * simbolos_de_referencia


def fator_q(amostras: np.ndarray, bits_de_referencia: np.ndarray) -> float:
    """Média sobre desvio padrão das distâncias ao limiar (quanto maior, menor a BER).

    Usa todas as amostras, então é estável o bastante para escolher o atraso.
    """
    distancias = distancias_ao_limiar(amostras, bits_de_referencia)
    return float(np.mean(distancias) / np.std(distancias))


def fator_q_por_atraso(sinal_filtrado: np.ndarray, atrasos: np.ndarray,
                       bits_de_referencia: np.ndarray) -> np.ndarray:
    return np.array([fator_q(amostras_de_decisao(sinal_filtrado, atraso), bits_de_referencia)
                     for atraso in atrasos])


def trechos_do_olho(sinal_filtrado: np.ndarray, atraso: float) -> np.ndarray:
    """Um trecho de dois símbolos centrado em cada instante de decisão (para o diagrama de olho)."""
    centros = instantes_de_decisao(atraso)
    deslocamentos = np.arange(-SPS, SPS + 1)
    cabem = (centros - SPS >= 0) & (centros + SPS < len(sinal_filtrado))
    return np.asarray(sinal_filtrado)[centros[cabem, None] + deslocamentos[None, :]]


def abertura_do_olho(amostras: np.ndarray, bits_de_referencia: np.ndarray) -> float:
    """Pior amostra do lado certo do limiar, relativa à amplitude média.

    1 indica olho perfeito; perto de 0, à beira do erro; negativo, há bit errado.
    """
    return float(np.min(distancias_ao_limiar(amostras, bits_de_referencia)) / np.mean(np.abs(amostras)))
