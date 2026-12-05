"""Etapa 1: confere se a base do código lê os dados do grupo e conversa com o demodulador.

Uso: python verificar_base.py
"""
from receptor.configuracao import GRUPO, caminho_do_sinal, caminho_dos_parametros
from receptor.mascara import MASCARA_PROVISORIA
from receptor.parametros import ParametrosDoGrupo, ler_parametros
from receptor.recepcao import maior_atraso_suportado, maior_fir_suportado, receber
from receptor.sinal import ler_sinal, transladar_para_banda_base

SEM_FILTRO = 0


def main() -> None:
    parametros = ler_parametros(caminho_dos_parametros())
    sinal = ler_sinal(caminho_do_sinal())

    mostrar_parametros(parametros)
    mostrar_limites_do_sinal(len(sinal), parametros.taxa_de_amostragem_hz)
    mostrar_mascara_provisoria()
    mostrar_recepcao_sem_filtro(transladar_para_banda_base(sinal, parametros))


def mostrar_parametros(parametros: ParametrosDoGrupo) -> None:
    print(f"Grupo {GRUPO}")
    print(f"  Portadoras (Hz):   {', '.join(f'{f:.0f}' for f in parametros.portadoras_hz)}")
    print(f"  Nossa portadora:   {parametros.portadora_do_grupo_hz:.0f} Hz")
    print(f"  Fase:              {parametros.fase_da_portadora_rad} rad")
    print(f"  Meia banda:        {parametros.meia_largura_de_banda_hz:.0f} Hz")


def mostrar_limites_do_sinal(comprimento: int, taxa_de_amostragem_hz: float) -> None:
    print(f"\nSinal: {comprimento} amostras ({comprimento / taxa_de_amostragem_hz:.2f} s)")
    print(f"  Maior atraso que o demodulador aceita: {maior_atraso_suportado(comprimento)} amostras")
    print(f"  Maior FIR de fase linear possível:     N = {maior_fir_suportado(comprimento)}")


def mostrar_mascara_provisoria() -> None:
    mascara = MASCARA_PROVISORIA
    print("\nMáscara provisória")
    print(f"  Passagem até {mascara.fim_da_passagem_hz:.0f} Hz (ondulação {mascara.ondulacao_maxima_db} dB)")
    print(f"  Rejeição a partir de {mascara.inicio_da_rejeicao_hz:.0f} Hz (atenuação {mascara.atenuacao_minima_db} dB)")


def mostrar_recepcao_sem_filtro(em_banda_base) -> None:
    resultado = receber(em_banda_base, SEM_FILTRO)
    print("\nDemodulador chamado SEM filtro (o esperado é o CRC falhar):")
    for numero, crc_ok in enumerate(resultado.crc_ok, start=1):
        print(f"  Bloco {numero}: CRC {'OK' if crc_ok else 'FALHOU'}")


if __name__ == "__main__":
    main()
