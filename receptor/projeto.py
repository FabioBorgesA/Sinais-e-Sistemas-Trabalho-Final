"""Peças do projeto que várias etapas usam juntas: os dados do grupo e o FIR adotado."""
from dataclasses import dataclass

import numpy as np

from receptor.configuracao import caminho_do_sinal, caminho_dos_parametros
from receptor.fir import FiltroFIR, menor_fir_kaiser_que_atende
from receptor.mascara import MASCARA_PROVISORIA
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
    return menor_fir_kaiser_que_atende(MASCARA_PROVISORIA, dados.taxa_de_amostragem_hz,
                                       dados.maximo_de_coeficientes_fir)
