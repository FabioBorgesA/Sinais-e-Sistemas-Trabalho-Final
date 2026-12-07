"""Executa todo o projeto a partir de dados/canal_G07.csv e dados/parametros_G07.txt.

Gera as figuras em figuras/, os números em resultados.json, o texto em
texto_decodificado.txt e os bits corretos em bits_de_referencia.npy.
Uso: python main.py
"""
import sys
import time

import etapa1_analise_espectral
import etapa2_translacao
import etapa3_especificacao_da_mascara
import etapa4a_projeto_fir
import etapa4b_projeto_iir
import etapa5_recepcao_iir
import etapa5_recepcao_fir
import etapa6_estudo_de_ordem_iir
import etapa6_estudo_de_ordem_fir

# A etapa 5 do IIR e os estudos de ordem usam a referência produzida pela recepção FIR.
ETAPAS = (
    ("Etapa 1 - análise espectral de r[n]", etapa1_analise_espectral.main),
    ("Etapa 2 - translação para a banda base", etapa2_translacao.main),
    ("Etapa 3 - especificação da máscara", etapa3_especificacao_da_mascara.main),
    ("Etapa 4a - projeto do FIR", etapa4a_projeto_fir.main),
    ("Etapa 4b - projeto do IIR", etapa4b_projeto_iir.main),
    ("Etapa 5 - recepção com o FIR", etapa5_recepcao_fir.main),
    ("Etapa 5 - recepção com o IIR", etapa5_recepcao_iir.main),
    ("Etapa 6 - estudo de ordem do FIR", etapa6_estudo_de_ordem_fir.main),
    ("Etapa 6 - estudo de ordem do IIR", etapa6_estudo_de_ordem_iir.main),
)


def main() -> None:
    usar_utf8_no_terminal()
    inicio = time.perf_counter()
    for titulo, executar in ETAPAS:
        anunciar(titulo)
        executar()
    print(f"\nConcluído em {time.perf_counter() - inicio:.1f} s.")


def usar_utf8_no_terminal() -> None:
    """O terminal do Windows nem sempre usa UTF-8; sem isso, acentos podem quebrar a execução."""
    sys.stdout.reconfigure(encoding="utf-8")


def anunciar(titulo: str) -> None:
    print(f"\n{'=' * 70}\n{titulo}\n{'=' * 70}")


if __name__ == "__main__":
    main()
