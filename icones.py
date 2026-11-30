"""Ícones em pixel art das cartas, desenhados por código numa grade de 16x16 e ampliados.

Cada função desenha UM ícone numa superfície pequena (16x16). Depois o jogo amplia
sem suavizar, e por isso o visual fica em "pixels grandes", combinando com os sprites.
"""

import pygame

CONTORNO = (28, 22, 34)
ACO = (206, 214, 232)
ACO_ESCURO = (118, 126, 156)
OURO = (252, 208, 70)
LARANJA = (240, 140, 40)
VERMELHO = (224, 62, 74)
VERMELHO_ESCURO = (150, 30, 52)
VERDE = (96, 204, 116)
VERDE_ESCURO = (44, 126, 72)
AZUL = (92, 152, 255)
CIANO = (150, 228, 255)
BRANCO = (248, 248, 248)
MARROM = (134, 78, 46)


def _espada(s, x0=3, y0=12, x1=12, y1=3, lamina=ACO, brilho=BRANCO):
    """Uma espada na diagonal (lâmina de (x0,y0) para (x1,y1))."""
    pygame.draw.line(s, CONTORNO, (x0 + 1, y0 - 1), (x1 + 1, y1 - 1), 4)
    pygame.draw.line(s, lamina, (x0 + 2, y0 - 2), (x1, y1), 2)
    pygame.draw.line(s, brilho, (x0 + 3, y0 - 3), (x1, y1), 1)
    pygame.draw.line(s, OURO, (x0 - 1, y0 - 4), (x0 + 3, y0 + 0), 2)       # guarda
    pygame.draw.line(s, MARROM, (x0 - 2, y0 + 1), (x0, y0 - 1), 2)         # cabo
    pygame.draw.rect(s, OURO, (x0 - 3, y0 + 1, 2, 2))                      # pomo


def espada(s):
    _espada(s)


def espada_vermelha(s):
    """Espadinha vermelha: marca os dados de ATAQUE."""
    _espada(s, lamina=VERMELHO, brilho=(255, 170, 170))


def gota(s):
    """Gota roxa: marca o dado do veneno."""
    pygame.draw.polygon(s, CONTORNO, [(8, 0), (13, 8), (14, 11), (11, 15), (5, 15), (2, 11), (3, 8)])
    pygame.draw.polygon(s, (170, 100, 210), [(8, 2), (12, 9), (12, 11), (10, 14), (6, 14), (4, 11), (4, 9)])
    pygame.draw.rect(s, (230, 190, 255), (6, 9, 2, 3))


def espadas(s):
    _espada(s, 2, 13, 11, 4)
    sub = pygame.Surface((16, 16), pygame.SRCALPHA)
    _espada(sub, 2, 13, 11, 4)
    s.blit(pygame.transform.flip(sub, True, False), (0, 0))


def coracao(s):
    mapa = [
        "..kkk...kkk.....",
        ".krrrk.krrrk....",
        "krwrrrkrrrrrk...",
        "krwrrrrrrrrrk...",
        "krrrrrrrrrrRk...",
        ".krrrrrrrrRk....",
        "..krrrrrrRk.....",
        "...krrrrRk......",
        "....krrRk.......",
        ".....kRk........",
        "......k.........",
    ]
    cores = {"k": CONTORNO, "r": VERMELHO, "R": VERMELHO_ESCURO, "w": BRANCO}
    for y, linha in enumerate(mapa):
        for x, ch in enumerate(linha):
            if ch in cores:
                s.set_at((x + 2, y + 3), cores[ch])


def pocao(s):
    pygame.draw.rect(s, CONTORNO, (6, 1, 4, 4))
    pygame.draw.rect(s, MARROM, (7, 2, 2, 2))                               # rolha
    pygame.draw.polygon(s, CONTORNO, [(7, 4), (9, 4), (14, 11), (13, 14), (3, 14), (2, 11)])
    pygame.draw.polygon(s, VERDE, [(7, 5), (8, 5), (12, 11), (12, 13), (4, 13), (4, 11)])
    pygame.draw.rect(s, VERDE_ESCURO, (4, 12, 8, 1))
    pygame.draw.rect(s, CIANO, (6, 8, 1, 3))                                # brilho


def folha(s):
    pygame.draw.polygon(s, CONTORNO, [(2, 13), (3, 6), (8, 2), (14, 2), (13, 9), (9, 13)])
    pygame.draw.polygon(s, VERDE, [(3, 12), (4, 7), (8, 3), (13, 3), (12, 9), (9, 12)])
    pygame.draw.line(s, VERDE_ESCURO, (4, 12), (12, 4), 1)                  # nervura
    pygame.draw.line(s, VERDE_ESCURO, (7, 9), (7, 6), 1)
    pygame.draw.line(s, VERDE_ESCURO, (9, 7), (12, 7), 1)


def alvo(s):
    pygame.draw.circle(s, CONTORNO, (8, 8), 7)
    pygame.draw.circle(s, BRANCO, (8, 8), 6)
    pygame.draw.circle(s, VERMELHO, (8, 8), 4)
    pygame.draw.circle(s, BRANCO, (8, 8), 2)
    pygame.draw.circle(s, VERMELHO, (8, 8), 1)


def olho(s):
    pygame.draw.ellipse(s, CONTORNO, (0, 3, 16, 10))
    pygame.draw.ellipse(s, BRANCO, (1, 4, 14, 8))
    pygame.draw.circle(s, AZUL, (8, 8), 3)
    pygame.draw.circle(s, CONTORNO, (8, 8), 1)
    s.set_at((7, 7), BRANCO)


def estrela(s):
    pontos = [(8, 0), (10, 5), (15, 5), (11, 9), (13, 15), (8, 11), (3, 15), (5, 9), (1, 5), (6, 5)]
    pygame.draw.polygon(s, CONTORNO, pontos)
    pygame.draw.polygon(s, OURO, [(8, 2), (9, 6), (13, 6), (10, 9), (11, 13), (8, 10), (5, 13), (6, 9), (3, 6), (7, 6)])
    pygame.draw.circle(s, BRANCO, (8, 8), 2)


def escudo(s):
    pygame.draw.polygon(s, CONTORNO, [(1, 1), (15, 1), (15, 8), (8, 15), (1, 8)])
    pygame.draw.polygon(s, OURO, [(2, 2), (14, 2), (14, 8), (8, 14), (2, 8)])
    pygame.draw.polygon(s, AZUL, [(3, 3), (13, 3), (13, 8), (8, 12), (3, 8)])
    pygame.draw.line(s, CIANO, (8, 3), (8, 11), 1)
    pygame.draw.line(s, CIANO, (4, 6), (12, 6), 1)


def chama(s):
    pygame.draw.polygon(s, CONTORNO, [(8, 0), (11, 5), (14, 9), (12, 14), (8, 15), (4, 14), (2, 10), (5, 6), (6, 3)])
    pygame.draw.polygon(s, LARANJA, [(8, 2), (10, 6), (13, 10), (11, 13), (8, 14), (5, 13), (3, 10), (6, 6)])
    pygame.draw.polygon(s, OURO, [(8, 7), (10, 10), (9, 13), (7, 13), (6, 10)])
    pygame.draw.circle(s, BRANCO, (8, 11), 1)


ICONES = {"espada": espada, "espada_vermelha": espada_vermelha, "gota": gota, "espadas": espadas, "coracao": coracao, "pocao": pocao, "folha": folha,
          "alvo": alvo, "olho": olho, "estrela": estrela, "escudo": escudo, "chama": chama}
_CACHE = {}


def icone(nome, escala=4):
    """Devolve o ícone 'nome' ampliado (16 * escala pixels), sem suavizar."""
    chave = (nome, escala)
    if chave not in _CACHE:
        pequeno = pygame.Surface((16, 16), pygame.SRCALPHA)
        ICONES[nome](pequeno)
        _CACHE[chave] = pygame.transform.scale(pequeno, (16 * escala, 16 * escala))
    return _CACHE[chave]
