"""Etapa 6: estuda o desempenho de ordens reduzidas do IIR."""
from pathlib import Path

import numpy as np

from etapa4b_projeto_iir import ALTURA_DA_FIGURA_CM
from etapa5_recepcao_iir import calibrar_atraso
from receptor.estudo_de_ordem import PontoDoEstudo, avaliar_ponto, maior_que_falha, menor_que_funciona
from receptor.graficos import COR_DA_CURVA, COR_DO_TEXTO, nova_figura, salvar_figura
from receptor.iir import FiltroIIR, projetar_iir_eliptico_de_ordem
from receptor.mascara import MASCARA
from receptor.projeto import (
    DadosDoGrupo,
    carregar_bits_de_referencia,
    carregar_dados_do_grupo,
    iir_adotado,
)
from receptor.resposta import resposta_de_secoes, verificar_mascara
from receptor.resultados import registrar_secao

SECAO_ESTUDO = "estudo_de_ordem_iir"
MS_POR_S = 1000


def main() -> None:
    dados = carregar_dados_do_grupo()
    filtro_adotado = iir_adotado(dados)
    bits_de_referencia = carregar_bits_de_referencia()
    pontos = [
        avaliar_ordem(ordem, filtro_adotado, dados, bits_de_referencia)
        for ordem in range(filtro_adotado.ordem, 0, -1)
    ]
    minimo = menor_que_funciona(pontos)
    falha = maior_que_falha(pontos)
    adotado = next(ponto for ponto in pontos if ponto.tamanho == filtro_adotado.ordem)

    mostrar_estudo(minimo, falha, adotado, dados.taxa_de_amostragem_hz)
    caminhos = (
        desenhar_taxa_de_erro(pontos, minimo, filtro_adotado.ordem),
        desenhar_fator_q(pontos, minimo, filtro_adotado.ordem),
    )
    registrar_secao(
        SECAO_ESTUDO,
        resumir_estudo(pontos, minimo, falha, adotado, dados.taxa_de_amostragem_hz, caminhos),
    )
    for caminho in caminhos:
        print(f"Figura salva em {caminho}")


def avaliar_ordem(
    ordem: int,
    filtro_adotado: FiltroIIR,
    dados: DadosDoGrupo,
    bits_de_referencia: np.ndarray,
) -> PontoDoEstudo:
    filtro = projetar_iir_eliptico_de_ordem(filtro_adotado, ordem)
    resposta = resposta_de_secoes(filtro.secoes, dados.taxa_de_amostragem_hz)
    filtrado = filtro.filtrar(dados.em_banda_base)
    _, atrasos, fatores_q = calibrar_atraso(
        filtrado, resposta, bits_de_referencia, len(dados.sinal_recebido)
    )
    atraso = int(atrasos[np.argmax(fatores_q)])
    verificacao = verificar_mascara(resposta, MASCARA)
    return avaliar_ponto(ordem, filtrado, atraso, bits_de_referencia, verificacao)


def mostrar_estudo(
    minimo: PontoDoEstudo,
    falha: PontoDoEstudo,
    adotado: PontoDoEstudo,
    taxa_de_amostragem_hz: float,
) -> None:
    atraso_ms = adotado.atraso_amostras / taxa_de_amostragem_hz * MS_POR_S
    print(f"Menor ordem com os três CRCs corretos: {minimo.tamanho}")
    print(f"Primeira ordem abaixo do mínimo que falha: {falha.tamanho}")
    print(f"Ordem adotada: {adotado.tamanho}; BER = {adotado.taxa_de_erro:.6f}")
    print(f"Atraso da ordem adotada: {adotado.atraso_amostras:.0f} amostras = {atraso_ms:.2f} ms\n")


def desenhar_taxa_de_erro(
    pontos: list[PontoDoEstudo], minimo: PontoDoEstudo, ordem_adotada: int
) -> Path:
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    com_erro = [ponto for ponto in pontos if ponto.taxa_de_erro > 0]
    eixo.semilogy(
        [ponto.tamanho for ponto in com_erro],
        [ponto.taxa_de_erro for ponto in com_erro],
        color=COR_DA_CURVA,
        marker="o",
        markersize=3,
    )
    marcar_minimo(eixo, minimo)
    marcar_adotado(eixo, ordem_adotada)
    eixo.set_xlabel("Ordem do filtro IIR")
    eixo.set_ylabel("Taxa de erro de bit")
    eixo.set_title("Taxa de erro de bit em função da ordem do IIR")
    return salvar_figura(figura, "iir_ber_ordem.png")


def desenhar_fator_q(
    pontos: list[PontoDoEstudo], minimo: PontoDoEstudo, ordem_adotada: int
) -> Path:
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    eixo.plot(
        [ponto.tamanho for ponto in pontos],
        [ponto.fator_q for ponto in pontos],
        color=COR_DA_CURVA,
    )
    marcar_minimo(eixo, minimo)
    marcar_adotado(eixo, ordem_adotada)
    eixo.set_xlabel("Ordem do filtro IIR")
    eixo.set_ylabel("Fator Q")
    eixo.set_title("Qualidade das amostras de decisão em função da ordem")
    return salvar_figura(figura, "iir_fator_q_por_ordem.png")


def marcar_minimo(eixo, minimo: PontoDoEstudo) -> None:
    eixo.axvline(minimo.tamanho, color=COR_DO_TEXTO, linestyle="--")
    eixo.text(
        minimo.tamanho + 0.1,
        0.05,
        f"mínimo\nordem {minimo.tamanho}",
        transform=eixo.get_xaxis_transform(),
        ha="left",
        va="bottom",
        fontsize=8,
        color=COR_DO_TEXTO,
    )


def marcar_adotado(eixo, ordem_adotada: int) -> None:
    eixo.axvline(ordem_adotada, color=COR_DA_CURVA, linestyle=":")
    eixo.text(
        ordem_adotada - 0.1,
        0.05,
        f"adotado\nordem {ordem_adotada}",
        transform=eixo.get_xaxis_transform(),
        ha="right",
        va="bottom",
        fontsize=8,
        color=COR_DO_TEXTO,
    )


def resumir_estudo(
    pontos: list[PontoDoEstudo],
    minimo: PontoDoEstudo,
    falha: PontoDoEstudo,
    adotado: PontoDoEstudo,
    taxa_de_amostragem_hz: float,
    caminhos: tuple[Path, ...],
) -> dict:
    return {
        "figuras": [f"figuras/{caminho.name}" for caminho in caminhos],
        "ordem_minima_funcional": minimo.tamanho,
        "ponto_de_falha_ordem": falha.tamanho,
        "ber_no_ponto_de_falha": round(falha.taxa_de_erro, 6),
        "ordem_adotada": adotado.tamanho,
        "margem_de_ordem": round(adotado.tamanho / minimo.tamanho, 2),
        "atraso_no_adotado_ms": round(adotado.atraso_amostras / taxa_de_amostragem_hz * MS_POR_S, 3),
        "fator_q_no_minimo": round(minimo.fator_q, 3),
        "fator_q_no_adotado": round(adotado.fator_q, 3),
        "pontos": [
            {
                "ordem": ponto.tamanho,
                "atraso_amostras": ponto.atraso_amostras,
                "ber": round(ponto.taxa_de_erro, 6),
                "crcs_ok": ponto.todos_os_crcs_ok,
                "fator_q": round(ponto.fator_q, 3),
                "atenuacao_na_rejeicao_db": round(ponto.atenuacao_na_rejeicao_db, 2),
                "ondulacao_na_passagem_db": round(ponto.ondulacao_na_passagem_db, 4),
            }
            for ponto in pontos
        ],
    }


if __name__ == "__main__":
    main()
