"""Onde estão as imagens de cada personagem e quais animações existem.

Cada animação: nome -> (arquivo, quadros por segundo, repetir?).
Os nomes "parado", "ataque", "dano" e "morte" são os que o jogo usa.
Imagens: Hero Knight e Monsters Creatures Fantasy, de LuizMelo (CC0).
"espelhar": todas as imagens originais olham para a direita (medido pelo lado do efeito de golpe).
O herói fica na esquerda da tela (olha para a direita); os monstros ficam na direita
(precisam olhar para a esquerda), então espelhamos todos os monstros.
"""

HEROI = {
    "pasta": ("assets", "heroi", "Hero Knight", "Sprites"),
    "tamanho": 180,
    "espelhar": False,      # a imagem original já olha para a direita (para o inimigo)
    "animacoes": {
        "parado": ("Idle.png", 10, True),
        "ataque": ("Attack1.png", 12, False),
        "ataque2": ("Attack2.png", 12, False),     # o segundo golpe do ataque duplo
        "dano": ("Take Hit.png", 10, False),
        "morte": ("Death.png", 8, False),
    },
}

_MONSTROS = ("assets", "monstros", "Monsters_Creatures_Fantasy")

INIMIGOS = {
    "cogumelo": {
        "pasta": _MONSTROS + ("Mushroom",), "tamanho": 150, "espelhar": True,
        "animacoes": {
            "parado": ("Idle.png", 6, True), "ataque": ("Attack.png", 10, False),
            "dano": ("Take Hit.png", 8, False), "morte": ("Death.png", 6, False),
        },
    },
    "goblin": {
        "pasta": _MONSTROS + ("Goblin",), "tamanho": 150, "espelhar": True,
        "animacoes": {
            "parado": ("Idle.png", 6, True), "ataque": ("Attack.png", 12, False),
            "dano": ("Take Hit.png", 8, False), "morte": ("Death.png", 6, False),
        },
    },
    "olho": {
        "pasta": _MONSTROS + ("Flying eye",), "tamanho": 150, "espelhar": True,
        "elevacao": 70,     # voa um pouco acima do chão
        "animacoes": {
            "parado": ("Flight.png", 10, True), "ataque": ("Attack.png", 10, False),
            "dano": ("Take Hit.png", 8, False), "morte": ("Death.png", 6, False),
        },
    },
    "esqueleto": {
        "pasta": _MONSTROS + ("Skeleton",), "tamanho": 150, "espelhar": True,
        "animacoes": {
            "parado": ("Idle.png", 6, True), "ataque": ("Attack.png", 10, False),
            "dano": ("Take Hit.png", 8, False), "morte": ("Death.png", 6, False),
            "escudo": ("Shield.png", 8, False),
        },
    },
}
