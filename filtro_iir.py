"""Etapas 4b, 5 e 6 do receptor usando filtro IIR elíptico em SOS.

Uso: python filtro_iir.py após a recepção FIR ter gerado bits_de_referencia.npy.
"""
import numpy as np

from receptor.configuracao import ARQUIVO_DOS_BITS_DE_REFERENCIA
from receptor.estudo_de_ordem import PontoDoEstudo, avaliar_ponto, maior_que_falha, menor_que_funciona
from receptor.graficos import (
    COR_DA_CURVA,
    COR_DO_NOSSO_CANAL,
    COR_DO_TEXTO,
    nova_figura,
    salvar_figura,
)
from receptor.iir import (
    FiltroIIR,
    ordens_minimas_por_familia,
    projetar_iir_eliptico,
    projetar_iir_eliptico_de_ordem,
)
from receptor.mascara import MASCARA_PROVISORIA, MascaraDoFiltro
from receptor.projeto import DadosDoGrupo, carregar_dados_do_grupo
from receptor.recepcao import (
    fator_q_por_atraso,
    maior_atraso_suportado,
    receber,
    taxa_de_erro_de_bit,
)
from receptor.resposta import (
    RespostaEmFrequencia,
    VerificacaoDaMascara,
    resposta_de_secoes,
    verificar_mascara,
)
from receptor.resultados import registrar_secao

SECAO_PROJETO = "projeto_iir"
SECAO_RECEPCAO = "recepcao_iir"
SECAO_ESTUDO = "estudo_de_ordem_iir"
ALTURA_DA_FIGURA_CM = 7.5
FREQUENCIA_MAXIMA_DO_MODULO_HZ = 4000
FREQUENCIA_MAXIMA_DA_FASE_HZ = 2500
FREQUENCIA_MAXIMA_DO_ATRASO_HZ = 1500
FAIXA_UTIL_DO_ATRASO_HZ = 300
RAIO_DA_BUSCA_DE_ATRASO = 24
HZ_POR_KHZ = 1000
MS_POR_S = 1000


def main() -> None:
    projetar_e_gerar_graficos()
    receber_com_iir()
    estudar_ordem_iir()


def projetar_e_gerar_graficos() -> None:
    dados = carregar_dados_do_grupo()
    mascara = MASCARA_PROVISORIA
    filtro = projetar_iir_eliptico(mascara, dados.taxa_de_amostragem_hz)
    resposta = resposta_de_secoes(filtro.secoes, dados.taxa_de_amostragem_hz)
    verificacao = verificar_mascara(resposta, mascara)
    if not verificacao.atende:
        raise RuntimeError("O filtro IIR projetado não atende à máscara definida.")

    ordens = ordens_minimas_por_familia(mascara, dados.taxa_de_amostragem_hz)
    mostrar_projeto(filtro, verificacao, ordens)
    caminhos = (
        desenhar_modulo(resposta, mascara),
        desenhar_passagem(resposta, mascara),
        desenhar_fase(resposta, mascara),
        desenhar_atraso_de_grupo(resposta, filtro),
    )
    registrar_secao(SECAO_PROJETO, resumir_projeto(filtro, verificacao, ordens, caminhos))
    for caminho in caminhos:
        print(f"Figura salva em {caminho}")


def receber_com_iir() -> None:
    if not ARQUIVO_DOS_BITS_DE_REFERENCIA.exists():
        raise FileNotFoundError(
            f"{ARQUIVO_DOS_BITS_DE_REFERENCIA} não existe; execute primeiro etapa5_recepcao_fir.py."
        )
    dados = carregar_dados_do_grupo()
    filtro = projetar_iir_eliptico(MASCARA_PROVISORIA, dados.taxa_de_amostragem_hz)
    bits_de_referencia = np.load(ARQUIVO_DOS_BITS_DE_REFERENCIA)
    resposta = resposta_de_secoes(filtro.secoes, dados.taxa_de_amostragem_hz)
    filtrado = filtro.filtrar(dados.em_banda_base)
    atraso_medio, atrasos, fatores_q = calibrar_atraso(
        filtrado, resposta, bits_de_referencia, len(dados.sinal_recebido)
    )
    atraso = int(atrasos[np.argmax(fatores_q)])
    resultado = receber(filtrado, atraso)
    ber = taxa_de_erro_de_bit(resultado.bits, bits_de_referencia)

    mostrar_recepcao(resultado, filtro, atraso, atraso_medio, ber)
    caminho = desenhar_varredura_de_atraso(atrasos, fatores_q, atraso)
    registrar_secao(SECAO_RECEPCAO, resumir_recepcao(resultado, atraso, atraso_medio, ber, caminho))
    print(f"Figura salva em {caminho}")


def estudar_ordem_iir() -> None:
    if not ARQUIVO_DOS_BITS_DE_REFERENCIA.exists():
        raise FileNotFoundError(
            f"{ARQUIVO_DOS_BITS_DE_REFERENCIA} não existe; execute primeiro etapa5_recepcao_fir.py."
        )
    dados = carregar_dados_do_grupo()
    filtro_adotado = projetar_iir_eliptico(MASCARA_PROVISORIA, dados.taxa_de_amostragem_hz)
    bits_de_referencia = np.load(ARQUIVO_DOS_BITS_DE_REFERENCIA)
    pontos = [
        avaliar_ordem(ordem, filtro_adotado, dados, bits_de_referencia)
        for ordem in range(filtro_adotado.ordem, 0, -1)
    ]
    minimo = menor_que_funciona(pontos)
    falha = maior_que_falha(pontos)
    adotado = next(ponto for ponto in pontos if ponto.tamanho == filtro_adotado.ordem)

    mostrar_estudo(minimo, falha, adotado)
    caminhos = (
        desenhar_taxa_de_erro(pontos, minimo, filtro_adotado.ordem),
        desenhar_fator_q(pontos, minimo, filtro_adotado.ordem),
    )
    registrar_secao(SECAO_ESTUDO, resumir_estudo(pontos, minimo, falha, adotado, caminhos))
    for caminho in caminhos:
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
    verificacao = verificar_mascara(resposta, MASCARA_PROVISORIA)
    return avaliar_ponto(
        ordem,
        filtrado,
        atraso,
        bits_de_referencia,
        verificacao,
    )


def mostrar_projeto(
    filtro: FiltroIIR, verificacao: VerificacaoDaMascara, ordens: dict[str, int]
) -> None:
    print(f"Ordens mínimas por família: {ordens}")
    print(f"IIR elíptico: ordem {filtro.ordem}, {len(filtro.secoes)} seções SOS")
    print(f"  ondulação na passagem = {verificacao.ondulacao_na_passagem_db:.3f} dB")
    print(f"  atenuação na rejeição = {verificacao.atenuacao_na_rejeicao_db:.2f} dB")
    print(f"  multiplicações por amostra = {filtro.multiplicacoes_por_amostra}")
    print(f"  máscara atendida: {'SIM' if verificacao.atende else 'NÃO'}\n")


def desenhar_modulo(resposta: RespostaEmFrequencia, mascara: MascaraDoFiltro):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    trecho = resposta.restrita_a(FREQUENCIA_MAXIMA_DO_MODULO_HZ)
    eixo.plot(trecho.frequencias_hz / HZ_POR_KHZ, trecho.modulo_db, color=COR_DA_CURVA)
    eixo.axvspan(
        0,
        mascara.fim_da_passagem_hz / HZ_POR_KHZ,
        color=COR_DO_NOSSO_CANAL,
        alpha=0.12,
    )
    eixo.axvline(mascara.fim_da_passagem_hz / HZ_POR_KHZ, color=COR_DO_TEXTO, linestyle="--")
    eixo.axvline(mascara.inicio_da_rejeicao_hz / HZ_POR_KHZ, color=COR_DO_TEXTO, linestyle="--")
    eixo.axhline(-mascara.atenuacao_minima_db, color=COR_DO_TEXTO, linestyle="--")
    eixo.set_xlim(0, FREQUENCIA_MAXIMA_DO_MODULO_HZ / HZ_POR_KHZ)
    eixo.set_ylim(-90, 5)
    eixo.set_xlabel("Frequência (kHz)")
    eixo.set_ylabel("|H| (dB)")
    eixo.set_title("Módulo do IIR sobre a máscara")
    return salvar_figura(figura, "iir_modulo.png")


def desenhar_passagem(resposta: RespostaEmFrequencia, mascara: MascaraDoFiltro):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    passagem = resposta.restrita_a(mascara.fim_da_passagem_hz)
    limite_db = mascara.ondulacao_maxima_db / 2
    eixo.plot(passagem.frequencias_hz, passagem.modulo_db, color=COR_DA_CURVA)
    eixo.axhline(limite_db, color=COR_DO_TEXTO, linestyle="--")
    eixo.axhline(-limite_db, color=COR_DO_TEXTO, linestyle="--")
    eixo.set_xlim(0, mascara.fim_da_passagem_hz)
    eixo.set_ylim(-mascara.ondulacao_maxima_db, mascara.ondulacao_maxima_db)
    eixo.set_xlabel("Frequência (Hz)")
    eixo.set_ylabel("|H| (dB)")
    eixo.set_title("Faixa de passagem do IIR")
    return salvar_figura(figura, "iir_passagem.png")


def desenhar_fase(resposta: RespostaEmFrequencia, mascara: MascaraDoFiltro):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    trecho = resposta.restrita_a(FREQUENCIA_MAXIMA_DA_FASE_HZ)
    eixo.axvspan(0, mascara.fim_da_passagem_hz, color=COR_DO_NOSSO_CANAL, alpha=0.12)
    eixo.plot(trecho.frequencias_hz, trecho.fase_rad, color=COR_DA_CURVA)
    eixo.set_xlim(0, FREQUENCIA_MAXIMA_DA_FASE_HZ)
    eixo.set_xlabel("Frequência (Hz)")
    eixo.set_ylabel("Fase (rad)")
    eixo.set_title("Fase do IIR")
    return salvar_figura(figura, "iir_fase.png")


def desenhar_atraso_de_grupo(resposta: RespostaEmFrequencia, filtro: FiltroIIR):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    trecho = resposta.restrita_a(FREQUENCIA_MAXIMA_DO_ATRASO_HZ)
    eixo.axvspan(0, FAIXA_UTIL_DO_ATRASO_HZ, color=COR_DO_NOSSO_CANAL, alpha=0.12)
    eixo.plot(trecho.frequencias_hz, trecho.atraso_de_grupo_amostras, color=COR_DA_CURVA)
    eixo.set_xlim(0, FREQUENCIA_MAXIMA_DO_ATRASO_HZ)
    eixo.set_xlabel("Frequência (Hz)")
    eixo.set_ylabel("τg (amostras)")
    eixo.set_title(f"Atraso de grupo do IIR (ordem {filtro.ordem})")
    return salvar_figura(figura, "iir_atraso_grupo.png")


def desenhar_varredura_de_atraso(atrasos: np.ndarray, fatores_q: np.ndarray, atraso_escolhido: int):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    eixo.plot(atrasos, fatores_q, color=COR_DA_CURVA, marker="o", markersize=3)
    eixo.axvline(atraso_escolhido, color=COR_DO_TEXTO, linestyle="--")
    eixo.set_xlabel("Atraso informado ao demodulador (amostras)")
    eixo.set_ylabel("Fator Q")
    eixo.set_title("Calibração do atraso do IIR")
    return salvar_figura(figura, "iir_varredura_de_atraso.png")


def desenhar_taxa_de_erro(
    pontos: list[PontoDoEstudo], minimo: PontoDoEstudo, ordem_adotada: int
):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    com_erro = [ponto for ponto in pontos if ponto.taxa_de_erro > 0]
    eixo.semilogy(
        [ponto.tamanho for ponto in com_erro],
        [ponto.taxa_de_erro for ponto in com_erro],
        color=COR_DA_CURVA,
        marker="o",
        markersize=3,
    )
    eixo.axvline(minimo.tamanho, color=COR_DO_TEXTO, linestyle="--")
    eixo.axvline(ordem_adotada, color=COR_DA_CURVA, linestyle=":")
    eixo.set_xlabel("Ordem do filtro IIR")
    eixo.set_ylabel("Taxa de erro de bit")
    eixo.set_title("Taxa de erro de bit em função da ordem do IIR")
    return salvar_figura(figura, "iir_ber_ordem.png")


def desenhar_fator_q(pontos: list[PontoDoEstudo], minimo: PontoDoEstudo, ordem_adotada: int):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    eixo.plot([ponto.tamanho for ponto in pontos], [ponto.fator_q for ponto in pontos], color=COR_DA_CURVA)
    eixo.axvline(minimo.tamanho, color=COR_DO_TEXTO, linestyle="--")
    eixo.axvline(ordem_adotada, color=COR_DA_CURVA, linestyle=":")
    eixo.set_xlabel("Ordem do filtro IIR")
    eixo.set_ylabel("Fator Q")
    eixo.set_title("Qualidade das amostras de decisão em função da ordem")
    return salvar_figura(figura, "iir_fator_q_por_ordem.png")


def mostrar_recepcao(resultado, filtro: FiltroIIR, atraso: int, atraso_medio: float, ber: float) -> None:
    print(
        f"IIR elíptico ordem {filtro.ordem}: atraso de grupo médio = {atraso_medio:.2f} "
        f"amostras; atraso escolhido = {atraso} amostras"
    )
    for numero, (texto, crc_ok) in enumerate(zip(resultado.textos, resultado.crc_ok, strict=True), start=1):
        situacao = "OK" if crc_ok else "FALHOU"
        print(f"Bloco {numero}: CRC {situacao} | {texto.rstrip()}")
    print(f"BER contra o FIR: {ber:.6f}\n")


def mostrar_estudo(minimo: PontoDoEstudo, falha: PontoDoEstudo, adotado: PontoDoEstudo) -> None:
    print(f"Menor ordem com os três CRCs corretos: {minimo.tamanho}")
    print(f"Primeira ordem abaixo do mínimo que falha: {falha.tamanho}")
    print(f"Ordem adotada: {adotado.tamanho}; BER = {adotado.taxa_de_erro:.6f}\n")


def resumir_projeto(
    filtro: FiltroIIR,
    verificacao: VerificacaoDaMascara,
    ordens: dict[str, int],
    caminhos: tuple,
) -> dict:
    return {
        "figuras": [str(caminho.relative_to(caminho.parents[1])) for caminho in caminhos],
        "familias_ordens_minimas": ordens,
        "familia": "eliptico",
        "ordem": filtro.ordem,
        "secoes_sos": len(filtro.secoes),
        "multiplicacoes_por_amostra": filtro.multiplicacoes_por_amostra,
        "ondulacao_na_passagem_db": round(verificacao.ondulacao_na_passagem_db, 4),
        "atenuacao_na_rejeicao_db": round(verificacao.atenuacao_na_rejeicao_db, 2),
        "atende_a_mascara": verificacao.atende,
    }


def resumir_recepcao(resultado, atraso: int, atraso_medio: float, ber: float, caminho) -> dict:
    return {
        "figuras": [str(caminho.relative_to(caminho.parents[1]))],
        "texto_decodificado": resultado.mensagem.rstrip(),
        "crc_ok": resultado.crc_ok,
        "atraso_grupo_medio_0_300hz": round(atraso_medio, 3),
        "atraso_amostras": atraso,
        "ber_contra_fir": round(ber, 6),
    }


def resumir_estudo(
    pontos: list[PontoDoEstudo],
    minimo: PontoDoEstudo,
    falha: PontoDoEstudo,
    adotado: PontoDoEstudo,
    caminhos: tuple,
) -> dict:
    return {
        "figuras": [str(caminho.relative_to(caminho.parents[1])) for caminho in caminhos],
        "ordem_minima_funcional": minimo.tamanho,
        "ponto_de_falha_ordem": falha.tamanho,
        "ber_no_ponto_de_falha": round(falha.taxa_de_erro, 6),
        "ordem_adotada": adotado.tamanho,
        "margem_de_ordem": adotado.tamanho - minimo.tamanho,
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
