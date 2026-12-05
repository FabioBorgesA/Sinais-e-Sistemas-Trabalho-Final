"""Máscara (especificação) do filtro passa-baixas."""
from dataclasses import dataclass


@dataclass(frozen=True)
class MascaraDoFiltro:
    fim_da_passagem_hz: float
    inicio_da_rejeicao_hz: float
    ondulacao_maxima_db: float
    atenuacao_minima_db: float

    @property
    def largura_da_transicao_hz(self) -> float:
        return self.inicio_da_rejeicao_hz - self.fim_da_passagem_hz


# Provisória: o João fecha os valores finais na etapa 3 do relatório.
# Passagem até a borda do nosso canal (675 Hz), rejeição a partir da borda do vizinho
# transladado (1500 - 675 = 825 Hz) e atenuação compatível com FIR de N <= 863.
MASCARA_PROVISORIA = MascaraDoFiltro(
    fim_da_passagem_hz=675.0,
    inicio_da_rejeicao_hz=825.0,
    ondulacao_maxima_db=0.5,
    atenuacao_minima_db=45.0,
)
