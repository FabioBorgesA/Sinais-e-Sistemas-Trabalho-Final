"""Etapa 3: dedução da máscara do filtro a partir dos dados do grupo.

Cada valor vem de uma conta, não de uma escolha solta:
- passagem até a borda do nosso canal, (1 + beta) Rs / 2;
- rejeição a partir da borda do vizinho transladado, espaçamento - meia banda;
- atenuação entre o mínimo necessário (interferência + relação exigida pelo BPSK)
  e o máximo que um FIR de Kaiser alcança dentro do limite de coeficientes do arquivo.
"""
import math
from dataclasses import dataclass

from scipy.special import erfcinv

from receptor.espectro import Espectro
from receptor.mascara import MascaraDoFiltro
from receptor.parametros import ParametrosDoGrupo

TAXA_DE_ERRO_ALVO = 1e-6  # valor usual de projeto em comunicações digitais
ONDULACAO_MAXIMA_DB = 0.5  # pico a pico: variação de amplitude de cerca de 6 % no pulso
PASSO_DE_ARREDONDAMENTO_DB = 5.0
CONSTANTE_DE_KAISER = 2.285  # A = 2,285 * transição (rad) * (N - 1) + 8
TERMO_INDEPENDENTE_DE_KAISER_DB = 8.0


class ErroNaEspecificacao(ValueError):
    """O mínimo de atenuação necessário é maior que o máximo viável no arquivo."""


@dataclass(frozen=True)
class EspecificacaoDaMascara:
    fim_da_passagem_hz: float
    inicio_da_rejeicao_hz: float
    ondulacao_maxima_db: float
    interferencia_acima_do_nosso_db: float
    relacao_necessaria_db: float
    atenuacao_maxima_viavel_db: float
    atenuacao_escolhida_db: float

    @property
    def atenuacao_minima_necessaria_db(self) -> float:
        return self.interferencia_acima_do_nosso_db + self.relacao_necessaria_db

    @property
    def folga_sobre_o_minimo_db(self) -> float:
        return self.atenuacao_escolhida_db - self.atenuacao_minima_necessaria_db

    @property
    def relacao_sinal_interferencia_apos_filtro_db(self) -> float:
        return self.atenuacao_escolhida_db - self.interferencia_acima_do_nosso_db

    @property
    def variacao_de_amplitude_na_passagem(self) -> float:
        """Razão entre o maior e o menor ganho de amplitude permitido na passagem, menos 1."""
        return 10 ** (self.ondulacao_maxima_db / 20) - 1

    @property
    def mascara(self) -> MascaraDoFiltro:
        return MascaraDoFiltro(
            fim_da_passagem_hz=self.fim_da_passagem_hz,
            inicio_da_rejeicao_hz=self.inicio_da_rejeicao_hz,
            ondulacao_maxima_db=self.ondulacao_maxima_db,
            atenuacao_minima_db=self.atenuacao_escolhida_db,
        )


def especificar_mascara(parametros: ParametrosDoGrupo, espectro_em_banda_base: Espectro,
                        maximo_de_coeficientes: int) -> EspecificacaoDaMascara:
    fim_da_passagem_hz = parametros.meia_largura_de_banda_hz
    inicio_da_rejeicao_hz = parametros.espacamento_entre_portadoras_hz - parametros.meia_largura_de_banda_hz
    interferencia_db = interferencia_mais_proxima_db(espectro_em_banda_base, parametros)
    necessaria_db = interferencia_db + relacao_necessaria_para_o_bpsk_db(TAXA_DE_ERRO_ALVO)
    maxima_db = atenuacao_maxima_de_kaiser_db(maximo_de_coeficientes, inicio_da_rejeicao_hz - fim_da_passagem_hz,
                                              parametros.taxa_de_amostragem_hz)
    return EspecificacaoDaMascara(
        fim_da_passagem_hz=fim_da_passagem_hz,
        inicio_da_rejeicao_hz=inicio_da_rejeicao_hz,
        ondulacao_maxima_db=ONDULACAO_MAXIMA_DB,
        interferencia_acima_do_nosso_db=interferencia_db,
        relacao_necessaria_db=relacao_necessaria_para_o_bpsk_db(TAXA_DE_ERRO_ALVO),
        atenuacao_maxima_viavel_db=maxima_db,
        atenuacao_escolhida_db=escolher_atenuacao_db(necessaria_db, maxima_db),
    )


def interferencia_mais_proxima_db(espectro_em_banda_base: Espectro, parametros: ParametrosDoGrupo) -> float:
    """Potência que caiu sobre o vizinho transladado (já somando os dois lados), relativa ao nosso canal."""
    meia_largura_hz = parametros.meia_largura_de_banda_hz
    nosso_db = espectro_em_banda_base.potencia_na_banda_db(0.0, meia_largura_hz)
    vizinhos_db = espectro_em_banda_base.potencia_na_banda_db(parametros.espacamento_entre_portadoras_hz,
                                                              meia_largura_hz)
    return vizinhos_db - nosso_db


def relacao_necessaria_para_o_bpsk_db(taxa_de_erro_alvo: float) -> float:
    """Relação sinal-perturbação que dá a BER alvo no BPSK: BER = Q(sqrt(2 x)), x = erfcinv(2 BER)^2.

    Trata a interferência que sobra após o filtro como se fosse ruído, uma aproximação de projeto.
    """
    return 10 * math.log10(erfcinv(2 * taxa_de_erro_alvo) ** 2)


def atenuacao_maxima_de_kaiser_db(numero_de_coeficientes: int, largura_da_transicao_hz: float,
                                  taxa_de_amostragem_hz: float) -> float:
    """Fórmula de Kaiser invertida: atenuação alcançável com N coeficientes e a transição dada."""
    transicao_rad = 2 * math.pi * largura_da_transicao_hz / taxa_de_amostragem_hz
    return CONSTANTE_DE_KAISER * transicao_rad * (numero_de_coeficientes - 1) + TERMO_INDEPENDENTE_DE_KAISER_DB


def escolher_atenuacao_db(minima_db: float, maxima_db: float) -> float:
    """Maior múltiplo de 5 dB que cabe no arquivo, desde que cubra o mínimo necessário."""
    escolhida_db = math.floor(maxima_db / PASSO_DE_ARREDONDAMENTO_DB) * PASSO_DE_ARREDONDAMENTO_DB
    if escolhida_db < minima_db:
        raise ErroNaEspecificacao(
            f"São necessários {minima_db:.1f} dB, mas o arquivo só permite {maxima_db:.1f} dB com um FIR de Kaiser.")
    return escolhida_db
