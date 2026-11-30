"""Funções que DESENHAM coisas na tela (dado, barras de vida, textos).

Os personagens são animados em animacao.py; aqui ficam as peças de interface,
feitas com formas simples do pygame.
"""

import math

import pygame

import config as C
import icones
from cartas import RARIDADES

# Posição dos pontinhos de cada face do dado, numa grade 3x3 (-1, 0 ou 1).
PONTOS_DADO = {
    1: [(0, 0)],
    2: [(-1, -1), (1, 1)],
    3: [(-1, -1), (0, 0), (1, 1)],
    4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
    5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)],
    6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)],
    7: [(-1, -1), (1, -1), (-1, 0), (0, 0), (1, 0), (-1, 1), (1, 1)],
    8: [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)],
}


def texto(tela, fonte, conteudo, x, y, cor=C.BRANCO, centro=True):
    """Escreve um texto. Se centro=True, (x, y) é o centro do texto."""
    imagem = fonte.render(conteudo, True, cor)
    retangulo = imagem.get_rect()
    if centro:
        retangulo.center = (x, y)
    else:
        retangulo.topleft = (x, y)
    tela.blit(imagem, retangulo)


def quebrar_linhas(fonte, conteudo, largura_max):
    """Divide um texto em linhas que cabem na largura (sem cortar palavras)."""
    linhas, atual = [], ""
    for palavra in conteudo.split():
        teste = (atual + " " + palavra).strip()
        if fonte.size(teste)[0] <= largura_max:
            atual = teste
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


def texto_sombra(tela, fonte, conteudo, x, y, cor=C.BRANCO):
    """Texto centralizado com uma sombra preta, para ler bem em cima do fundo."""
    texto(tela, fonte, conteudo, x + 2, y + 2, C.PRETO)
    texto(tela, fonte, conteudo, x, y, cor)


def texto_quebrado(tela, fonte, conteudo, centro_x, y, largura_max, cor=C.BRANCO):
    """Escreve um texto quebrando em linhas para caber na largura."""
    for i, linha in enumerate(quebrar_linhas(fonte, conteudo, largura_max)):
        texto(tela, fonte, linha, centro_x, y + i * (fonte.get_height() + 2), cor)


def fundo(tela):
    tela.fill(C.PRETO)
    # "chão" da arena
    pygame.draw.rect(tela, C.CINZA_ESCURO, (0, 440, C.LARGURA, C.ALTURA - 440))
    pygame.draw.line(tela, C.CINZA, (0, 440), (C.LARGURA, 440), 2)


def barra_vida(tela, fonte, x, y, largura, atual, maximo, nome):
    """Barra de vida com o nome em cima e 'atual/máximo' dentro."""
    texto(tela, fonte, nome, x, y - 32, C.BRANCO, centro=False)
    altura = 26
    pygame.draw.rect(tela, C.CINZA_ESCURO, (x, y, largura, altura))
    proporcao = max(0, atual) / maximo
    cor = C.VERDE if proporcao > 0.5 else C.AMARELO if proporcao > 0.25 else C.VERMELHO
    pygame.draw.rect(tela, cor, (x, y, int(largura * proporcao), altura))
    pygame.draw.rect(tela, C.BRANCO, (x, y, largura, altura), 2)
    numeros = f"{max(0, atual)}/{maximo}"
    meio = (x + largura // 2, y + altura // 2)
    texto(tela, fonte, numeros, meio[0] + 1, meio[1] + 1, C.PRETO)  # sombra, para ler sobre qualquer cor
    texto(tela, fonte, numeros, meio[0], meio[1], C.BRANCO)


_CACHE_DADOS = {}   # (valor, lados, cor) -> imagem já pronta


def _dado_pixel(fonte_pixel, valor, lados, cor_borda, escala, apagado=False):
    """Monta um dado em PIXEL ART: desenha numa grade de 20x20 pixels e amplia sem suavizar.

    Todos os dados, inclusive o d8 do Esqueleto, usam pontinhos (faces de 1 a 8)."""
    chave = (valor, lados, cor_borda, escala, apagado)
    if chave in _CACHE_DADOS:
        return _CACHE_DADOS[chave]
    n = 20
    pequeno = pygame.Surface((n, n), pygame.SRCALPHA)
    face, sombra, tinta = (244, 244, 236), (170, 170, 186), (28, 28, 40)
    pygame.draw.rect(pequeno, cor_borda, (0, 0, n, n))               # contorno de 1 pixel
    pygame.draw.rect(pequeno, face, (1, 1, n - 2, n - 2))            # face
    pygame.draw.rect(pequeno, sombra, (1, n - 3, n - 2, 2))          # sombra embaixo...
    pygame.draw.rect(pequeno, sombra, (n - 3, 1, 2, n - 3))          # ...e à direita
    for x, y in ((0, 0), (n - 1, 0), (0, n - 1), (n - 1, n - 1)):    # cantos cortados
        pequeno.set_at((x, y), (0, 0, 0, 0))
    for x, y in ((1, 1), (n - 2, 1), (1, n - 2), (n - 2, n - 2)):    # e arredondados com o contorno
        pequeno.set_at((x, y), cor_borda)
    for dx, dy in PONTOS_DADO[valor]:                                # pontinhos de 2x2 pixels (de 1 a 8)
        pygame.draw.rect(pequeno, tinta, (n // 2 + dx * 5 - 1, n // 2 + dy * 5 - 1, 2, 2))
    ampliado = pygame.transform.scale(pequeno, (n * escala, n * escala))
    if apagado:                                                      # dado descartado: cinza e escurecido
        ampliado = pygame.transform.grayscale(ampliado)
        ampliado.fill((135, 135, 135, 255), special_flags=pygame.BLEND_RGBA_MULT)
    _CACHE_DADOS[chave] = ampliado
    return ampliado


def dado(tela, fonte_pixel, fonte_pequena, centro_x, centro_y, valor, lados, cor_borda=C.BRANCO, escala=4, marca=None,
         apagado=False):
    """Desenha um dado de 'lados' lados mostrando 'valor', com o tipo (d4, d6...) embaixo.

    'marca' é o nome de um ícone (espada vermelha, escudo...) que aparece na diagonal do dado
    e mostra PARA QUE serve aquele dado.
    """
    imagem = _dado_pixel(fonte_pixel, valor, lados, cor_borda, escala, apagado)
    tela.blit(imagem, imagem.get_rect(center=(centro_x, centro_y)))
    if marca and not apagado:
        canto = (centro_x + imagem.get_width() // 2 + 4, centro_y - imagem.get_height() // 2 - 4)
        pygame.draw.circle(tela, (14, 12, 22), canto, 20)
        pygame.draw.circle(tela, cor_borda, canto, 20, 3)
        icone = icones.icone(marca, 2)
        tela.blit(icone, icone.get_rect(center=canto))
    texto(tela, fonte_pequena, f"d{lados}", centro_x, centro_y + imagem.get_height() // 2 + 14, C.CINZA)


class BarraVida:
    """Barra de vida animada.

    Quando a vida cai, a parte perdida fica VERMELHA por um instante e depois
    "escorre" até o valor atual. Quando a vida sobe, a barra enche aos poucos.
    """

    ESPERA = 0.55            # quanto tempo o vermelho fica parado antes de escorrer
    VELOCIDADE_PERDA = 0.45  # fração da barra que escorre por segundo
    VELOCIDADE_CURA = 0.7    # fração da barra que enche por segundo

    def __init__(self, x, y, largura, maximo, valor, altura=28):
        self.x, self.y, self.largura, self.altura = x, y, largura, altura
        self.maximo = maximo
        self.alvo = valor        # valor real (o número escrito na barra)
        self.verde = valor       # até onde a parte verde está desenhada
        self.rastro = valor      # até onde o vermelho vai (a vida que acabou de ser perdida)
        self.espera = 0.0

    def definir(self, valor):
        if valor < self.alvo:                     # levou dano
            self.rastro = max(self.rastro, self.verde)
            self.verde = valor
            self.espera = self.ESPERA
        self.alvo = valor

    def atualizar(self, dt):
        if self.alvo > self.verde:                # curando: enche aos poucos
            self.verde = min(self.alvo, self.verde + self.maximo * self.VELOCIDADE_CURA * dt)
            self.rastro = max(self.rastro, self.verde)
        if self.espera > 0:
            self.espera -= dt
        elif self.rastro > self.verde:            # o vermelho escorre até o verde
            self.rastro = max(self.verde, self.rastro - self.maximo * self.VELOCIDADE_PERDA * dt)

    def desenhar(self, tela, fonte, nome):
        texto(tela, fonte, nome, self.x, self.y - 32, C.BRANCO, centro=False)
        pygame.draw.rect(tela, C.CINZA_ESCURO, (self.x, self.y, self.largura, self.altura))
        if self.rastro > self.verde:              # parte perdida, em vermelho vivo
            largura = int(self.largura * self.rastro / self.maximo)
            pygame.draw.rect(tela, (225, 55, 55), (self.x, self.y, largura, self.altura))
        proporcao = max(0, self.alvo) / self.maximo
        cor = C.VERDE if proporcao > 0.5 else C.AMARELO if proporcao > 0.25 else C.VERMELHO
        pygame.draw.rect(tela, cor, (self.x, self.y, int(self.largura * self.verde / self.maximo), self.altura))
        borda = (255, 120, 120) if self.espera > 0 else C.BRANCO   # a borda "pisca" quando leva dano
        pygame.draw.rect(tela, borda, (self.x, self.y, self.largura, self.altura), 2)
        numeros = f"{max(0, self.alvo)}/{self.maximo}"
        meio = (self.x + self.largura // 2, self.y + self.altura // 2)
        texto(tela, fonte, numeros, meio[0] + 1, meio[1] + 1, C.PRETO)
        texto(tela, fonte, numeros, meio[0], meio[1], C.BRANCO)


def texto_flutuante(tela, fonte, conteudo, x, y, cor, progresso):
    """Texto que sobe e some (ex.: '-3' em cima de quem levou dano). progresso: 0 a 1."""
    imagem = fonte.render(conteudo, True, cor)
    sombra = fonte.render(conteudo, True, C.PRETO)
    alfa = 255 if progresso < 0.6 else int(255 * (1 - progresso) / 0.4)
    imagem.set_alpha(alfa)
    sombra.set_alpha(alfa)
    retangulo = imagem.get_rect(center=(x, y - int(60 * progresso)))
    tela.blit(sombra, retangulo.move(2, 2))
    tela.blit(imagem, retangulo)


def dica(tela, fonte_titulo, fonte_texto, titulo, conteudo, posicao, largura=390):
    """Caixa de explicação (tooltip) perto do mouse."""
    linhas = quebrar_linhas(fonte_texto, conteudo, largura - 24)
    altura = 12 + fonte_titulo.get_height() + 6 + len(linhas) * fonte_texto.get_height() + 12
    x = max(8, min(posicao[0] + 16, C.LARGURA - largura - 8))
    y = max(8, min(posicao[1] + 20, C.ALTURA - altura - 8))
    caixa = pygame.Rect(x, y, largura, altura)
    fundo_caixa = pygame.Surface(caixa.size)
    fundo_caixa.fill((18, 18, 30))
    tela.blit(fundo_caixa, caixa)
    pygame.draw.rect(tela, C.AMARELO, caixa, 3)
    texto(tela, fonte_titulo, titulo, x + 12, y + 10, C.AMARELO, centro=False)
    for i, linha in enumerate(linhas):
        texto(tela, fonte_texto, linha, x + 12, y + 12 + fonte_titulo.get_height() + 6 + i * fonte_texto.get_height(),
              C.BRANCO, centro=False)


def botao(tela, fonte, retangulo, rotulo, selecionado):
    """Botão de menu. O selecionado fica com borda amarela e uma seta."""
    pygame.draw.rect(tela, (38, 38, 56) if selecionado else (24, 24, 36), retangulo, border_radius=8)
    pygame.draw.rect(tela, C.AMARELO if selecionado else C.CINZA, retangulo, 4 if selecionado else 2, border_radius=8)
    texto(tela, fonte, rotulo, retangulo.centerx, retangulo.centery, C.AMARELO if selecionado else C.BRANCO)
    if selecionado:
        texto(tela, fonte, ">", retangulo.x + 22, retangulo.centery, C.AMARELO)


# ---------------------------------------------------------------- cartas
CORES_RARIDADE = [(196, 200, 214), (96, 156, 255), (196, 106, 255), (255, 178, 52)]
_CORPOS = {}


def _clarear(cor, quanto=0.45):
    return tuple(int(c + (255 - c) * quanto) for c in cor)


def _poligono_chanfrado(x, y, largura, altura, corte):
    return [(x + corte, y), (x + largura - corte, y), (x + largura, y + corte), (x + largura, y + altura - corte),
            (x + largura - corte, y + altura), (x + corte, y + altura), (x, y + altura - corte), (x, y + corte)]


def _corpo_carta(largura, altura, cor):
    """O fundo da carta: degradê escuro com um toque da cor da raridade no topo e cantos cortados."""
    chave = (largura, altura, cor)
    if chave in _CORPOS:
        return _CORPOS[chave]
    superficie = pygame.Surface((largura, altura), pygame.SRCALPHA)
    topo, base = (40, 32, 60), (14, 12, 24)
    for y in range(altura):
        t = y / (altura - 1)
        pygame.draw.line(superficie, tuple(int(topo[i] + (base[i] - topo[i]) * t) for i in range(3)), (0, y), (largura, y))
    for y in range(70):                                   # luz colorida no topo
        brilho = pygame.Surface((largura, 1), pygame.SRCALPHA)
        brilho.fill((*cor, int(55 * (1 - y / 70))))
        superficie.blit(brilho, (0, y))
    mascara = pygame.Surface((largura, altura), pygame.SRCALPHA)
    pygame.draw.polygon(mascara, (255, 255, 255, 255), _poligono_chanfrado(0, 0, largura, altura, 12))
    superficie.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    _CORPOS[chave] = superficie
    return superficie


def carta(tela, fonte, fonte_pequena, retangulo, dados, indice, destaque, tempo):
    """Desenha uma carta de upgrade, no estilo da raridade (cor da moldura, brilho nas raras+)."""
    r = retangulo.move(0, -12 if destaque else 0)
    raridade = dados["raridade"]
    cor = CORES_RARIDADE[raridade]
    tela.blit(_corpo_carta(r.w, r.h, cor), r.topleft)
    pygame.draw.polygon(tela, _clarear(cor, 0.35) if destaque else cor, _poligono_chanfrado(r.x, r.y, r.w, r.h, 12), 4)
    pygame.draw.polygon(tela, (20, 16, 30), _poligono_chanfrado(r.x + 5, r.y + 5, r.w - 10, r.h - 10, 9), 1)
    for x, y in ((r.x + 12, r.y + 3), (r.right - 12, r.y + 3), (r.x + 12, r.bottom - 3), (r.right - 12, r.bottom - 3)):
        pygame.draw.rect(tela, _clarear(cor, 0.6), (x - 2, y - 2, 5, 5))        # rebites

    faixa = pygame.Rect(r.x + 16, r.y + 14, r.w - 32, 28)                      # faixa da raridade
    pygame.draw.rect(tela, tuple(c // 4 for c in cor), faixa)
    pygame.draw.rect(tela, cor, faixa, 2)
    texto(tela, fonte_pequena, RARIDADES[raridade], faixa.centerx + 10, faixa.centery, _clarear(cor, 0.3))
    texto(tela, fonte_pequena, str(indice + 1), faixa.x + 16, faixa.centery, C.AMARELO)

    centro = (r.centerx, r.y + 96)
    if raridade >= 2:                                                           # brilho pulsante
        pulso = 0.5 + 0.5 * math.sin(tempo * 3.2)
        brilho = pygame.Surface((130, 130), pygame.SRCALPHA)
        pygame.draw.circle(brilho, (*cor, int(35 + 60 * pulso)), (65, 65), 62)
        tela.blit(brilho, brilho.get_rect(center=centro))
    moldura = pygame.Rect(0, 0, 88, 88)
    moldura.center = centro
    pygame.draw.rect(tela, (12, 10, 20), moldura)
    pygame.draw.rect(tela, cor, moldura, 3)
    imagem = icones.icone(dados["icone"], 4)
    tela.blit(imagem, imagem.get_rect(center=centro))

    texto_quebrado(tela, fonte, dados["nome"], r.centerx, r.y + 158, r.w - 20, _clarear(cor, 0.35))
    pygame.draw.line(tela, cor, (r.x + 30, r.y + 232), (r.right - 30, r.y + 232), 2)
    pygame.draw.rect(tela, cor, (r.centerx - 3, r.y + 229, 6, 6))
    texto_quebrado(tela, fonte_pequena, dados["descricao"], r.centerx, r.y + 252, r.w - 28, C.BRANCO)


def paragrafo(tela, fonte, titulo, conteudo, x, y, largura, cor_titulo=C.AMARELO, cor=C.BRANCO):
    """Escreve 'Título: texto' quebrando em linhas (o título colorido). Devolve o y logo abaixo."""
    linhas = quebrar_linhas(fonte, f"{titulo}: {conteudo}", largura)
    altura = fonte.get_height()
    for i, linha in enumerate(linhas):
        posicao_y = y + i * altura
        if i == 0 and linha.startswith(titulo + ":"):
            tela.blit(fonte.render(titulo + ":", True, cor_titulo), (x, posicao_y))
            tela.blit(fonte.render(linha[len(titulo) + 1:], True, cor), (x + fonte.size(titulo + ":")[0], posicao_y))
        else:
            tela.blit(fonte.render(linha, True, cor), (x, posicao_y))
    return y + len(linhas) * altura
