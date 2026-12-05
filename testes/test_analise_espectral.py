import numpy as np
import pytest

from receptor.analise_espectral import medir_potencias_dos_canais, vizinho_mais_forte
from receptor.espectro import estimar_espectro
from receptor.parametros import ParametrosDoGrupo
from receptor.resultados import ler_resultados, registrar_secao
from receptor.sinal import frequencia_digital_rad

TAXA_DE_AMOSTRAGEM_HZ = 48000.0
PORTADORAS_HZ = (4800.0, 6300.0, 7800.0)
NOSSA_PORTADORA_HZ = 6300.0


def parametros_de_tres_canais() -> ParametrosDoGrupo:
    return ParametrosDoGrupo(
        taxa_de_amostragem_hz=TAXA_DE_AMOSTRAGEM_HZ,
        taxa_de_simbolos_hz=1000.0,
        fator_de_excesso_de_banda=0.35,
        portadoras_hz=PORTADORAS_HZ,
        portadora_do_grupo_hz=NOSSA_PORTADORA_HZ,
        fase_da_portadora_rad=0.0,
    )


def soma_de_cossenos(amplitudes_por_frequencia: dict[float, float]) -> np.ndarray:
    n = np.arange(int(TAXA_DE_AMOSTRAGEM_HZ))
    return sum(
        amplitude * np.cos(frequencia_digital_rad(frequencia, TAXA_DE_AMOSTRAGEM_HZ) * n)
        for frequencia, amplitude in amplitudes_por_frequencia.items()
    )


def test_vizinhos_imediatos_sao_os_que_estao_a_um_espacamento():
    parametros = parametros_de_tres_canais()

    assert parametros.espacamento_entre_portadoras_hz == 1500
    assert parametros.vizinhos_imediatos_hz == (4800, 7800)


def test_vizinho_dez_vezes_mais_forte_aparece_20_db_acima():
    sinal = soma_de_cossenos({4800.0: 10.0, 6300.0: 1.0, 7800.0: 1.0})
    canais = medir_potencias_dos_canais(estimar_espectro(sinal, TAXA_DE_AMOSTRAGEM_HZ), parametros_de_tres_canais())

    mais_forte = vizinho_mais_forte(canais)

    assert mais_forte.portadora_hz == 4800
    assert mais_forte.diferenca_para_o_nosso_db == pytest.approx(20.0, abs=0.1)


def test_nosso_canal_tem_diferenca_zero():
    sinal = soma_de_cossenos({4800.0: 3.0, 6300.0: 1.0, 7800.0: 2.0})
    canais = medir_potencias_dos_canais(estimar_espectro(sinal, TAXA_DE_AMOSTRAGEM_HZ), parametros_de_tres_canais())

    nosso = next(canal for canal in canais if canal.e_o_nosso)

    assert nosso.diferenca_para_o_nosso_db == 0


def test_registrar_secao_preserva_as_outras(tmp_path):
    arquivo = tmp_path / "resultados.json"
    registrar_secao("fir", {"N": 863}, arquivo)
    registrar_secao("iir", {"ordem": 8}, arquivo)

    assert ler_resultados(arquivo) == {"fir": {"N": 863}, "iir": {"ordem": 8}}
