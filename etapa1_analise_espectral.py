"""Etapa 1 do enunciado: espectro do sinal recebido r[n] e potência de cada canal.

Gera figuras/espectro_r.png e a seção "analise_espectral" de resultados.json.
Uso: python etapa1_analise_espectral.py
"""
from receptor.analise_espectral import PotenciaDoCanal, medir_potencias_dos_canais, vizinho_mais_forte
from receptor.configuracao import caminho_do_sinal, caminho_dos_parametros
from receptor.espectro import Espectro, estimar_espectro
from receptor.graficos import (
    COR_DA_CURVA, COR_DO_NOSSO_CANAL, COR_DO_TEXTO, COR_DOS_OUTROS_CANAIS,
    nova_figura, numero_com_sinal, numero_com_virgula, salvar_figura,
)
from receptor.parametros import ParametrosDoGrupo, ler_parametros
from receptor.resultados import registrar_secao
from receptor.sinal import ler_sinal

NOME_DA_FIGURA = "espectro_r.png"
SECAO_DOS_RESULTADOS = "analise_espectral"
FREQUENCIA_MAXIMA_EXIBIDA_HZ = 14000
ALTURA_DA_FIGURA_CM = 7.5
FOLGA_ACIMA_DOS_PICOS_DB = 14
HZ_POR_KHZ = 1000


def main() -> None:
    parametros = ler_parametros(caminho_dos_parametros())
    espectro = estimar_espectro(ler_sinal(caminho_do_sinal()), parametros.taxa_de_amostragem_hz)
    canais = medir_potencias_dos_canais(espectro, parametros)

    mostrar_tabela(canais)
    caminho = desenhar_espectro(espectro, canais, parametros)
    registrar_secao(SECAO_DOS_RESULTADOS, resumir(canais, espectro))
    print(f"\nFigura salva em {caminho}")


def mostrar_tabela(canais: list[PotenciaDoCanal]) -> None:
    print(f"{'Portadora':>10}  {'Potência':>9}  {'Diferença':>9}  Papel")
    for canal in canais:
        print(f"{canal.portadora_hz:>7.0f} Hz  {canal.potencia_db:>6.1f} dB  "
              f"{canal.diferenca_para_o_nosso_db:>+6.1f} dB  {papel(canal)}")
    mais_forte = vizinho_mais_forte(canais)
    print(f"\nVizinho mais forte: {mais_forte.portadora_hz:.0f} Hz, "
          f"{mais_forte.diferenca_para_o_nosso_db:+.1f} dB acima do nosso canal")


def papel(canal: PotenciaDoCanal) -> str:
    if canal.e_o_nosso:
        return "nosso canal"
    if canal.e_vizinho_imediato:
        return "vizinho imediato"
    return "demais canais"


def desenhar_espectro(espectro: Espectro, canais: list[PotenciaDoCanal], parametros: ParametrosDoGrupo):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    exibidas = espectro.frequencias_hz <= FREQUENCIA_MAXIMA_EXIBIDA_HZ
    densidade_db = espectro.densidade_db[exibidas]

    for canal in canais:
        destacar_canal(eixo, canal, parametros.meia_largura_de_banda_hz)
    eixo.plot(espectro.frequencias_hz[exibidas] / HZ_POR_KHZ, densidade_db, color=COR_DA_CURVA)
    for canal in canais:
        rotular_canal(eixo, canal, densidade_db.max())

    eixo.set_xlim(0, FREQUENCIA_MAXIMA_EXIBIDA_HZ / HZ_POR_KHZ)
    eixo.set_ylim(top=densidade_db.max() + FOLGA_ACIMA_DOS_PICOS_DB)
    eixo.set_xlabel("Frequência (kHz)")
    eixo.set_ylabel("Densidade espectral (dB/Hz)")
    return salvar_figura(figura, NOME_DA_FIGURA)


def destacar_canal(eixo, canal: PotenciaDoCanal, meia_largura_hz: float) -> None:
    cor = COR_DO_NOSSO_CANAL if canal.e_o_nosso else COR_DOS_OUTROS_CANAIS
    opacidade = 0.22 if canal.e_o_nosso else 0.12
    eixo.axvspan((canal.portadora_hz - meia_largura_hz) / HZ_POR_KHZ,
                 (canal.portadora_hz + meia_largura_hz) / HZ_POR_KHZ,
                 color=cor, alpha=opacidade, linewidth=0)


def rotular_canal(eixo, canal: PotenciaDoCanal, pico_db: float) -> None:
    titulo = "Nosso" if canal.e_o_nosso else f"{numero_com_sinal(canal.diferenca_para_o_nosso_db)} dB"
    texto = f"{titulo}\n{numero_com_virgula(canal.portadora_hz / HZ_POR_KHZ)} kHz"
    eixo.text(canal.portadora_hz / HZ_POR_KHZ, pico_db + FOLGA_ACIMA_DOS_PICOS_DB / 2, texto,
              ha="center", va="center", fontsize=8, color=COR_DO_TEXTO,
              fontweight="bold" if canal.e_o_nosso else "normal")


def resumir(canais: list[PotenciaDoCanal], espectro: Espectro) -> dict:
    mais_forte = vizinho_mais_forte(canais)
    return {
        "figura": f"figuras/{NOME_DA_FIGURA}",
        "resolucao_do_espectro_hz": round(espectro.resolucao_hz, 2),
        "canais": [
            {
                "portadora_hz": canal.portadora_hz,
                "potencia_db": round(canal.potencia_db, 2),
                "diferenca_para_o_nosso_db": round(canal.diferenca_para_o_nosso_db, 2),
                "papel": papel(canal),
            }
            for canal in canais
        ],
        "vizinho_mais_forte_hz": mais_forte.portadora_hz,
        "vizinho_mais_forte_acima_do_nosso_db": round(mais_forte.diferenca_para_o_nosso_db, 2),
    }


if __name__ == "__main__":
    main()
