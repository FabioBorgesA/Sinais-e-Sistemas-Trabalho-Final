"""Etapa 6 do enunciado (ramo FIR): reduz N até a recepção falhar.

Mantém a janela de Kaiser e o corte do projeto adotado e varia só N (ímpares).
Os bits corretos vêm do FIR da etapa 4 (bits_de_referencia.npy, gerado na etapa 5).
Gera figuras/fir_ber_por_n.png, figuras/fir_fator_q_por_n.png e a seção
"estudo_de_ordem_fir" de resultados.json.
Uso: python etapa6_estudo_de_ordem_fir.py
"""
import numpy as np

from receptor.configuracao import ARQUIVO_DOS_BITS_DE_REFERENCIA
from receptor.estudo_de_ordem import PontoDoEstudo, avaliar_ponto, maior_que_falha, menor_que_funciona
from receptor.fir import FiltroFIR, projetar_fir_kaiser
from receptor.graficos import COR_DA_CURVA, COR_DO_NOSSO_CANAL, COR_DO_TEXTO, nova_figura, salvar_figura
from receptor.mascara import MASCARA_PROVISORIA
from receptor.projeto import DadosDoGrupo, carregar_dados_do_grupo, fir_adotado
from receptor.resposta import resposta_de_coeficientes, verificar_mascara
from receptor.resultados import registrar_secao

SECAO_DOS_RESULTADOS = "estudo_de_ordem_fir"
MENOR_N_TESTADO = 11
PASSO_ENTRE_NS = 2  # só ímpares, para o atraso (N - 1)/2 ser inteiro
ALTURA_DA_FIGURA_CM = 7.5
MAIOR_N_NO_GRAFICO_DE_ERRO = 300  # a BER já é zero bem antes; o resto do eixo ficaria vazio
MS_POR_S = 1000
SEM_DENOMINADOR = np.array([1.0])


def main() -> None:
    dados = carregar_dados_do_grupo()
    adotado = fir_adotado(dados)
    bits_de_referencia = np.load(ARQUIVO_DOS_BITS_DE_REFERENCIA)

    pontos = [avaliar_fir(numero, dados, bits_de_referencia)
              for numero in range(MENOR_N_TESTADO, adotado.numero_de_coeficientes + 1, PASSO_ENTRE_NS)]
    minimo = menor_que_funciona(pontos)
    falha = maior_que_falha(pontos)
    no_adotado = next(p for p in pontos if p.tamanho == adotado.numero_de_coeficientes)

    mostrar_resumo(minimo, falha, no_adotado, dados.taxa_de_amostragem_hz)
    caminhos = (
        desenhar_taxa_de_erro(pontos, minimo, adotado),
        desenhar_fator_q(pontos, minimo, adotado),
    )
    registrar_secao(SECAO_DOS_RESULTADOS, resumir(pontos, minimo, falha, no_adotado, dados.taxa_de_amostragem_hz))
    for caminho in caminhos:
        print(f"Figura salva em {caminho}")


def avaliar_fir(numero_de_coeficientes: int, dados: DadosDoGrupo, bits_de_referencia: np.ndarray) -> PontoDoEstudo:
    filtro = projetar_fir_kaiser(MASCARA_PROVISORIA, dados.taxa_de_amostragem_hz, numero_de_coeficientes)
    resposta = resposta_de_coeficientes(filtro.coeficientes, SEM_DENOMINADOR, dados.taxa_de_amostragem_hz)
    return avaliar_ponto(numero_de_coeficientes, filtro.filtrar(dados.em_banda_base), filtro.atraso_amostras,
                         bits_de_referencia, verificar_mascara(resposta, MASCARA_PROVISORIA))


def mostrar_resumo(minimo: PontoDoEstudo, falha: PontoDoEstudo, adotado: PontoDoEstudo, taxa_hz: float) -> None:
    print(f"{'N':>5}  {'BER':>8}  {'CRCs':>5}  {'Q':>6}  {'Atenuação':>9}  {'Atraso':>8}")
    for ponto in (falha, minimo, adotado):
        print(f"{ponto.tamanho:>5}  {ponto.taxa_de_erro:>8.4f}  {'ok' if ponto.todos_os_crcs_ok else 'falha':>5}  "
              f"{ponto.fator_q:>6.2f}  {ponto.atenuacao_na_rejeicao_db:>6.1f} dB  "
              f"{ponto.atraso_amostras / taxa_hz * MS_POR_S:>5.2f} ms")
    print(f"\nPonto de falha: N = {falha.tamanho}. Menor FIR que recupera os três blocos: N = {minimo.tamanho}.")
    print(f"Margem do adotado: {adotado.tamanho / minimo.tamanho:.1f} vezes mais coeficientes que o mínimo.")
    print(f"No mínimo, a atenuação a partir de 825 Hz é só {minimo.atenuacao_na_rejeicao_db:.1f} dB "
          f"(a máscara pede {MASCARA_PROVISORIA.atenuacao_minima_db:.0f} dB).\n")


def desenhar_taxa_de_erro(pontos: list[PontoDoEstudo], minimo: PontoDoEstudo, adotado: FiltroFIR):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    com_erro = [p for p in pontos if p.taxa_de_erro > 0]
    eixo.semilogy([p.tamanho for p in com_erro], [p.taxa_de_erro for p in com_erro],
                  color=COR_DA_CURVA, marker="o", markersize=2.5)
    marcar_minimo(eixo, minimo)
    eixo.text(minimo.tamanho + 8, 0.3, f"BER = 0 e três CRCs corretos\na partir de N = {minimo.tamanho}\n"
              f"(o adotado tem N = {adotado.numero_de_coeficientes})",
              ha="left", va="top", fontsize=8, color=COR_DO_TEXTO)
    eixo.set_xlim(0, MAIOR_N_NO_GRAFICO_DE_ERRO)
    eixo.set_xlabel("Número de coeficientes N")
    eixo.set_ylabel("Taxa de erro de bit")
    eixo.set_title("Taxa de erro de bit em função de N")
    return salvar_figura(figura, "fir_ber_por_n.png")


def desenhar_fator_q(pontos: list[PontoDoEstudo], minimo: PontoDoEstudo, adotado: FiltroFIR):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    eixo.plot([p.tamanho for p in pontos], [p.fator_q for p in pontos], color=COR_DA_CURVA)
    marcar_minimo(eixo, minimo)
    marcar_adotado(eixo, adotado)
    eixo.set_xlim(0, adotado.numero_de_coeficientes + 20)
    eixo.set_xlabel("Número de coeficientes N")
    eixo.set_ylabel("Fator Q")
    eixo.set_title("Qualidade das amostras de decisão em função de N")
    return salvar_figura(figura, "fir_fator_q_por_n.png")


def marcar_minimo(eixo, minimo: PontoDoEstudo) -> None:
    eixo.axvline(minimo.tamanho, color=COR_DO_TEXTO, linestyle="--", linewidth=0.8)
    eixo.text(minimo.tamanho + 8, 0.05, f"mínimo\nN = {minimo.tamanho}", transform=eixo.get_xaxis_transform(),
              ha="left", va="bottom", fontsize=8, color=COR_DO_TEXTO)


def marcar_adotado(eixo, adotado: FiltroFIR) -> None:
    eixo.axvline(adotado.numero_de_coeficientes, color=COR_DO_NOSSO_CANAL, linestyle="--", linewidth=0.8)
    eixo.text(adotado.numero_de_coeficientes - 8, 0.05, f"adotado\nN = {adotado.numero_de_coeficientes}",
              transform=eixo.get_xaxis_transform(), ha="right", va="bottom", fontsize=8, color=COR_DO_TEXTO)


def resumir(pontos: list[PontoDoEstudo], minimo: PontoDoEstudo, falha: PontoDoEstudo,
            adotado: PontoDoEstudo, taxa_hz: float) -> dict:
    return {
        "figuras": ["figuras/fir_ber_por_n.png", "figuras/fir_fator_q_por_n.png"],
        "ponto_de_falha_n": falha.tamanho,
        "taxa_de_erro_no_ponto_de_falha": round(falha.taxa_de_erro, 5),
        "menor_n_que_funciona": minimo.tamanho,
        "atraso_no_minimo_ms": round(minimo.atraso_amostras / taxa_hz * MS_POR_S, 3),
        "atenuacao_no_minimo_db": round(minimo.atenuacao_na_rejeicao_db, 2),
        "fator_q_no_minimo": round(minimo.fator_q, 3),
        "fator_q_no_adotado": round(adotado.fator_q, 3),
        "margem_em_coeficientes": round(adotado.tamanho / minimo.tamanho, 2),
        "pontos": [
            {"n": p.tamanho, "taxa_de_erro": round(p.taxa_de_erro, 5), "crcs_ok": p.todos_os_crcs_ok,
             "fator_q": round(p.fator_q, 3), "atenuacao_db": round(p.atenuacao_na_rejeicao_db, 2)}
            for p in pontos
        ],
    }


if __name__ == "__main__":
    main()
