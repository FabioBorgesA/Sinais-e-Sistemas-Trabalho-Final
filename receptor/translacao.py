"""Para onde vai cada canal depois de multiplicar r[n] por 2 cos(Omega_c n + phi).

Pela propriedade da modulação, um canal em f_k gera dois termos:
diferença em |f_k - f_c| e soma em f_k + f_c.
"""
from collections import defaultdict
from dataclasses import dataclass

from receptor.parametros import ParametrosDoGrupo


@dataclass(frozen=True)
class ComponenteTransladada:
    centro_hz: float
    portadoras_de_origem_hz: tuple[float, ...]
    e_termo_de_soma: bool

    @property
    def e_o_nosso_canal_em_banda_base(self) -> bool:
        return self.centro_hz == 0 and not self.e_termo_de_soma

    @property
    def e_a_copia_do_nosso_canal_em_2fc(self) -> bool:
        return self.e_termo_de_soma and self.portadoras_de_origem_hz == (self.centro_hz / 2,)


def prever_componentes(parametros: ParametrosDoGrupo) -> list[ComponenteTransladada]:
    nossa = parametros.portadora_do_grupo_hz
    termos_de_diferenca = _agrupar_por_centro(
        {portadora: abs(portadora - nossa) for portadora in parametros.portadoras_hz}, e_termo_de_soma=False)
    termos_de_soma = _agrupar_por_centro(
        {portadora: portadora + nossa for portadora in parametros.portadoras_hz}, e_termo_de_soma=True)
    return sorted(termos_de_diferenca + termos_de_soma, key=lambda componente: componente.centro_hz)


def distancia_entre_bordas_hz(parametros: ParametrosDoGrupo) -> float:
    """Distância da borda do nosso canal à borda do vizinho mais próximo, já em banda base."""
    return parametros.espacamento_entre_portadoras_hz - 2 * parametros.meia_largura_de_banda_hz


def _agrupar_por_centro(centro_por_portadora: dict[float, float], e_termo_de_soma: bool) -> list[ComponenteTransladada]:
    """Canais simétricos em torno de f_c caem no mesmo centro e somam suas potências."""
    origens_por_centro = defaultdict(list)
    for portadora, centro in centro_por_portadora.items():
        origens_por_centro[centro].append(portadora)
    return [
        ComponenteTransladada(centro, tuple(origens), e_termo_de_soma)
        for centro, origens in origens_por_centro.items()
    ]
