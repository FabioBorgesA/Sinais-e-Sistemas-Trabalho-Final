"""Leitura do sinal recebido e translação do canal do grupo para a banda base."""
from pathlib import Path

import numpy as np

from receptor.parametros import ParametrosDoGrupo


def ler_sinal(caminho: Path) -> np.ndarray:
    return np.loadtxt(caminho)


def frequencia_digital_rad(frequencia_hz: float, taxa_de_amostragem_hz: float) -> float:
    """Converte Hz em rad/amostra: Omega = 2*pi*f/fs."""
    return 2 * np.pi * frequencia_hz / taxa_de_amostragem_hz


def transladar_para_banda_base(sinal: np.ndarray, parametros: ParametrosDoGrupo) -> np.ndarray:
    """Calcula v[n] = 2 r[n] cos(Omega_c n + phi)."""
    omega_c = frequencia_digital_rad(parametros.portadora_do_grupo_hz, parametros.taxa_de_amostragem_hz)
    n = np.arange(len(sinal))
    return 2 * sinal * np.cos(omega_c * n + parametros.fase_da_portadora_rad)
