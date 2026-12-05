"""Estimativa da densidade espectral de potência (método de Welch)."""
from dataclasses import dataclass

import numpy as np
from scipy.signal import welch

AMOSTRAS_POR_SEGMENTO = 8192  # resolução de ~6 Hz a 48 kHz, bem menor que a banda de guarda de 150 Hz
_MENOR_DENSIDADE_REPRESENTAVEL = np.finfo(float).tiny


@dataclass(frozen=True)
class Espectro:
    frequencias_hz: np.ndarray
    densidade: np.ndarray

    @property
    def densidade_db(self) -> np.ndarray:
        return decibeis(self.densidade)

    @property
    def resolucao_hz(self) -> float:
        return float(self.frequencias_hz[1] - self.frequencias_hz[0])

    def potencia_na_banda_db(self, centro_hz: float, meia_largura_hz: float) -> float:
        na_banda = np.abs(self.frequencias_hz - centro_hz) <= meia_largura_hz
        potencia = np.sum(self.densidade[na_banda]) * self.resolucao_hz
        return float(decibeis(potencia))


def estimar_espectro(sinal: np.ndarray, taxa_de_amostragem_hz: float) -> Espectro:
    frequencias_hz, densidade = welch(sinal, fs=taxa_de_amostragem_hz, nperseg=AMOSTRAS_POR_SEGMENTO)
    return Espectro(frequencias_hz, densidade)


def decibeis(potencia):
    return 10 * np.log10(np.maximum(potencia, _MENOR_DENSIDADE_REPRESENTAVEL))
