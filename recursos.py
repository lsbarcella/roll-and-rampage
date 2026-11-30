"""Caminhos de arquivos que funcionam tanto no VS Code quanto no .exe.

Regra do trabalho: usar CAMINHO RELATIVO. Aqui o "relativo" é em relação à
pasta do jogo (ou à pasta do .exe depois de compilado), nunca a um
"C:\\..." fixo. Quando houver imagens/sons, o uso será:

    caminho("assets", "sons", "golpe.wav")
"""
import sys
from pathlib import Path


def pasta_base() -> Path:
    if getattr(sys, "frozen", False):  # rodando como .exe criado pelo PyInstaller
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


def caminho(*partes: str) -> Path:
    return pasta_base().joinpath(*partes)
