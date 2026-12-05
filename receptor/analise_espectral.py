"""Potência de cada canal FDM no sinal recebido, comparada à do canal do grupo."""
from dataclasses import dataclass

from receptor.espectro import Espectro
from receptor.parametros import ParametrosDoGrupo


@dataclass(frozen=True)
class PotenciaDoCanal:
    portadora_hz: float
    potencia_db: float
    diferenca_para_o_nosso_db: float
    e_o_nosso: bool
    e_vizinho_imediato: bool


def medir_potencias_dos_canais(espectro: Espectro, parametros: ParametrosDoGrupo) -> list[PotenciaDoCanal]:
    potencias_db = {
        portadora: espectro.potencia_na_banda_db(portadora, parametros.meia_largura_de_banda_hz)
        for portadora in parametros.portadoras_hz
    }
    potencia_do_nosso_db = potencias_db[parametros.portadora_do_grupo_hz]
    return [
        PotenciaDoCanal(
            portadora_hz=portadora,
            potencia_db=potencia_db,
            diferenca_para_o_nosso_db=potencia_db - potencia_do_nosso_db,
            e_o_nosso=portadora == parametros.portadora_do_grupo_hz,
            e_vizinho_imediato=portadora in parametros.vizinhos_imediatos_hz,
        )
        for portadora, potencia_db in potencias_db.items()
    ]


def vizinho_mais_forte(canais: list[PotenciaDoCanal]) -> PotenciaDoCanal:
    vizinhos = [canal for canal in canais if canal.e_vizinho_imediato]
    return max(vizinhos, key=lambda canal: canal.potencia_db)
