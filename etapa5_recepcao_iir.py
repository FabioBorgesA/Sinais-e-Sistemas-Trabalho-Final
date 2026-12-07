"""Etapa 5: calibra o atraso e recebe o sinal filtrado pelo IIR."""
from pathlib import Path

import numpy as np

from receptor.graficos import COR_DA_CURVA, COR_DO_TEXTO, nova_figura, salvar_figura
from receptor.iir import FiltroIIR
from receptor.projeto import carregar_bits_de_referencia, carregar_dados_do_grupo, iir_adotado
from receptor.recepcao import (
    ResultadoDaRecepcao,
    fator_q_por_atraso,
    maior_atraso_suportado,
    receber,
    taxa_de_erro_de_bit,
)
from receptor.resposta import RespostaEmFrequencia, resposta_de_secoes
from receptor.resultados import registrar_secao

SECAO_RECEPCAO = "recepcao_iir"
ALTURA_DA_FIGURA_CM = 7.5
FAIXA_UTIL_DO_ATRASO_HZ = 300
RAIO_DA_BUSCA_DE_ATRASO = 24


def main() -> None:
    dados = carregar_dados_do_grupo()
    bits_de_referencia = carregar_bits_de_referencia()
    filtro = iir_adotado(dados)
    filtrado = filtro.filtrar(dados.em_banda_base)
    resposta = resposta_de_secoes(filtro.secoes, dados.taxa_de_amostragem_hz)
    atraso_medio, atrasos, fatores_q = calibrar_atraso(
        filtrado, resposta, bits_de_referencia, len(dados.sinal_recebido)
    )
    atraso = int(atrasos[np.argmax(fatores_q)])
    resultado = receber(filtrado, atraso)
    ber = taxa_de_erro_de_bit(resultado.bits, bits_de_referencia)

    mostrar_recepcao(resultado, filtro, atraso, atraso_medio, ber)
    caminho = desenhar_varredura_de_atraso(atrasos, fatores_q, atraso)
    registrar_secao(
        SECAO_RECEPCAO,
        resumir_recepcao(resultado, atraso, atraso_medio, ber, caminho),
    )
    print(f"Figura salva em {caminho}")


def calibrar_atraso(
    sinal_filtrado: np.ndarray,
    resposta: RespostaEmFrequencia,
    bits_de_referencia: np.ndarray,
    comprimento_do_sinal: int,
) -> tuple[float, np.ndarray, np.ndarray]:
    frequencias = resposta.frequencias_hz
    atrasos_de_grupo = resposta.atraso_de_grupo_amostras
    faixa_util = (frequencias >= 0) & (frequencias <= FAIXA_UTIL_DO_ATRASO_HZ)
    atraso_medio = float(np.mean(atrasos_de_grupo[faixa_util]))
    atraso_central = round(atraso_medio)
    maior_atraso = maior_atraso_suportado(comprimento_do_sinal)
    inicio = max(0, atraso_central - RAIO_DA_BUSCA_DE_ATRASO)
    fim = min(maior_atraso, atraso_central + RAIO_DA_BUSCA_DE_ATRASO)
    atrasos = np.arange(inicio, fim + 1)
    fatores_q = fator_q_por_atraso(sinal_filtrado, atrasos, bits_de_referencia)
    return atraso_medio, atrasos, fatores_q


def mostrar_recepcao(
    resultado: ResultadoDaRecepcao,
    filtro: FiltroIIR,
    atraso: int,
    atraso_medio: float,
    ber: float,
) -> None:
    print(
        f"IIR elíptico ordem {filtro.ordem}: atraso de grupo médio = {atraso_medio:.2f} "
        f"amostras; atraso escolhido = {atraso} amostras"
    )
    for numero, (texto, crc_ok) in enumerate(
        zip(resultado.textos, resultado.crc_ok, strict=True), start=1
    ):
        situacao = "OK" if crc_ok else "FALHOU"
        print(f"Bloco {numero}: CRC {situacao} | {texto.rstrip()}")
    print(f"BER contra o FIR: {ber:.6f}\n")


def desenhar_varredura_de_atraso(
    atrasos: np.ndarray, fatores_q: np.ndarray, atraso_escolhido: int
) -> Path:
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    eixo.plot(atrasos, fatores_q, color=COR_DA_CURVA, marker="o", markersize=3)
    eixo.axvline(atraso_escolhido, color=COR_DO_TEXTO, linestyle="--")
    eixo.set_xlabel("Atraso informado ao demodulador")
    eixo.set_ylabel("Fator Q")
    eixo.set_title("Calibração do atraso do IIR")
    return salvar_figura(figura, "iir_varredura_de_atraso.png")


def resumir_recepcao(
    resultado: ResultadoDaRecepcao,
    atraso: int,
    atraso_medio: float,
    ber: float,
    caminho: Path,
) -> dict:
    return {
        "figuras": [f"figuras/{caminho.name}"],
        "texto_decodificado": resultado.mensagem.rstrip(),
        "crc_ok": resultado.crc_ok,
        "atraso_grupo_medio_0_300hz": round(atraso_medio, 3),
        "atraso_amostras": atraso,
        "ber_contra_fir": round(ber, 6),
    }


if __name__ == "__main__":
    main()
