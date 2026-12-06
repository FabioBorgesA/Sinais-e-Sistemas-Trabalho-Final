"""Etapa 3 do enunciado: especificação (máscara) do filtro passa-baixas.

Deduz fp, fr, ondulação e atenuação a partir dos dados do grupo, confere que a máscara
usada pelos filtros (receptor/mascara.py) é a deduzida e mostra o efeito dela sobre v[n].
Gera figuras/mascara_sobre_espectro.png e a seção "especificacao_da_mascara" de resultados.json.
Uso: python etapa3_especificacao_da_mascara.py
"""
import numpy as np

from receptor.especificacao import TAXA_DE_ERRO_ALVO, EspecificacaoDaMascara, especificar_mascara
from receptor.espectro import Espectro, estimar_espectro
from receptor.graficos import (
    COR_DA_CURVA, COR_DO_NOSSO_CANAL, COR_DO_TEXTO, COR_DOS_OUTROS_CANAIS, nova_figura, salvar_figura,
)
from receptor.mascara import MASCARA
from receptor.projeto import carregar_dados_do_grupo
from receptor.resultados import registrar_secao

SECAO_DOS_RESULTADOS = "especificacao_da_mascara"
NOME_DA_FIGURA = "mascara_sobre_espectro.png"
ALTURA_DA_FIGURA_CM = 7.5
FREQUENCIA_MAXIMA_EXIBIDA_HZ = 3000
FOLGA_ACIMA_DO_PICO_DB = 12
PISO_DO_GRAFICO_DB = -150  # espaço livre embaixo para a legenda
SEM_ESPECIFICACAO = np.nan  # na transição a máscara não impõe ganho


class ErroMascaraDesatualizada(RuntimeError):
    """receptor/mascara.py não corresponde mais à dedução feita com os dados."""


def main() -> None:
    dados = carregar_dados_do_grupo()
    espectro = estimar_espectro(dados.em_banda_base, dados.taxa_de_amostragem_hz)
    especificacao = especificar_mascara(dados.parametros, espectro, dados.maximo_de_coeficientes_fir)

    exigir_mascara_atualizada(especificacao)
    mostrar_justificativa(especificacao, dados.maximo_de_coeficientes_fir)
    caminho = desenhar_mascara_sobre_espectro(espectro, especificacao)
    registrar_secao(SECAO_DOS_RESULTADOS, resumir(especificacao, dados.maximo_de_coeficientes_fir))
    print(f"Figura salva em {caminho}")


def exigir_mascara_atualizada(especificacao: EspecificacaoDaMascara) -> None:
    if especificacao.mascara != MASCARA:
        raise ErroMascaraDesatualizada(
            f"A dedução deu {especificacao.mascara}, mas receptor/mascara.py tem {MASCARA}. Atualize MASCARA.")


def mostrar_justificativa(especificacao: EspecificacaoDaMascara, maximo_de_coeficientes: int) -> None:
    e = especificacao
    print(f"Fim da passagem      fp = {e.fim_da_passagem_hz:.0f} Hz   (borda do nosso canal, (1 + beta) Rs / 2)")
    print(f"Início da rejeição   fr = {e.inicio_da_rejeicao_hz:.0f} Hz   (borda do vizinho, espaçamento - meia banda)")
    print(f"Transição               = {e.inicio_da_rejeicao_hz - e.fim_da_passagem_hz:.0f} Hz")
    print(f"Ondulação máxima        = {e.ondulacao_maxima_db} dB pico a pico "
          f"(variação de amplitude de {100 * e.variacao_de_amplitude_na_passagem:.1f} %)")
    print("\nAtenuação na rejeição:")
    linhas = (
        ("interferência dos vizinhos acima do nosso canal", e.interferencia_acima_do_nosso_db),
        (f"+ relação exigida pelo BPSK para BER {TAXA_DE_ERRO_ALVO:.0e}", e.relacao_necessaria_db),
        ("= mínimo necessário", e.atenuacao_minima_necessaria_db),
        (f"máximo viável (Kaiser com N = {maximo_de_coeficientes})", e.atenuacao_maxima_viavel_db),
        ("escolhida (maior múltiplo de 5 dB viável)", e.atenuacao_escolhida_db),
        ("folga sobre o mínimo", e.folga_sobre_o_minimo_db),
        ("relação sinal-interferência após o filtro", e.relacao_sinal_interferencia_apos_filtro_db),
    )
    for rotulo, valor_db in linhas:
        print(f"  {rotulo:<48} {valor_db:5.1f} dB")
    print()


def desenhar_mascara_sobre_espectro(espectro: Espectro, especificacao: EspecificacaoDaMascara):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    exibidas = espectro.frequencias_hz <= FREQUENCIA_MAXIMA_EXIBIDA_HZ
    frequencias_hz = espectro.frequencias_hz[exibidas]
    antes_db = espectro.densidade_db[exibidas]
    depois_db = antes_db + ganho_da_mascara_db(frequencias_hz, especificacao)

    sombrear_faixas(eixo, especificacao)
    eixo.plot(frequencias_hz, antes_db, color=COR_DA_CURVA, label="antes do filtro")
    eixo.plot(frequencias_hz, depois_db, color=COR_DO_NOSSO_CANAL, linestyle="--",
              label=f"após um filtro no limite da máscara (−{especificacao.atenuacao_escolhida_db:.0f} dB na rejeição)")
    rotular_faixas(eixo, especificacao, antes_db.max())
    eixo.set_xlim(0, FREQUENCIA_MAXIMA_EXIBIDA_HZ)
    eixo.set_ylim(PISO_DO_GRAFICO_DB, antes_db.max() + FOLGA_ACIMA_DO_PICO_DB)
    eixo.set_xlabel("Frequência (Hz)")
    eixo.set_ylabel("Densidade (dB/Hz)")
    eixo.set_title("Máscara do filtro sobre o espectro de v[n]")
    eixo.legend(loc="lower left", fontsize=7, frameon=False, ncols=2)
    return salvar_figura(figura, NOME_DA_FIGURA)


def ganho_da_mascara_db(frequencias_hz: np.ndarray, especificacao: EspecificacaoDaMascara) -> np.ndarray:
    """0 dB na passagem, −atenuação na rejeição, sem valor na transição."""
    ganho_db = np.full(frequencias_hz.shape, SEM_ESPECIFICACAO)
    ganho_db[frequencias_hz <= especificacao.fim_da_passagem_hz] = 0.0
    ganho_db[frequencias_hz >= especificacao.inicio_da_rejeicao_hz] = -especificacao.atenuacao_escolhida_db
    return ganho_db


def sombrear_faixas(eixo, especificacao: EspecificacaoDaMascara) -> None:
    eixo.axvspan(0, especificacao.fim_da_passagem_hz, color=COR_DO_NOSSO_CANAL, alpha=0.12, linewidth=0)
    eixo.axvspan(especificacao.inicio_da_rejeicao_hz, FREQUENCIA_MAXIMA_EXIBIDA_HZ,
                 color=COR_DOS_OUTROS_CANAIS, alpha=0.12, linewidth=0)


def rotular_faixas(eixo, especificacao: EspecificacaoDaMascara, pico_db: float) -> None:
    altura_db = pico_db + FOLGA_ACIMA_DO_PICO_DB / 2
    centro_da_rejeicao_hz = (especificacao.inicio_da_rejeicao_hz + FREQUENCIA_MAXIMA_EXIBIDA_HZ) / 2
    for posicao_hz, texto in (
        (especificacao.fim_da_passagem_hz / 2, f"passagem\n0 a {especificacao.fim_da_passagem_hz:.0f} Hz"),
        (centro_da_rejeicao_hz, f"rejeição a partir de {especificacao.inicio_da_rejeicao_hz:.0f} Hz"),
    ):
        eixo.text(posicao_hz, altura_db, texto, ha="center", va="center", fontsize=8, color=COR_DO_TEXTO)


def resumir(especificacao: EspecificacaoDaMascara, maximo_de_coeficientes: int) -> dict:
    e = especificacao
    return {
        "figura": f"figuras/{NOME_DA_FIGURA}",
        "fim_da_passagem_hz": e.fim_da_passagem_hz,
        "inicio_da_rejeicao_hz": e.inicio_da_rejeicao_hz,
        "largura_da_transicao_hz": e.inicio_da_rejeicao_hz - e.fim_da_passagem_hz,
        "ondulacao_maxima_db": e.ondulacao_maxima_db,
        "variacao_de_amplitude_na_passagem_percentual": round(100 * e.variacao_de_amplitude_na_passagem, 2),
        "interferencia_acima_do_nosso_db": round(e.interferencia_acima_do_nosso_db, 2),
        "taxa_de_erro_alvo": TAXA_DE_ERRO_ALVO,
        "relacao_necessaria_para_o_bpsk_db": round(e.relacao_necessaria_db, 2),
        "atenuacao_minima_necessaria_db": round(e.atenuacao_minima_necessaria_db, 2),
        "maximo_de_coeficientes_fir": maximo_de_coeficientes,
        "atenuacao_maxima_viavel_db": round(e.atenuacao_maxima_viavel_db, 2),
        "atenuacao_escolhida_db": e.atenuacao_escolhida_db,
        "folga_sobre_o_minimo_db": round(e.folga_sobre_o_minimo_db, 2),
        "relacao_sinal_interferencia_apos_filtro_db": round(e.relacao_sinal_interferencia_apos_filtro_db, 2),
    }


if __name__ == "__main__":
    main()
