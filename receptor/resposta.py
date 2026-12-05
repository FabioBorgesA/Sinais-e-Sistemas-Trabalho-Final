"""Resposta em frequência de um filtro e verificação contra a máscara (serve para FIR e IIR)."""
from dataclasses import dataclass

import numpy as np
from scipy.signal import freqz, sosfreqz

from receptor.espectro import decibeis
from receptor.mascara import MascaraDoFiltro
from receptor.sinal import frequencia_digital_rad

PONTOS_DA_GRADE = 2**16  # passo de ~0,4 Hz até fs/2, bem menor que a transição de 150 Hz


@dataclass(frozen=True)
class RespostaEmFrequencia:
    frequencias_hz: np.ndarray
    valores: np.ndarray
    taxa_de_amostragem_hz: float

    @property
    def modulo_db(self) -> np.ndarray:
        return decibeis(np.abs(self.valores) ** 2)

    @property
    def fase_rad(self) -> np.ndarray:
        return np.unwrap(np.angle(self.valores))

    @property
    def atraso_de_grupo_amostras(self) -> np.ndarray:
        """tau_g(Omega) = -d theta / d Omega, calculado numericamente sobre a grade."""
        omega = frequencia_digital_rad(self.frequencias_hz, self.taxa_de_amostragem_hz)
        return -np.gradient(self.fase_rad, omega)

    def restrita_a(self, frequencia_maxima_hz: float) -> "RespostaEmFrequencia":
        ate_o_limite = self.frequencias_hz <= frequencia_maxima_hz
        return RespostaEmFrequencia(self.frequencias_hz[ate_o_limite], self.valores[ate_o_limite],
                                    self.taxa_de_amostragem_hz)


@dataclass(frozen=True)
class VerificacaoDaMascara:
    ondulacao_na_passagem_db: float
    atenuacao_na_rejeicao_db: float
    mascara: MascaraDoFiltro

    @property
    def atende_a_passagem(self) -> bool:
        return self.ondulacao_na_passagem_db <= self.mascara.ondulacao_maxima_db

    @property
    def atende_a_rejeicao(self) -> bool:
        return self.atenuacao_na_rejeicao_db >= self.mascara.atenuacao_minima_db

    @property
    def atende(self) -> bool:
        return self.atende_a_passagem and self.atende_a_rejeicao


def resposta_de_coeficientes(numerador: np.ndarray, denominador: np.ndarray,
                             taxa_de_amostragem_hz: float) -> RespostaEmFrequencia:
    frequencias_hz, valores = freqz(numerador, denominador, worN=PONTOS_DA_GRADE, fs=taxa_de_amostragem_hz)
    return RespostaEmFrequencia(frequencias_hz, valores, taxa_de_amostragem_hz)


def resposta_de_secoes(secoes_de_segunda_ordem: np.ndarray, taxa_de_amostragem_hz: float) -> RespostaEmFrequencia:
    frequencias_hz, valores = sosfreqz(secoes_de_segunda_ordem, worN=PONTOS_DA_GRADE, fs=taxa_de_amostragem_hz)
    return RespostaEmFrequencia(frequencias_hz, valores, taxa_de_amostragem_hz)


def verificar_mascara(resposta: RespostaEmFrequencia, mascara: MascaraDoFiltro) -> VerificacaoDaMascara:
    """Ondulação = variação pico a pico na passagem; atenuação = pior ganho na rejeição."""
    modulo_db = resposta.modulo_db
    na_passagem = modulo_db[resposta.frequencias_hz <= mascara.fim_da_passagem_hz]
    na_rejeicao = modulo_db[resposta.frequencias_hz >= mascara.inicio_da_rejeicao_hz]
    return VerificacaoDaMascara(
        ondulacao_na_passagem_db=float(na_passagem.max() - na_passagem.min()),
        atenuacao_na_rejeicao_db=float(-na_rejeicao.max()),
        mascara=mascara,
    )
