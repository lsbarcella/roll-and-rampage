"""Conteúdo da tela "Como jogar" (para editar, é só mudar aqui).

Os textos de status, monstros e cartas vêm do config.py e do cartas.py, então a ajuda
sempre fica igual às dicas (tooltips) do jogo.
"""

import cartas
import config as C

TITULOS = ["Como jogar (1/2)", "Como jogar (2/2)", "Seus status (1/2)", "Seus status (2/2)",
           "Monstros (1/2)", "Monstros (2/2)", "Cartas (1/2)", "Cartas (2/2)"]

# (título, texto)
COMO_JOGAR_1 = [
    ("Objetivo", "Derrote os 4 monstros em sequência. Se a sua vida chegar a 0, você perde."),
    ("Turnos", "Você age primeiro e depois o monstro. Os botões só funcionam na sua vez."),
    ("1 - Atacar", "Rola um dado e causa dano."),
    ("2 - Concentrar", "Gasta o turno para preparar um ataque certeiro e mais forte."),
    ("3 - Curar", "Recupera vida. Só dá para curar algumas vezes."),
]

COMO_JOGAR_2 = [
    ("Dados", "O dado aparece perto de quem está rolando, com um ícone que mostra para que ele serve. "
              "Só depois o efeito acontece."),
    ("Cartas", "Depois de cada luta você recupera um pouco de vida e escolhe 1 de 3 cartas. "
               "Dá para trocar as cartas 1 vez (tecla R)."),
    ("Dicas", "Passe o mouse nos status e nas suas cartas para saber mais. F1 abre esta ajuda."),
]

CHAVES_STATUS = ["dano", "cura", "critico", "duplo", "barreira", "escudo", "concentrado", "veneno"]


def status(pagina):
    """(título, texto) de 4 status do jogador por página."""
    return [C.DICAS[chave] for chave in CHAVES_STATUS[pagina * 4: pagina * 4 + 4]]


def monstros(pagina):
    """Os monstros da página (2 por página)."""
    return C.INIMIGOS[pagina * 2: pagina * 2 + 2]


def cartas_da_pagina(pagina):
    """As cartas da página (7 por página, ordenadas da mais comum para a mais rara)."""
    todas = sorted(cartas.CARTAS, key=lambda c: c["raridade"])
    return todas[pagina * 7: pagina * 7 + 7]
