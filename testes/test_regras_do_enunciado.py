"""Regras do enunciado que o código precisa respeitar sempre."""
import hashlib

from receptor.configuracao import RAIZ_DO_PROJETO

# SHA-256 do demodulador.py entregue pelo professor (com quebras de linha "\n").
HASH_DO_DEMODULADOR_ORIGINAL = "e7ab1e1cdebbbd99e43e5bd9ad880866260220bc46a4048f1f3b7404555ce659"
PROIBIDOS_NO_CODIGO = ("filtfilt", "sosfiltfilt", "np.fft", "scipy.fft")


def test_demodulador_nao_foi_alterado():
    # O git no Windows pode trocar "\n" por "\r\n"; isso não é alteração do código.
    conteudo = (RAIZ_DO_PROJETO / "demodulador.py").read_bytes().replace(b"\r\n", b"\n")

    assert hashlib.sha256(conteudo).hexdigest() == HASH_DO_DEMODULADOR_ORIGINAL


def test_nenhuma_filtragem_ida_e_volta_nem_fft():
    arquivos = list((RAIZ_DO_PROJETO / "receptor").glob("*.py")) + list(RAIZ_DO_PROJETO.glob("etapa*.py"))

    infratores = [
        f"{arquivo.name}: {proibido}"
        for arquivo in arquivos
        for proibido in PROIBIDOS_NO_CODIGO
        if proibido in arquivo.read_text(encoding="utf-8")
    ]

    assert infratores == []
