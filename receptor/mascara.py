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


# Máscara do grupo G07, deduzida em etapa3_especificacao_da_mascara.py (receptor/especificacao.py).
# Fica fixa aqui para que os dois ramos usem exatamente a mesma; um teste garante que ela
# continua igual à dedução feita a partir dos dados.
MASCARA = MascaraDoFiltro(
    fim_da_passagem_hz=675.0,
    inicio_da_rejeicao_hz=825.0,
    ondulacao_maxima_db=0.5,
    atenuacao_minima_db=45.0,
)
