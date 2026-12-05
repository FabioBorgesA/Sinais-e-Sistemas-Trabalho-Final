"""Etapa 4a do enunciado: FIR de fase linear pelo método do janelamento (Kaiser).

Gera figuras/fir_modulo.png, fir_passagem.png, fir_fase.png e fir_atraso_de_grupo.png
e a seção "fir" de resultados.json.
Uso: python etapa4a_projeto_fir.py
"""
import numpy as np
from matplotlib.ticker import MaxNLocator

from receptor.fir import JANELAS_CLASSICAS, FiltroFIR, estimativa_de_kaiser
from receptor.graficos import (
    COR_DA_CURVA, COR_DO_NOSSO_CANAL, COR_DO_TEXTO,
    nova_figura, numero_com_virgula, salvar_figura,
)
from receptor.mascara import MASCARA_PROVISORIA, MascaraDoFiltro
from receptor.projeto import carregar_dados_do_grupo, fir_adotado
from receptor.resposta import RespostaEmFrequencia, VerificacaoDaMascara, resposta_de_coeficientes, verificar_mascara
from receptor.resultados import registrar_secao

SECAO_DOS_RESULTADOS = "fir"
ALTURA_DA_FIGURA_CM = 7.5
FREQUENCIA_MAXIMA_DO_MODULO_HZ = 4000
PISO_DO_MODULO_DB = -110
TETO_DO_MODULO_DB = 5
FREQUENCIA_MAXIMA_DA_FASE_HZ = 825
MARGEM_DO_ATRASO_AMOSTRAS = 10
HZ_POR_KHZ = 1000
MS_POR_S = 1000
SEM_DENOMINADOR = np.array([1.0])


def main() -> None:
    dados = carregar_dados_do_grupo()
    taxa_hz = dados.taxa_de_amostragem_hz
    maximo_de_coeficientes = dados.maximo_de_coeficientes_fir
    mascara = MASCARA_PROVISORIA

    filtro = fir_adotado(dados)
    resposta = resposta_de_coeficientes(filtro.coeficientes, SEM_DENOMINADOR, taxa_hz)
    verificacao = verificar_mascara(resposta, mascara)

    mostrar_comparacao_de_janelas(mascara, taxa_hz, maximo_de_coeficientes)
    mostrar_projeto(filtro, verificacao, taxa_hz, estimativa_de_kaiser(mascara, taxa_hz))
    caminhos = (
        desenhar_modulo(resposta, mascara),
        desenhar_passagem(resposta, mascara),
        desenhar_fase(resposta, mascara),
        desenhar_atraso_de_grupo(resposta, mascara, filtro),
    )
    registrar_secao(SECAO_DOS_RESULTADOS, resumir(filtro, verificacao, taxa_hz, maximo_de_coeficientes))
    for caminho in caminhos:
        print(f"Figura salva em {caminho}")


def mostrar_comparacao_de_janelas(mascara: MascaraDoFiltro, taxa_hz: float, maximo: int) -> None:
    print(f"Janelas clássicas para transição de {mascara.largura_da_transicao_hz:.0f} Hz "
          f"(exigência: {mascara.atenuacao_minima_db:.0f} dB e N <= {maximo}):")
    for janela in JANELAS_CLASSICAS:
        necessario = janela.coeficientes_necessarios(mascara.largura_da_transicao_hz, taxa_hz)
        situacao = veredito(janela.atenuacao_db, necessario, mascara, maximo)
        print(f"  {janela.nome:<10} {janela.atenuacao_db:>3.0f} dB  N ~ {necessario:>4}  -> {situacao}")


def veredito(atenuacao_db: float, necessario: int, mascara: MascaraDoFiltro, maximo: int) -> str:
    if atenuacao_db < mascara.atenuacao_minima_db:
        return "atenuação insuficiente"
    if necessario > maximo:
        return "N grande demais para o arquivo"
    return "viável"


def mostrar_projeto(filtro: FiltroFIR, verificacao: VerificacaoDaMascara, taxa_hz: float, estimativa: int) -> None:
    print(f"\nKaiser: estimativa N = {estimativa}, menor N que atende = {filtro.numero_de_coeficientes}")
    print(f"  beta = {filtro.beta_de_kaiser:.3f}, corte = {filtro.frequencia_de_corte_hz:.0f} Hz")
    print(f"  atraso = {filtro.atraso_amostras} amostras ({filtro.atraso_amostras / taxa_hz * MS_POR_S:.2f} ms)")
    print(f"  multiplicações por amostra = {filtro.multiplicacoes_por_amostra} (simetria) "
          f"ou {filtro.numero_de_coeficientes}")
    print(f"  ondulação na passagem = {verificacao.ondulacao_na_passagem_db:.3f} dB, "
          f"atenuação na rejeição = {verificacao.atenuacao_na_rejeicao_db:.2f} dB")
    print(f"  máscara atendida: {'SIM' if verificacao.atende else 'NÃO'}\n")


def desenhar_modulo(resposta: RespostaEmFrequencia, mascara: MascaraDoFiltro):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    trecho = resposta.restrita_a(FREQUENCIA_MAXIMA_DO_MODULO_HZ)
    eixo.plot(trecho.frequencias_hz / HZ_POR_KHZ, trecho.modulo_db, color=COR_DA_CURVA)
    tracejar_mascara_da_rejeicao(eixo, mascara)
    eixo.set_xlim(0, FREQUENCIA_MAXIMA_DO_MODULO_HZ / HZ_POR_KHZ)
    eixo.set_ylim(PISO_DO_MODULO_DB, TETO_DO_MODULO_DB)
    eixo.set_xlabel("Frequência (kHz)")
    eixo.set_ylabel("|H| (dB)")
    eixo.set_title("Módulo do FIR sobre a máscara")
    return salvar_figura(figura, "fir_modulo.png")


def tracejar_mascara_da_rejeicao(eixo, mascara: MascaraDoFiltro) -> None:
    """Borda da região proibida em tracejado, no mesmo estilo dos limites da passagem."""
    inicio_khz = mascara.inicio_da_rejeicao_hz / HZ_POR_KHZ
    limite_db = -mascara.atenuacao_minima_db
    eixo.plot([inicio_khz, inicio_khz, FREQUENCIA_MAXIMA_DO_MODULO_HZ / HZ_POR_KHZ],
              [TETO_DO_MODULO_DB, limite_db, limite_db],
              color=COR_DO_TEXTO, linestyle="--", linewidth=0.8)
    centro_khz = (mascara.inicio_da_rejeicao_hz + FREQUENCIA_MAXIMA_DO_MODULO_HZ) / 2 / HZ_POR_KHZ
    eixo.text(centro_khz, limite_db + 2,
              f"máscara: ganho máximo de −{mascara.atenuacao_minima_db:.0f} dB a partir de "
              f"{mascara.inicio_da_rejeicao_hz:.0f} Hz",
              ha="center", va="bottom", fontsize=8, color=COR_DO_TEXTO)


def desenhar_passagem(resposta: RespostaEmFrequencia, mascara: MascaraDoFiltro):
    """Faixa de passagem ampliada, onde a ondulação fica visível."""
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    passagem = resposta.restrita_a(mascara.fim_da_passagem_hz)
    limite_db = mascara.ondulacao_maxima_db / 2
    eixo.plot(passagem.frequencias_hz, passagem.modulo_db, color=COR_DA_CURVA)
    for borda_db in (limite_db, -limite_db):
        eixo.axhline(borda_db, color=COR_DO_TEXTO, linestyle="--", linewidth=0.8)
    eixo.text(mascara.fim_da_passagem_hz / 2, limite_db * 1.1, f"limites de ±{numero_com_virgula(limite_db, 2)} dB",
              ha="center", va="bottom", fontsize=8, color=COR_DO_TEXTO)
    eixo.set_xlim(0, mascara.fim_da_passagem_hz)
    eixo.set_ylim(-2 * limite_db, 2 * limite_db)
    eixo.set_xlabel("Frequência (Hz)")
    eixo.set_ylabel("|H| (dB)")
    eixo.set_title(f"Faixa de passagem do FIR (0 a {mascara.fim_da_passagem_hz:.0f} Hz)")
    return salvar_figura(figura, "fir_passagem.png")


def desenhar_fase(resposta: RespostaEmFrequencia, mascara: MascaraDoFiltro):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    trecho = resposta.restrita_a(FREQUENCIA_MAXIMA_DA_FASE_HZ)
    sombrear_passagem(eixo, mascara)
    eixo.plot(trecho.frequencias_hz, trecho.fase_rad, color=COR_DA_CURVA)
    eixo.set_xlim(0, FREQUENCIA_MAXIMA_DA_FASE_HZ)
    eixo.set_xlabel("Frequência (Hz)")
    eixo.set_ylabel("Fase (rad)")
    eixo.set_title("Fase do FIR")
    return salvar_figura(figura, "fir_fase.png")


def desenhar_atraso_de_grupo(resposta: RespostaEmFrequencia, mascara: MascaraDoFiltro, filtro: FiltroFIR):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    trecho = resposta.restrita_a(FREQUENCIA_MAXIMA_DA_FASE_HZ)
    sombrear_passagem(eixo, mascara)
    eixo.plot(trecho.frequencias_hz, trecho.atraso_de_grupo_amostras, color=COR_DA_CURVA)
    milissegundos = filtro.atraso_amostras / resposta.taxa_de_amostragem_hz * MS_POR_S
    eixo.text(FREQUENCIA_MAXIMA_DA_FASE_HZ / 2, filtro.atraso_amostras + MARGEM_DO_ATRASO_AMOSTRAS / 3,
              f"(N − 1)/2 = {filtro.atraso_amostras} amostras = {numero_com_virgula(milissegundos, 2)} ms",
              ha="center", va="bottom", fontsize=8, color=COR_DO_TEXTO)
    eixo.set_xlim(0, FREQUENCIA_MAXIMA_DA_FASE_HZ)
    eixo.set_ylim(filtro.atraso_amostras - MARGEM_DO_ATRASO_AMOSTRAS,
                  filtro.atraso_amostras + MARGEM_DO_ATRASO_AMOSTRAS)
    eixo.yaxis.set_major_locator(MaxNLocator(integer=True))
    eixo.set_xlabel("Frequência (Hz)")
    eixo.set_ylabel("τg (amostras)")
    eixo.set_title("Atraso de grupo do FIR")
    return salvar_figura(figura, "fir_atraso_de_grupo.png")


def sombrear_passagem(eixo, mascara: MascaraDoFiltro) -> None:
    eixo.axvspan(0, mascara.fim_da_passagem_hz, color=COR_DO_NOSSO_CANAL, alpha=0.12, linewidth=0)


def resumir(filtro: FiltroFIR, verificacao: VerificacaoDaMascara, taxa_hz: float, maximo: int) -> dict:
    transicao_hz = verificacao.mascara.largura_da_transicao_hz
    return {
        "figuras": ["figuras/fir_modulo.png", "figuras/fir_passagem.png",
                    "figuras/fir_fase.png", "figuras/fir_atraso_de_grupo.png"],
        "janela": "Kaiser",
        "numero_de_coeficientes": filtro.numero_de_coeficientes,
        "maximo_de_coeficientes_permitido": maximo,
        "beta_de_kaiser": round(filtro.beta_de_kaiser, 4),
        "frequencia_de_corte_hz": filtro.frequencia_de_corte_hz,
        "atraso_amostras": filtro.atraso_amostras,
        "atraso_ms": round(filtro.atraso_amostras / taxa_hz * MS_POR_S, 3),
        "multiplicacoes_por_amostra": filtro.numero_de_coeficientes,
        "multiplicacoes_por_amostra_com_simetria": filtro.multiplicacoes_por_amostra,
        "ondulacao_na_passagem_db": round(verificacao.ondulacao_na_passagem_db, 4),
        "atenuacao_na_rejeicao_db": round(verificacao.atenuacao_na_rejeicao_db, 2),
        "atende_a_mascara": verificacao.atende,
        "janelas_classicas": [
            {"nome": janela.nome, "atenuacao_db": janela.atenuacao_db,
             "coeficientes_necessarios": janela.coeficientes_necessarios(transicao_hz, taxa_hz)}
            for janela in JANELAS_CLASSICAS
        ],
    }


if __name__ == "__main__":
    main()
