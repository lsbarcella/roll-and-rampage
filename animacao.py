"""Animação de sprites: troca os quadros de uma "folha" de imagens.

Uma folha é uma imagem comprida com os quadros lado a lado (por exemplo,
8 quadros de 150x150 px). Aqui a gente fatia a folha, amplia (sem borrar,
porque é pixel art) e mostra um quadro de cada vez, na velocidade (fps) certa.
"""

import pygame

from recursos import caminho


class Animacao:
    def __init__(self, quadros, fps, repetir):
        self.quadros = quadros
        self.fps = fps
        self.repetir = repetir          # True = fica em loop (ex.: parado)
        self.duracao = len(quadros) / fps


class Sprite:
    """Um personagem com várias animações: parado, ataque, dano, morte..."""

    def __init__(self, definicao, escala=4, espelhar=False, elevacao=0):
        tam = definicao["tamanho"]
        bruto = {}                       # nome -> quadros originais
        uniao = None                     # menor retângulo que cobre o personagem em todas as animações
        for nome, (arquivo, _fps, _rep) in definicao["animacoes"].items():
            folha = pygame.image.load(str(caminho(*definicao["pasta"], arquivo))).convert_alpha()
            quadros = [folha.subsurface((i * tam, 0, tam, tam)).copy()
                       for i in range(folha.get_width() // tam)]
            bruto[nome] = quadros
            for q in quadros:
                caixa = q.get_bounding_rect()
                uniao = caixa if uniao is None else uniao.union(caixa)

        ref = bruto["parado"][0].get_bounding_rect()   # onde ficam os "pés" quando parado
        largura, altura = uniao.w * escala, uniao.h * escala
        self.animacoes = {}
        for nome, (_arquivo, fps, repetir) in definicao["animacoes"].items():
            finais = []
            for q in bruto[nome]:
                recorte = pygame.transform.scale(q.subsurface(uniao), (largura, altura))
                finais.append(pygame.transform.flip(recorte, True, False) if espelhar else recorte)
            self.animacoes[nome] = Animacao(finais, fps, repetir)

        # ponto de referência: pés e meio do corpo do personagem parado
        self.pe_y = (ref.bottom - uniao.top) * escala
        meio = (ref.centerx - uniao.left) * escala
        self.meio_x = largura - meio if espelhar else meio
        self.elevacao = elevacao        # para quem voa
        self.reiniciar()

    def reiniciar(self):
        self.atual = "parado"
        self.tempo = 0.0
        self.voltar = True

    def tocar(self, nome, voltar=True):
        """Começa uma animação. voltar=True: ao terminar, volta a ficar parado."""
        if nome in self.animacoes:
            self.atual, self.tempo, self.voltar = nome, 0.0, voltar

    def atualizar(self, dt):
        anim = self.animacoes[self.atual]
        self.tempo += dt
        if not anim.repetir and self.tempo >= anim.duracao:
            if self.voltar:
                self.atual, self.tempo = "parado", 0.0
            else:
                self.tempo = anim.duracao - 1e-6   # fica no último quadro (ex.: morto)

    def desenhar(self, tela, x, chao):
        anim = self.animacoes[self.atual]
        indice = int(self.tempo * anim.fps)
        indice = indice % len(anim.quadros) if anim.repetir else min(indice, len(anim.quadros) - 1)
        tela.blit(anim.quadros[indice], (x - self.meio_x, chao - self.pe_y - self.elevacao))
