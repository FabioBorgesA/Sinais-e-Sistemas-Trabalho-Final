"""Projeto e aplicação do filtro IIR elíptico em seções de segunda ordem."""
from dataclasses import dataclass

import numpy as np
from scipy.signal import (
    buttord,
    cheb1ord,
    cheb2ord,
    ellip,
    ellipord,
    sosfilt,
)

from receptor.mascara import MascaraDoFiltro


@dataclass(frozen=True)
class FiltroIIR:
    secoes: np.ndarray
    ordem: int
    frequencia_de_corte_normalizada: float
    ondulacao_maxima_db: float
    atenuacao_minima_db: float

    def filtrar(self, sinal: np.ndarray) -> np.ndarray:
        """Filtragem causal, uma única vez, mantendo o comprimento do sinal."""
        return np.asarray(sosfilt(self.secoes, sinal))

    @property
    def multiplicacoes_por_amostra(self) -> int:
        """Multiplicações não triviais por amostra em seções biquad."""
        return int(np.count_nonzero(self.secoes) - len(self.secoes))


def ordens_minimas_por_familia(mascara: MascaraDoFiltro, taxa_de_amostragem_hz: float) -> dict[str, int]:
    frequencia_de_nyquist = taxa_de_amostragem_hz / 2
    passagem = mascara.fim_da_passagem_hz / frequencia_de_nyquist
    rejeicao = mascara.inicio_da_rejeicao_hz / frequencia_de_nyquist
    ondulacao = mascara.ondulacao_maxima_db
    atenuacao = mascara.atenuacao_minima_db

    return {
        "butterworth": int(buttord(passagem, rejeicao, ondulacao, atenuacao)[0]),
        "chebyshev_1": int(cheb1ord(passagem, rejeicao, ondulacao, atenuacao)[0]),
        "chebyshev_2": int(cheb2ord(passagem, rejeicao, ondulacao, atenuacao)[0]),
        "eliptico": int(ellipord(passagem, rejeicao, ondulacao, atenuacao)[0]),
    }


def projetar_iir_eliptico(mascara: MascaraDoFiltro, taxa_de_amostragem_hz: float) -> FiltroIIR:
    passagem, rejeicao = _bordas_normalizadas(mascara, taxa_de_amostragem_hz)
    ordem, frequencia_de_corte = ellipord(
        passagem,
        rejeicao,
        mascara.ondulacao_maxima_db,
        mascara.atenuacao_minima_db,
    )
    return _criar_filtro_eliptico(
        int(ordem),
        float(frequencia_de_corte),
        mascara.ondulacao_maxima_db,
        mascara.atenuacao_minima_db,
    )


def projetar_iir_eliptico_de_ordem(filtro: FiltroIIR, ordem: int) -> FiltroIIR:
    """Reduz a ordem mantendo as especificações e o corte do projeto nominal."""
    if not 1 <= ordem <= filtro.ordem:
        raise ValueError(f"A ordem deve estar entre 1 e {filtro.ordem}.")
    return _criar_filtro_eliptico(
        ordem,
        filtro.frequencia_de_corte_normalizada,
        filtro.ondulacao_maxima_db,
        filtro.atenuacao_minima_db,
    )


def _bordas_normalizadas(mascara: MascaraDoFiltro, taxa_de_amostragem_hz: float) -> tuple[float, float]:
    frequencia_de_nyquist = taxa_de_amostragem_hz / 2
    return (
        mascara.fim_da_passagem_hz / frequencia_de_nyquist,
        mascara.inicio_da_rejeicao_hz / frequencia_de_nyquist,
    )


def _criar_filtro_eliptico(
    ordem: int,
    frequencia_de_corte_normalizada: float,
    ondulacao_maxima_db: float,
    atenuacao_minima_db: float,
) -> FiltroIIR:
    secoes = np.asarray(
        ellip(
            ordem,
            ondulacao_maxima_db,
            atenuacao_minima_db,
            frequencia_de_corte_normalizada,
            btype="low",
            output="sos",
        ),
        dtype=float,
    )
    return FiltroIIR(
        secoes=secoes,
        ordem=ordem,
        frequencia_de_corte_normalizada=frequencia_de_corte_normalizada,
        ondulacao_maxima_db=ondulacao_maxima_db,
        atenuacao_minima_db=atenuacao_minima_db,
    )
