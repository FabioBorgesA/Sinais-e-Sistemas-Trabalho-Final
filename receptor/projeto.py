"""Peças do projeto que várias etapas usam juntas: os dados do grupo e o FIR adotado."""
from dataclasses import dataclass

import numpy as np

from receptor.configuracao import ARQUIVO_DOS_BITS_DE_REFERENCIA, caminho_do_sinal, caminho_dos_parametros
from receptor.fir import FiltroFIR, menor_fir_kaiser_que_atende
from receptor.iir import FiltroIIR, projetar_iir_eliptico
from receptor.mascara import MASCARA
from receptor.parametros import ParametrosDoGrupo, ler_parametros
from receptor.recepcao import maior_fir_suportado
from receptor.sinal import ler_sinal, transladar_para_banda_base


@dataclass(frozen=True)
class DadosDoGrupo:
    parametros: ParametrosDoGrupo
    sinal_recebido: np.ndarray

    @property
    def taxa_de_amostragem_hz(self) -> float:
        return self.parametros.taxa_de_amostragem_hz

    @property
    def em_banda_base(self) -> np.ndarray:
        return transladar_para_banda_base(self.sinal_recebido, self.parametros)

    @property
    def maximo_de_coeficientes_fir(self) -> int:
        return maior_fir_suportado(len(self.sinal_recebido))


def carregar_dados_do_grupo() -> DadosDoGrupo:
    return DadosDoGrupo(ler_parametros(caminho_dos_parametros()), ler_sinal(caminho_do_sinal()))


def fir_adotado(dados: DadosDoGrupo) -> FiltroFIR:
    return menor_fir_kaiser_que_atende(MASCARA, dados.taxa_de_amostragem_hz,
                                       dados.maximo_de_coeficientes_fir)


def iir_adotado(dados: DadosDoGrupo) -> FiltroIIR:
    return projetar_iir_eliptico(MASCARA, dados.taxa_de_amostragem_hz)


def carregar_bits_de_referencia() -> np.ndarray:
    if not ARQUIVO_DOS_BITS_DE_REFERENCIA.exists():
        raise FileNotFoundError(
            f"{ARQUIVO_DOS_BITS_DE_REFERENCIA} não existe; execute primeiro etapa5_recepcao_fir.py."
        )
    return np.load(ARQUIVO_DOS_BITS_DE_REFERENCIA)
