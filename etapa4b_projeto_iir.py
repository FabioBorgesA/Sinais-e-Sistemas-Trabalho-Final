"""Etapa 4b: projeta o IIR elíptico e gera as figuras de resposta."""
from pathlib import Path

from receptor.graficos import (
    COR_DA_CURVA,
    COR_DO_NOSSO_CANAL,
    COR_DO_TEXTO,
    nova_figura,
    salvar_figura,
)
from receptor.iir import ordens_minimas_por_familia
from receptor.mascara import MASCARA, MascaraDoFiltro
from receptor.projeto import carregar_dados_do_grupo, iir_adotado
from receptor.resposta import (
    RespostaEmFrequencia,
    VerificacaoDaMascara,
    resposta_de_secoes,
    verificar_mascara,
)
from receptor.resultados import registrar_secao

SECAO_PROJETO = "projeto_iir"
ALTURA_DA_FIGURA_CM = 7.5
FREQUENCIA_MAXIMA_DO_MODULO_HZ = 4000
FREQUENCIA_MAXIMA_DA_FASE_HZ = 800
FREQUENCIA_MAXIMA_DO_ATRASO_HZ = 800
HZ_POR_KHZ = 1000
PISO_DO_MODULO_DB = -90
TETO_DO_MODULO_DB = 5


def main() -> None:
    dados = carregar_dados_do_grupo()
    mascara = MASCARA
    filtro = iir_adotado(dados)
    resposta = resposta_de_secoes(filtro.secoes, dados.taxa_de_amostragem_hz)
    verificacao = verificar_mascara(resposta, mascara)
    if not verificacao.atende:
        raise RuntimeError("O filtro IIR projetado não atende à máscara definida.")

    ordens = ordens_minimas_por_familia(mascara, dados.taxa_de_amostragem_hz)
    mostrar_projeto(filtro.ordem, len(filtro.secoes), filtro.multiplicacoes_por_amostra, verificacao, ordens)
    caminhos = (
        desenhar_modulo(resposta, mascara),
        desenhar_passagem(resposta, mascara),
        desenhar_fase(resposta, mascara),
        desenhar_atraso_de_grupo(resposta, mascara, filtro.ordem),
    )
    registrar_secao(SECAO_PROJETO, resumir_projeto(
        filtro.ordem, len(filtro.secoes), filtro.multiplicacoes_por_amostra, verificacao, ordens, caminhos
    ))
    for caminho in caminhos:
        print(f"Figura salva em {caminho}")


def mostrar_projeto(
    ordem: int,
    quantidade_de_secoes: int,
    multiplicacoes_por_amostra: int,
    verificacao: VerificacaoDaMascara,
    ordens: dict[str, int],
) -> None:
    print(f"Ordens mínimas por família: {ordens}")
    print(f"IIR elíptico: ordem {ordem}, {quantidade_de_secoes} seções SOS")
    print(f"  ondulação na passagem = {verificacao.ondulacao_na_passagem_db:.3f} dB")
    print(f"  atenuação na rejeição = {verificacao.atenuacao_na_rejeicao_db:.2f} dB")
    print(f"  multiplicações por amostra = {multiplicacoes_por_amostra}")
    print(f"  máscara atendida: {'SIM' if verificacao.atende else 'NÃO'}\n")


def desenhar_modulo(resposta: RespostaEmFrequencia, mascara: MascaraDoFiltro) -> Path:
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    trecho = resposta.restrita_a(FREQUENCIA_MAXIMA_DO_MODULO_HZ)
    eixo.plot(trecho.frequencias_hz / HZ_POR_KHZ, trecho.modulo_db, color=COR_DA_CURVA)
    frequencia_maxima_khz = FREQUENCIA_MAXIMA_DO_MODULO_HZ / HZ_POR_KHZ
    inicio_rejeicao_khz = mascara.inicio_da_rejeicao_hz / HZ_POR_KHZ
    limite_db = -mascara.atenuacao_minima_db
    eixo.plot(
        [inicio_rejeicao_khz, inicio_rejeicao_khz, frequencia_maxima_khz],
        [TETO_DO_MODULO_DB, limite_db, limite_db],
        color=COR_DO_TEXTO,
        linestyle="--",
        linewidth=0.8,
    )
    eixo.text(
        (mascara.inicio_da_rejeicao_hz + FREQUENCIA_MAXIMA_DO_MODULO_HZ) / (2 * HZ_POR_KHZ),
        limite_db + 2,
        f"máscara: ganho máximo de −{mascara.atenuacao_minima_db:.0f} dB a partir de "
        f"{mascara.inicio_da_rejeicao_hz:.0f} Hz",
        ha="center",
        va="bottom",
        fontsize=8,
        color=COR_DO_TEXTO,
    )
    eixo.set_xlim(0, frequencia_maxima_khz)
    eixo.set_ylim(PISO_DO_MODULO_DB, TETO_DO_MODULO_DB)
    eixo.set_xlabel("Frequência (kHz)")
    eixo.set_ylabel("|H| (dB)")
    eixo.set_title("Módulo do IIR sobre a máscara")
    return salvar_figura(figura, "iir_modulo.png")


def desenhar_passagem(resposta: RespostaEmFrequencia, mascara: MascaraDoFiltro) -> Path:
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    passagem = resposta.restrita_a(mascara.fim_da_passagem_hz)
    eixo.plot(passagem.frequencias_hz, passagem.modulo_db, color=COR_DA_CURVA)
    eixo.axhline(0, color=COR_DO_TEXTO, linestyle="--")
    eixo.axhline(-mascara.ondulacao_maxima_db, color=COR_DO_TEXTO, linestyle="--")
    eixo.set_xlim(0, mascara.fim_da_passagem_hz)
    eixo.set_ylim(-1.2 * mascara.ondulacao_maxima_db, 0.2 * mascara.ondulacao_maxima_db)
    eixo.set_xlabel("Frequência (Hz)")
    eixo.set_ylabel("|H| (dB)")
    eixo.set_title("Faixa de passagem do IIR")
    return salvar_figura(figura, "iir_passagem.png")


def desenhar_fase(resposta: RespostaEmFrequencia, mascara: MascaraDoFiltro) -> Path:
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    trecho = resposta.restrita_a(FREQUENCIA_MAXIMA_DA_FASE_HZ)
    sombrear_passagem(eixo, mascara)
    eixo.plot(trecho.frequencias_hz, trecho.fase_rad, color=COR_DA_CURVA)
    eixo.set_xlim(0, FREQUENCIA_MAXIMA_DA_FASE_HZ)
    eixo.set_xlabel("Frequência (Hz)")
    eixo.set_ylabel("Fase (rad)")
    eixo.set_title("Fase do IIR")
    return salvar_figura(figura, "iir_fase.png")


def desenhar_atraso_de_grupo(
    resposta: RespostaEmFrequencia, mascara: MascaraDoFiltro, ordem: int
) -> Path:
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    trecho = resposta.restrita_a(FREQUENCIA_MAXIMA_DO_ATRASO_HZ)
    sombrear_passagem(eixo, mascara)
    eixo.plot(trecho.frequencias_hz, trecho.atraso_de_grupo_amostras, color=COR_DA_CURVA)
    eixo.set_xlim(0, FREQUENCIA_MAXIMA_DO_ATRASO_HZ)
    eixo.set_xlabel("Frequência (Hz)")
    eixo.set_ylabel("τg (amostras)")
    eixo.set_title(f"Atraso de grupo do IIR (ordem {ordem})")
    return salvar_figura(figura, "iir_atraso_grupo.png")


def sombrear_passagem(eixo, mascara: MascaraDoFiltro) -> None:
    eixo.axvspan(0, mascara.fim_da_passagem_hz, color=COR_DO_NOSSO_CANAL, alpha=0.12, linewidth=0)


def resumir_projeto(
    ordem: int,
    quantidade_de_secoes: int,
    multiplicacoes_por_amostra: int,
    verificacao: VerificacaoDaMascara,
    ordens: dict[str, int],
    caminhos: tuple[Path, ...],
) -> dict:
    return {
        "figuras": [f"figuras/{caminho.name}" for caminho in caminhos],
        "familias_ordens_minimas": ordens,
        "familia": "eliptico",
        "ordem": ordem,
        "secoes_sos": quantidade_de_secoes,
        "multiplicacoes_por_amostra": multiplicacoes_por_amostra,
        "ondulacao_na_passagem_db": round(verificacao.ondulacao_na_passagem_db, 4),
        "atenuacao_na_rejeicao_db": round(verificacao.atenuacao_na_rejeicao_db, 2),
        "atende_a_mascara": verificacao.atende,
    }


if __name__ == "__main__":
    main()
