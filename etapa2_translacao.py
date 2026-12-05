"""Etapa 2 do enunciado: translação v[n] = 2 r[n] cos(Omega_c n + phi) e seu espectro.

Gera figuras/espectro_v.png, figuras/espectro_v_guarda.png e a seção "translacao" de resultados.json.
Uso: python etapa2_translacao.py
"""
from dataclasses import dataclass

from receptor.configuracao import caminho_do_sinal, caminho_dos_parametros
from receptor.espectro import Espectro, estimar_espectro
from receptor.graficos import (
    COR_DA_CURVA, COR_DO_NOSSO_CANAL, COR_DO_TEXTO, COR_DOS_OUTROS_CANAIS,
    nova_figura, numero_com_sinal, numero_com_virgula, salvar_figura,
)
from receptor.parametros import ler_parametros
from receptor.resultados import registrar_secao
from receptor.sinal import ler_sinal, transladar_para_banda_base
from receptor.translacao import ComponenteTransladada, distancia_entre_bordas_hz, prever_componentes

NOME_DA_FIGURA_COMPLETA = "espectro_v.png"
NOME_DA_FIGURA_DA_GUARDA = "espectro_v_guarda.png"
SECAO_DOS_RESULTADOS = "translacao"
ALTURA_DA_FIGURA_CM = 7.5
FREQUENCIA_MAXIMA_DO_PANORAMA_HZ = 18500
FREQUENCIA_MAXIMA_DO_DETALHE_HZ = 2500
FOLGA_ACIMA_DOS_PICOS_DB = 14
HZ_POR_KHZ = 1000
POSICAO_DO_ROTULO_DO_NOSSO_KHZ = 0.34


@dataclass(frozen=True)
class ComponenteMedida:
    componente: ComponenteTransladada
    potencia_db: float
    acima_do_nosso_db: float

    @property
    def origem(self) -> str:
        if self.componente.e_o_nosso_canal_em_banda_base:
            return "nosso canal"
        return " e ".join(f"{numero_com_virgula(p / HZ_POR_KHZ)} kHz" for p in self.componente.portadoras_de_origem_hz)


def main() -> None:
    parametros = ler_parametros(caminho_dos_parametros())
    em_banda_base = transladar_para_banda_base(ler_sinal(caminho_do_sinal()), parametros)
    espectro = estimar_espectro(em_banda_base, parametros.taxa_de_amostragem_hz)
    meia_largura_hz = parametros.meia_largura_de_banda_hz
    medidas = medir_componentes(espectro, prever_componentes(parametros), meia_largura_hz)
    guarda_hz = distancia_entre_bordas_hz(parametros)

    mostrar_tabela(medidas, guarda_hz)
    caminhos = (
        desenhar_espectro_completo(espectro, medidas, meia_largura_hz),
        desenhar_banda_de_guarda(espectro, medidas, meia_largura_hz, guarda_hz),
    )
    registrar_secao(SECAO_DOS_RESULTADOS, resumir(medidas, guarda_hz, meia_largura_hz))
    for caminho in caminhos:
        print(f"Figura salva em {caminho}")


def medir_componentes(espectro: Espectro, componentes: list[ComponenteTransladada],
                      meia_largura_hz: float) -> list[ComponenteMedida]:
    potencias_db = [espectro.potencia_na_banda_db(c.centro_hz, meia_largura_hz) for c in componentes]
    nosso_db = next(p for c, p in zip(componentes, potencias_db, strict=True) if c.e_o_nosso_canal_em_banda_base)
    return [ComponenteMedida(c, p, p - nosso_db) for c, p in zip(componentes, potencias_db, strict=True)]


def mostrar_tabela(medidas: list[ComponenteMedida], guarda_hz: float) -> None:
    print(f"{'Centro':>9}  {'Termo':<9}  {'Potência':>9}  {'Relativa':>9}  Origem")
    for medida in medidas:
        termo = "soma" if medida.componente.e_termo_de_soma else "diferença"
        print(f"{medida.componente.centro_hz:>6.0f} Hz  {termo:<9}  {medida.potencia_db:>6.1f} dB  "
              f"{medida.acima_do_nosso_db:>+6.1f} dB  {medida.origem}")
    print(f"\nDistância entre a borda do nosso canal e a do vizinho mais próximo: {guarda_hz:.0f} Hz")


def desenhar_espectro_completo(espectro: Espectro, medidas: list[ComponenteMedida], meia_largura_hz: float):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    pico_db = desenhar_curva(eixo, espectro, FREQUENCIA_MAXIMA_DO_PANORAMA_HZ)
    for medida in medidas:
        inicio, fim = faixa_da_componente(medida.componente, meia_largura_hz)
        destacar_faixa(eixo, inicio, fim, medida.componente.e_o_nosso_canal_em_banda_base)
        rotular(eixo, (inicio + fim) / 2, pico_db, medida)
    eixo.set_ylim(top=pico_db + FOLGA_ACIMA_DOS_PICOS_DB)
    eixo.set_title("Espectro completo de v[n]")
    return salvar_figura(figura, NOME_DA_FIGURA_COMPLETA)


def desenhar_banda_de_guarda(espectro: Espectro, medidas: list[ComponenteMedida],
                             meia_largura_hz: float, guarda_hz: float):
    figura, eixo = nova_figura(ALTURA_DA_FIGURA_CM)
    pico_db = desenhar_curva(eixo, espectro, FREQUENCIA_MAXIMA_DO_DETALHE_HZ)
    for medida in medidas:
        inicio, fim = faixa_da_componente(medida.componente, meia_largura_hz)
        if inicio < FREQUENCIA_MAXIMA_DO_DETALHE_HZ:
            destacar_faixa(eixo, inicio, fim, medida.componente.e_o_nosso_canal_em_banda_base)
    marcar_banda_de_guarda(eixo, meia_largura_hz, meia_largura_hz + guarda_hz, pico_db)
    eixo.set_title("Nosso canal e o vizinho mais próximo")
    return salvar_figura(figura, NOME_DA_FIGURA_DA_GUARDA)


def desenhar_curva(eixo, espectro: Espectro, frequencia_maxima_hz: float) -> float:
    exibidas = espectro.frequencias_hz <= frequencia_maxima_hz
    densidade_db = espectro.densidade_db[exibidas]
    eixo.plot(espectro.frequencias_hz[exibidas] / HZ_POR_KHZ, densidade_db, color=COR_DA_CURVA)
    eixo.set_xlim(0, frequencia_maxima_hz / HZ_POR_KHZ)
    eixo.set_xlabel("Frequência (kHz)")
    eixo.set_ylabel("Densidade (dB/Hz)")
    return float(densidade_db.max())


def faixa_da_componente(componente: ComponenteTransladada, meia_largura_hz: float) -> tuple[float, float]:
    return max(0.0, componente.centro_hz - meia_largura_hz), componente.centro_hz + meia_largura_hz


def destacar_faixa(eixo, inicio_hz: float, fim_hz: float, e_o_nosso: bool) -> None:
    eixo.axvspan(inicio_hz / HZ_POR_KHZ, fim_hz / HZ_POR_KHZ, linewidth=0,
                 color=COR_DO_NOSSO_CANAL if e_o_nosso else COR_DOS_OUTROS_CANAIS,
                 alpha=0.22 if e_o_nosso else 0.12)


def rotular(eixo, posicao_hz: float, pico_db: float, medida: ComponenteMedida) -> None:
    if medida.componente.e_o_nosso_canal_em_banda_base:
        rotular_nosso_canal(eixo, pico_db)
        return
    origem = "2fc" if medida.componente.e_a_copia_do_nosso_canal_em_2fc else _origem_curta(medida)
    eixo.text(posicao_hz / HZ_POR_KHZ, pico_db + FOLGA_ACIMA_DOS_PICOS_DB / 2,
              f"{numero_com_sinal(medida.acima_do_nosso_db)}\n{origem}",
              ha="center", va="center", fontsize=7, color=COR_DO_TEXTO)


def rotular_nosso_canal(eixo, pico_db: float) -> None:
    """O nosso canal é estreito no panorama: o rótulo fica na vertical, dentro da faixa."""
    topo_db = pico_db + FOLGA_ACIMA_DOS_PICOS_DB - 1
    eixo.text(POSICAO_DO_ROTULO_DO_NOSSO_KHZ, topo_db, "Nosso canal", rotation=90, ha="center", va="top",
              fontsize=7, fontweight="bold", color=COR_DO_TEXTO)


def _origem_curta(medida: ComponenteMedida) -> str:
    return "+".join(numero_com_virgula(p / HZ_POR_KHZ) for p in medida.componente.portadoras_de_origem_hz)


def marcar_banda_de_guarda(eixo, borda_do_nosso_hz: float, borda_do_vizinho_hz: float, pico_db: float) -> None:
    for borda in (borda_do_nosso_hz, borda_do_vizinho_hz):
        eixo.axvline(borda / HZ_POR_KHZ, color=COR_DO_TEXTO, linestyle="--", linewidth=0.8)
    altura = pico_db + FOLGA_ACIMA_DOS_PICOS_DB / 2
    eixo.annotate("", xy=(borda_do_nosso_hz / HZ_POR_KHZ, altura), xytext=(borda_do_vizinho_hz / HZ_POR_KHZ, altura),
                  arrowprops={"arrowstyle": "<->", "color": COR_DO_TEXTO, "linewidth": 0.8})
    largura = borda_do_vizinho_hz - borda_do_nosso_hz
    eixo.text(borda_do_vizinho_hz / HZ_POR_KHZ + 0.04, altura,
              f"{largura:.0f} Hz ({borda_do_nosso_hz:.0f} a {borda_do_vizinho_hz:.0f} Hz)",
              ha="left", va="center", fontsize=8, color=COR_DO_TEXTO)
    eixo.set_ylim(top=pico_db + FOLGA_ACIMA_DOS_PICOS_DB)


def resumir(medidas: list[ComponenteMedida], guarda_hz: float, meia_largura_hz: float) -> dict:
    return {
        "figuras": [f"figuras/{NOME_DA_FIGURA_COMPLETA}", f"figuras/{NOME_DA_FIGURA_DA_GUARDA}"],
        "distancia_entre_bordas_hz": guarda_hz,
        "borda_do_nosso_canal_hz": meia_largura_hz,
        "borda_do_vizinho_mais_proximo_hz": meia_largura_hz + guarda_hz,
        "componentes": [
            {
                "centro_hz": medida.componente.centro_hz,
                "termo": "soma" if medida.componente.e_termo_de_soma else "diferenca",
                "portadoras_de_origem_hz": list(medida.componente.portadoras_de_origem_hz),
                "potencia_db": round(medida.potencia_db, 2),
                "acima_do_nosso_db": round(medida.acima_do_nosso_db, 2),
            }
            for medida in medidas
        ],
    }


if __name__ == "__main__":
    main()
