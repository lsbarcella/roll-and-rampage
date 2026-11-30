"""Fundo do jogo: camadas de parallax (cada camada anda numa velocidade diferente).

Se as imagens não estiverem em assets/fundo, desenha um fundo simples no lugar.
"""

import pygame

import config as C
from recursos import caminho

# (arquivo, velocidade em pixels da tela por segundo). 0 = parada. Ordem: do fundo para a frente.
# (ordem do README do pacote: Topo, Luz, Meio, Fundo, Céu - de frente para trás)
CAMADAS = [
    ("Sky.png", 0),
    ("DownLayer.png", 4),
    ("MiddleLayer.png", 8),
    ("Light.png", 6),
    ("TopLayer.png", 14),
]
FRACAO_CHAO = 0.79      # a partir daqui (de cima para baixo) a imagem mostra o chão da caverna
LINHA_CHAO = 436        # e é aqui, na tela, que o chão deve começar (onde os personagens pisam)
PASTA = ("assets", "fundo", "ParallaxBackground")


class Fundo:
    def __init__(self):
        self.camadas = []      # [(imagem já ampliada, velocidade)]
        self.tempo = 0.0
        for arquivo, velocidade in CAMADAS:
            try:
                imagem = pygame.image.load(str(caminho(*PASTA, arquivo))).convert_alpha()
            except (pygame.error, FileNotFoundError):
                continue
            # amplia por um número inteiro (pixel art fica nítida) até cobrir a altura da janela
            escala = max(1, -(-LINHA_CHAO // int(imagem.get_height() * FRACAO_CHAO)))
            self.camadas.append((pygame.transform.scale(
                imagem, (imagem.get_width() * escala, imagem.get_height() * escala)), velocidade))

    def atualizar(self, dt):
        self.tempo += dt

    def desenhar(self, tela):
        tela.fill((28, 30, 46))
        for imagem, velocidade in self.camadas:
            largura = imagem.get_width()
            deslocamento = int(self.tempo * velocidade) % largura
            y = LINHA_CHAO - int(imagem.get_height() * FRACAO_CHAO)   # alinha o chão da imagem com o da tela
            x = -deslocamento - (largura - C.LARGURA) // 2 if largura > C.LARGURA else -deslocamento
            while x < C.LARGURA:                        # repete na horizontal
                tela.blit(imagem, (x, y))
                x += largura
