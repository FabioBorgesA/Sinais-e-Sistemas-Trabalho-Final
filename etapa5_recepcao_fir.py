"""Etapa 5 do enunciado (ramo FIR): filtra v[n], demodula e recupera o texto.

Gera texto_decodificado.txt, bits_de_referencia.npy, figuras/fir_varredura_de_atraso.png,
figuras/fir_olho.png e a seção "recepcao_fir" de resultados.json.
Uso: python etapa5_recepcao_fir.py
"""
import numpy as np

from demodulador import SPS
from receptor.configuracao import ARQUIVO_DO_TEXTO_DECODIFICADO, ARQUIVO_DOS_BITS_DE_REFERENCIA
from receptor.fir import FiltroFIR
from receptor.graficos import COR_DA_CURVA, COR_DO_TEXTO, nova_figura, numero_com_virgula, salvar_figura
from receptor.projeto import carregar_dados_do_grupo, fir_adotado
from receptor.recepcao import (
    ResultadoDaRecepcao, abertura_do_olho, fator_q, fator_q_por_atraso, maior_atraso_suportado, receber,
    trechos_do_olho,
)
from receptor.resultados import registrar_secao

SECAO_DOS_RESULTADOS = "recepcao_fir"
ALTURA_DA_FIGURA_CM = 7.5
ALCANCE_DA_VARREDURA_AMOSTRAS = 24
OPACIDADE_DAS_CURVAS_DO_OLHO = 0.04


def main() -> None:
    dados = carregar_dados_do_grupo()
    filtro = fir_adotado(dados)
    filtrado = filtro.filtrar(dados.em_banda_base)
    resultado = receber(filtrado, filtro.atraso_amostras)
    bits_de_referencia = resultado.bits

    atrasos = atrasos_a_varrer(filtro.atraso_amostras, maior_atraso_suportado(len(filtrado)))
    fatores_q = fator_q_por_atraso(filtrado, atrasos, bits_de_referencia)

    mostrar_recepcao(resultado, filtro)
    mostrar_confirmacao_do_atraso(atrasos, fatores_q, filtro)
    salvar_entregaveis(resultado)
    caminhos = (
        desenhar_varredura_de_atraso(atrasos, fatores_q, filtro),
        desenhar_olho(filtrado, resultado, filtro),
    )
    registrar_secao(SECAO_DOS_RESULTADOS, resumir(resultado, filtro, atrasos, fatores_q))
    for caminho in caminhos:
        print(f"Figura salva em {caminho}")


def atrasos_a_varrer(atraso_teorico: int, maior_atraso: int) -> np.ndarray:
    """Vizinhança do atraso teórico, sem passar do que o demodulador aceita."""
    menor = atraso_teorico - ALCANCE_DA_VARREDURA_AMOSTRAS
    maior = min(atraso_teorico + ALCANCE_DA_VARREDURA_AMOSTRAS, maior_atraso)
    return np.arange(menor, maior + 1)


def mostrar_recepcao(resultado: ResultadoDaRecepcao, filtro: FiltroFIR) -> None:
    print(f"FIR com N = {filtro.numero_de_coeficientes}, atraso (N - 1)/2 = {filtro.atraso_amostras} amostras\n")
    for numero, (texto, crc_ok) in enumerate(zip(resultado.textos, resultado.crc_ok, strict=True), start=1):
        print(f"Bloco {numero}: CRC {'OK    ' if crc_ok else 'FALHOU'} | {texto.rstrip()}")
    print(f"\nTodos os blocos corretos: {'SIM' if resultado.todos_os_blocos_corretos else 'NÃO'}")
    print(f"Fator Q = {fator_q(resultado.amostras_de_decisao, resultado.bits):.2f}, "
          f"abertura do olho = {abertura_do_olho(resultado.amostras_de_decisao, resultado.bits):.3f}")


def mostrar_confirmacao_do_atraso(atrasos: np.ndarray, fatores_q: np.ndarray, filtro: FiltroFIR) -> None:
    melhor = int(atrasos[np.argmax(fatores_q)])
    print(f"Varredura de atraso: melhor fator Q em {melhor} amostras "
          f"(teoria: {filtro.atraso_amostras}) -> {'confere' if melhor == filtro.atraso_amostras else 'NÃO confere'}\n")


def salvar_entregaveis(resultado: ResultadoDaRecepcao) -> None:
    ARQUIVO_DO_TEXTO_DECODIFICADO.write_text(resultado.mensagem.rstrip() + "\n", encoding="utf-8")
    np.save(ARQUIVO_DOS_BITS_DE_REFERENCIA, resultado.bits)
    print(f"Texto salvo em {ARQUIVO_DO_TEXTO_DECODIFICADO}")
    print(f"Bits de referência salvos em {ARQUIVO_DOS_BITS_DE_REFERENCIA}")


def desenhar_varredura_de_atraso(atrasos: np.ndarray, fatores_q: np.ndarray, filtro: FiltroFIR):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    eixo.plot(atrasos, fatores_q, color=COR_DA_CURVA, marker="o", markersize=3)
    eixo.axvline(filtro.atraso_amostras, color=COR_DO_TEXTO, linestyle="--", linewidth=0.8)
    eixo.text(filtro.atraso_amostras + 1, fatores_q.min(), f"(N − 1)/2 = {filtro.atraso_amostras}",
              ha="left", va="bottom", fontsize=8, color=COR_DO_TEXTO)
    eixo.set_xlabel("Atraso informado ao demodulador")
    eixo.set_ylabel("Fator Q")
    eixo.set_title("Escolha do atraso do FIR")
    return salvar_figura(figura, "fir_varredura_de_atraso.png")


def desenhar_olho(filtrado: np.ndarray, resultado: ResultadoDaRecepcao, filtro: FiltroFIR):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    amplitude_media = np.mean(np.abs(resultado.amostras_de_decisao))
    trechos = trechos_do_olho(filtrado, filtro.atraso_amostras) / amplitude_media
    tempo_em_simbolos = np.arange(-SPS, SPS + 1) / SPS
    eixo.plot(tempo_em_simbolos, trechos.T, color=COR_DA_CURVA, alpha=OPACIDADE_DAS_CURVAS_DO_OLHO, linewidth=0.6)
    eixo.axvline(0, color=COR_DO_TEXTO, linestyle="--", linewidth=0.8)
    eixo.axhline(0, color=COR_DO_TEXTO, linewidth=0.6)
    abertura = abertura_do_olho(resultado.amostras_de_decisao, resultado.bits)
    eixo.text(0.52, 0.53, f"abertura = {numero_com_virgula(abertura, 2)}", transform=eixo.transAxes,
              ha="left", va="bottom", fontsize=8, color=COR_DO_TEXTO)
    eixo.set_xlim(-1, 1)
    eixo.set_xlabel("Tempo em relação ao instante de decisão")
    eixo.set_ylabel("Amplitude normalizada")
    eixo.set_title("Diagrama de olho após o FIR")
    return salvar_figura(figura, "fir_olho.png")


def resumir(resultado: ResultadoDaRecepcao, filtro: FiltroFIR, atrasos: np.ndarray, fatores_q: np.ndarray) -> dict:
    return {
        "figuras": ["figuras/fir_varredura_de_atraso.png", "figuras/fir_olho.png"],
        "texto_decodificado": resultado.mensagem.rstrip(),
        "crc_ok": resultado.crc_ok,
        "atraso_amostras": filtro.atraso_amostras,
        "atraso_com_maior_fator_q": int(atrasos[np.argmax(fatores_q)]),
        "fator_q": round(fator_q(resultado.amostras_de_decisao, resultado.bits), 3),
        "abertura_do_olho": round(abertura_do_olho(resultado.amostras_de_decisao, resultado.bits), 4),
        "bits_de_referencia": "bits_de_referencia.npy",
    }


if __name__ == "__main__":
    main()
