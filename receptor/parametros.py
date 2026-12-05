"""Leitura do arquivo parametros_<grupo>.txt fornecido pelo professor."""
import re
from dataclasses import dataclass
from pathlib import Path


class ErroNosParametros(ValueError):
    """O arquivo de parâmetros não tem um campo obrigatório."""


@dataclass(frozen=True)
class ParametrosDoGrupo:
    taxa_de_amostragem_hz: float
    taxa_de_simbolos_hz: float
    fator_de_excesso_de_banda: float
    portadoras_hz: tuple[float, ...]
    portadora_do_grupo_hz: float
    fase_da_portadora_rad: float

    @property
    def meia_largura_de_banda_hz(self) -> float:
        """Metade da banda ocupada por um canal: (1 + beta) * Rs / 2."""
        return (1 + self.fator_de_excesso_de_banda) * self.taxa_de_simbolos_hz / 2

    @property
    def espacamento_entre_portadoras_hz(self) -> float:
        return min(b - a for a, b in zip(self.portadoras_hz, self.portadoras_hz[1:], strict=False))

    @property
    def vizinhos_imediatos_hz(self) -> tuple[float, ...]:
        return tuple(
            portadora for portadora in self.portadoras_hz
            if self._distancia_ate_a_nossa(portadora) == self.espacamento_entre_portadoras_hz
        )

    def _distancia_ate_a_nossa(self, portadora_hz: float) -> float:
        return abs(portadora_hz - self.portadora_do_grupo_hz)


_PADROES_DOS_CAMPOS_NUMERICOS = {
    "taxa_de_amostragem_hz": r"\bfs\s*=\s*([-\d.]+)",
    "taxa_de_simbolos_hz": r"\bRs\s*=\s*([-\d.]+)",
    "fator_de_excesso_de_banda": r"\bbeta\s*=\s*([-\d.]+)",
    "portadora_do_grupo_hz": r"\bfc\s*=\s*([-\d.]+)",
    "fase_da_portadora_rad": r"\bphi\s*=\s*([-\d.]+)",
}
_PADRAO_DAS_PORTADORAS = r"Portadoras \(Hz\):\s*([\d., ]+)"


def ler_parametros(caminho: Path) -> ParametrosDoGrupo:
    return interpretar_parametros(caminho.read_text(encoding="utf-8"))


def interpretar_parametros(texto: str) -> ParametrosDoGrupo:
    campos_numericos = {
        campo: float(_extrair(texto, padrao))
        for campo, padrao in _PADROES_DOS_CAMPOS_NUMERICOS.items()
    }
    return ParametrosDoGrupo(portadoras_hz=_extrair_portadoras(texto), **campos_numericos)


def _extrair_portadoras(texto: str) -> tuple[float, ...]:
    lista = _extrair(texto, _PADRAO_DAS_PORTADORAS)
    return tuple(float(valor) for valor in lista.split(",") if valor.strip())


def _extrair(texto: str, padrao: str) -> str:
    correspondencia = re.search(padrao, texto)
    if correspondencia is None:
        raise ErroNosParametros(f"Campo não encontrado no arquivo de parâmetros: {padrao}")
    return correspondencia.group(1).strip()
