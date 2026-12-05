"""Projeto do FIR de fase linear pelo método do janelamento (janela de Kaiser)."""
import math
from dataclasses import dataclass

import numpy as np
from scipy.signal import firwin, kaiser_beta, kaiserord, lfilter

from receptor.mascara import MascaraDoFiltro
from receptor.resposta import resposta_de_coeficientes, verificar_mascara


class ErroNoProjetoFIR(ValueError):
    """Nenhum FIR dentro do limite de coeficientes atende à máscara."""


@dataclass(frozen=True)
class FiltroFIR:
    coeficientes: np.ndarray
    beta_de_kaiser: float
    frequencia_de_corte_hz: float

    def filtrar(self, sinal: np.ndarray) -> np.ndarray:
        """Filtragem causal, uma única vez, com saída do mesmo tamanho da entrada."""
        return lfilter(self.coeficientes, 1.0, sinal)

    @property
    def numero_de_coeficientes(self) -> int:
        return len(self.coeficientes)

    @property
    def atraso_amostras(self) -> int:
        """Fase linear: todas as frequências atrasam (N - 1)/2 amostras."""
        return (self.numero_de_coeficientes - 1) // 2

    @property
    def multiplicacoes_por_amostra(self) -> int:
        """Coeficientes simétricos permitem somar os pares antes de multiplicar."""
        return (self.numero_de_coeficientes + 1) // 2


@dataclass(frozen=True)
class JanelaClassica:
    """Valores aproximados de Oppenheim & Schafer (Tabela 7.2)."""
    nome: str
    atenuacao_db: float
    fator_da_transicao: float  # largura da transição ~ fator * pi / (N - 1)

    def coeficientes_necessarios(self, largura_da_transicao_hz: float, taxa_de_amostragem_hz: float) -> int:
        transicao_rad = 2 * math.pi * largura_da_transicao_hz / taxa_de_amostragem_hz
        return math.ceil(self.fator_da_transicao * math.pi / transicao_rad) + 1


JANELAS_CLASSICAS = (
    JanelaClassica("Retangular", atenuacao_db=21, fator_da_transicao=1.8),
    JanelaClassica("Hann", atenuacao_db=44, fator_da_transicao=6.2),
    JanelaClassica("Hamming", atenuacao_db=53, fator_da_transicao=6.6),
    JanelaClassica("Blackman", atenuacao_db=74, fator_da_transicao=11.0),
)


def frequencia_de_corte_hz(mascara: MascaraDoFiltro) -> float:
    """Meio da transição: a janela espalha o erro igualmente para os dois lados."""
    return (mascara.fim_da_passagem_hz + mascara.inicio_da_rejeicao_hz) / 2


def estimativa_de_kaiser(mascara: MascaraDoFiltro, taxa_de_amostragem_hz: float) -> int:
    largura_normalizada = mascara.largura_da_transicao_hz / (taxa_de_amostragem_hz / 2)
    numero_de_coeficientes, _ = kaiserord(mascara.atenuacao_minima_db, largura_normalizada)
    return proximo_impar(numero_de_coeficientes)


def projetar_fir_kaiser(mascara: MascaraDoFiltro, taxa_de_amostragem_hz: float,
                        numero_de_coeficientes: int) -> FiltroFIR:
    beta = kaiser_beta(mascara.atenuacao_minima_db)
    corte_hz = frequencia_de_corte_hz(mascara)
    coeficientes = firwin(numero_de_coeficientes, corte_hz, window=("kaiser", beta), fs=taxa_de_amostragem_hz)
    return FiltroFIR(coeficientes, beta, corte_hz)


def menor_fir_kaiser_que_atende(mascara: MascaraDoFiltro, taxa_de_amostragem_hz: float,
                                maximo_de_coeficientes: int) -> FiltroFIR:
    """Parte da estimativa de Kaiser e cresce N (só ímpares) até a máscara ser atendida."""
    for numero_de_coeficientes in range(estimativa_de_kaiser(mascara, taxa_de_amostragem_hz),
                                        maximo_de_coeficientes + 1, 2):
        filtro = projetar_fir_kaiser(mascara, taxa_de_amostragem_hz, numero_de_coeficientes)
        resposta = resposta_de_coeficientes(filtro.coeficientes, np.array([1.0]), taxa_de_amostragem_hz)
        if verificar_mascara(resposta, mascara).atende:
            return filtro
    raise ErroNoProjetoFIR(f"Nenhum FIR de Kaiser com N <= {maximo_de_coeficientes} atende à máscara.")


def proximo_impar(numero: int) -> int:
    return numero if numero % 2 == 1 else numero + 1
