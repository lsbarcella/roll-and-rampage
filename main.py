"""Jogo de combate em turnos com dados e cartas de upgrade (roguelite).

Como o programa está organizado:
    config.py      -> números, cores, textos das dicas (balanceamento)
    combate.py     -> regras do combate (sem pygame, fácil de testar)
    inimigos.py    -> o comportamento de cada inimigo (modificadores)
    cartas.py      -> as cartas de upgrade
    animacao.py    -> troca os quadros dos sprites
    personagens.py -> onde estão as imagens de cada personagem
    fundo.py       -> o fundo com camadas (parallax)
    audio.py       -> sons, música e volumes
    creditos.py    -> o texto da tela de créditos
    desenho.py     -> peças de interface (dado, barras, botões, dicas)
    main.py        -> este arquivo: janela, teclas, mouse e o "fluxo" do jogo

O jogo é uma "máquina de estados": em cada momento ele está em UMA tela
(menu, opções, créditos, combate, cartas...) e cada tela sabe o que fazer
com as teclas/mouse e como se desenhar.
"""

import math
import random
import sys

import pygame

import ajuda
import cartas
import config as C
import creditos
import desenho as D
import icones
import inimigos
import personagens
from animacao import Sprite
from audio import Audio
from combate import Combate, Lutador
from fundo import Fundo
from recursos import caminho

# As telas (estados) do jogo
MENU, OPCOES, CREDITOS, AJUDA, COMBATE, CARTAS, INTERVALO, VITORIA, DERROTA = (
    "menu", "opcoes", "creditos", "ajuda", "combate", "cartas", "intervalo", "vitoria", "derrota")

TECLAS_ACAO = {
    pygame.K_1: "atacar", pygame.K_KP1: "atacar",
    pygame.K_2: "concentrar", pygame.K_KP2: "concentrar",
    pygame.K_3: "curar", pygame.K_KP3: "curar",
}
TECLAS_CARTA = {pygame.K_1: 0, pygame.K_KP1: 0, pygame.K_2: 1, pygame.K_KP2: 1, pygame.K_3: 2, pygame.K_KP3: 2}
TECLAS_ENTER = (pygame.K_RETURN, pygame.K_KP_ENTER)

# Onde os personagens ficam na tela de combate
X_HEROI, X_INIMIGO, CHAO = 170, 630, 440
# Ícone no canto do dado, conforme o que o dado faz (por padrão, em todos os dados)
MARCAS_DADO = {"atacar": "espada_vermelha", "carregado": "espada_vermelha", "carregar": "espada_vermelha",
               "escudo": "escudo", "armadura": "escudo", "curar": "coracao", "veneno": "gota"}
ATRASO_REACAO = 0.3      # o alvo reage (dano/morte) um instante depois do golpe
DURACAO_FLUTUANTE = 1.4  # tempo que o número de dano fica subindo na tela

# Menu principal, opções e créditos (posições dos botões)
ITENS_MENU = ["Jogar", "Como jogar", "Áudio", "Créditos", "Sair"]
BOTOES_MENU = [pygame.Rect(250, 76 + i * 50, 300, 42) for i in range(len(ITENS_MENU))]
BOTAO_AJ_ANT = pygame.Rect(40, 548, 210, 40)
BOTAO_AJ_VOLTAR = pygame.Rect(290, 548, 220, 40)
BOTAO_AJ_PROX = pygame.Rect(550, 548, 210, 40)
ITENS_OPCOES = ["Música", "Efeitos", "Voltar"]
LINHAS_OPCOES = [pygame.Rect(90, 170 + i * 85, 620, 56) for i in range(2)]
BOTAO_VOLTAR_OPCOES = pygame.Rect(250, 370, 300, 48)
BOTAO_VOLTAR_CREDITOS = pygame.Rect(250, 540, 300, 44)
CARTAS_RECTS = [pygame.Rect(35 + i * 250, 105, 230, 340) for i in range(3)]
BOTAO_TROCA = pygame.Rect(230, 462, 340, 44)


def seta_esquerda(linha):
    return pygame.Rect(linha.x + 330, linha.y + 4, 48, 48)


def seta_direita(linha):
    return pygame.Rect(linha.right - 58, linha.y + 4, 48, 48)


class Jogo:
    def __init__(self):
        arquivo_fonte = str(caminho("assets", "fontes", C.FONTE))
        tamanhos = C.TAMANHOS_FONTE
        self.fonte_titulo = pygame.font.Font(arquivo_fonte, tamanhos["titulo"])
        self.fonte_grande = pygame.font.Font(arquivo_fonte, tamanhos["grande"])
        self.fonte = pygame.font.Font(arquivo_fonte, tamanhos["normal"])
        self.fonte_pequena = pygame.font.Font(arquivo_fonte, tamanhos["pequena"])
        self.fonte_dado = pygame.font.Font(arquivo_fonte, 20)   # para os números do dado de pixel art
        self.estado = MENU
        self.sair = False
        self.rng = random.Random()
        self.agenda = []        # reações atrasadas: [tempo restante, sprite, animação, voltar?]
        self.flutuantes = []    # números de dano/cura subindo: [texto, cor, x, y, tempo]
        self.dicas = []         # áreas com explicação ao passar o mouse: (retângulo, título, texto)
        self.mouse = (-1, -1)   # posição do mouse
        self.menu_indice = 0
        self.opcoes_indice = 0
        self.troca_disponivel = True   # na tela de cartas: dá para trocar as cartas 1 vez
        self.carta_hover = None
        self.pagina_ajuda = 0
        self.estado_antes_ajuda = MENU
        self.cartas_obtidas = []       # as cartas que o jogador já pegou nesta partida
        self.t_anuncio = 0.0
        self.tremor = 0.0              # a tela treme (crítico)
        self.tempo_ui = 0.0            # relógio das animações de interface

        self.audio = Audio()
        self.audio.iniciar_musica()
        self.fundo = Fundo()

        # Sprites: carregados uma vez só, no começo
        self.sprite_heroi = Sprite(personagens.HEROI, espelhar=personagens.HEROI["espelhar"])
        self.sprites_inimigos = {
            tipo: Sprite(d, espelhar=d["espelhar"], elevacao=d.get("elevacao", 0))
            for tipo, d in personagens.INIMIGOS.items()
        }
        self.sprite_inimigo = self.sprites_inimigos["esqueleto"]   # só para o menu

    # ================================================================ fluxo
    def novo_jogo(self):
        self.jogador = Lutador("Guerreiro", C.VIDA_JOGADOR, C.VIDA_JOGADOR,
                               cura_extra=C.BONUS_CURA, usos_cura=C.USOS_CURA)
        self.indice_luta = 0
        self.cartas_obtidas = []
        self.sprite_heroi.reiniciar()
        self.iniciar_luta()

    def ir_para_menu(self):
        self.estado = MENU
        self.sprite_heroi.reiniciar()               # ninguém aparece caído no menu
        for sprite in self.sprites_inimigos.values():
            sprite.reiniciar()

    def iniciar_luta(self):
        dados = C.INIMIGOS[self.indice_luta]
        self.dados_inimigo = dados
        self.inimigo = inimigos.criar(dados)
        self.sprite_inimigo = self.sprites_inimigos[dados["tipo"]]
        self.sprite_inimigo.reiniciar()
        self.agenda = []
        self.combate = Combate(self.jogador, self.inimigo, self.rng)
        # O que está sendo MOSTRADO na tela (pode atrasar em relação às regras,
        # porque a tela revela um evento de cada vez).
        self.barra_jogador = D.BarraVida(40, 74, 300, self.jogador.vida_max, self.jogador.vida)
        self.barra_inimigo = D.BarraVida(460, 74, 300, self.inimigo.vida_max, self.inimigo.vida)
        self.flutuantes = []
        self.status = {"veneno": 0, "armadura": self.inimigo.armadura, "carregando": False,
                       "escudo": 0, "concentrado": False}
        self.tremor = 0.0
        self.dados_exibidos = []
        self.cor_dados = C.AZUL
        self.fila = []
        self.evento = None
        self.mensagem = f"{dados['descricao']}"
        self.estado = COMBATE
        self.anunciar_vez()

    def anunciar_vez(self):
        """Mostra "SUA VEZ!" (com som) e só depois libera os botões."""
        self.fase = "anunciando"          # "anunciando" -> "escolher" (espera tecla) -> "animando"
        self.t_anuncio = 0.0
        self.dados_exibidos = []
        self.audio.tocar("sua_vez")

    def escolher(self, acao):
        if self.fase != "escolher":
            return
        if not self.combate.pode_fazer(acao):
            self.mensagem = "Você não tem mais curas!"
            return
        self.fila = self.combate.turno(acao)   # as regras resolvem tudo de uma vez...
        self.fase = "animando"                 # ...e a tela conta a história aos poucos
        self.proximo_evento()

    def proximo_evento(self):
        if not self.fila:
            self.evento = None
            self.dados_exibidos = []         # o dado some quando o turno acaba
            self.terminar_turno()
            return
        self.evento = self.fila.pop(0)
        self.t_evento = 0.0
        self.t_giro = 0.0
        self.cor_dados = {"jogador": C.AZUL, "inimigo": C.VERMELHO}[self.evento.quem]
        if self.evento.acao == "veneno":
            self.cor_dados = C.ROXO
        elif self.evento.acao == "armadura":
            self.cor_dados = C.CINZA
        elif self.evento.acao == "escudo":
            self.cor_dados = C.CIANO
        if self.evento.dados:
            # etapa 1: o dado rola (depois vêm "resultado" e "efeito")
            self.fase_evento = "rolando"
            self.dados_exibidos = [(lados, random.randint(1, lados)) for lados, _ in self.evento.dados]
            quem = self.jogador.nome if self.evento.quem == "jogador" else self.inimigo.nome
            self.mensagem = f"{quem} rola o dado..."
        else:                                    # ações sem dado (ex.: defender) vão direto ao efeito
            self.fase_evento = "efeito"
            self.dados_exibidos = []
            self.aplicar_efeito()

    def aplicar_efeito(self):
        """Etapa 3: aplica o efeito na tela: texto, barras de vida, números, sons e animações."""
        ev = self.evento
        vida_jogador_antes, vida_inimigo_antes = self.barra_jogador.alvo, self.barra_inimigo.alvo
        self.mensagem = ev.texto
        self.barra_jogador.definir(ev.vida_jogador)
        self.barra_inimigo.definir(ev.vida_inimigo)
        self.status = {"veneno": ev.veneno, "armadura": ev.armadura, "carregando": ev.carregando,
                       "escudo": ev.escudo, "concentrado": ev.concentrado}

        # --- números flutuantes: quanto de dano/cura cada um sofreu
        dano_jogador = vida_jogador_antes - ev.vida_jogador
        dano_inimigo = vida_inimigo_antes - ev.vida_inimigo
        topo_inimigo = CHAO - 200 - self.sprite_inimigo.elevacao
        if dano_jogador > 0:
            self.flutuar(f"-{dano_jogador}", C.VERMELHO, X_HEROI, CHAO - 215)
        elif dano_jogador < 0:
            self.flutuar(f"+{-dano_jogador}", C.VERDE, X_HEROI, CHAO - 215)
        if dano_inimigo > 0:
            self.flutuar(f"-{dano_inimigo}", C.VERMELHO, X_INIMIGO, topo_inimigo)
        elif ev.quem == "jogador" and ev.acao == "atacar":
            self.flutuar("DESVIOU!" if "desviou" in ev.texto else "0", C.BRANCO, X_INIMIGO, topo_inimigo)
        if ev.quem == "inimigo" and ev.acao in ("atacar", "carregado") and dano_jogador == 0:
            self.flutuar("BLOQUEOU!", C.AMARELO, X_HEROI, CHAO - 215)
        if ev.critico and (ev.quem == "inimigo" or dano_inimigo > 0):
            if ev.quem == "jogador":
                self.flutuar("CRÍTICO!", C.LARANJA, X_INIMIGO, topo_inimigo + 48)
            else:
                self.flutuar("CRÍTICO!", C.LARANJA, X_HEROI, CHAO - 215 + 48)
            self.tremor = 0.4
        if ev.extra:
            self.flutuar("GOLPE DUPLO!", C.AMARELO, X_HEROI + 20, CHAO - 175)

        # --- sons
        if ev.acao == "escudo":
            self.flutuar(f"+{ev.escudo} escudo", C.CIANO, X_HEROI, CHAO - 215)
            self.audio.tocar("defesa")
        elif ev.critico and (ev.quem == "inimigo" or dano_inimigo > 0):
            self.audio.tocar("critico")
        elif ev.acao == "concentrar":
            self.audio.tocar("carregar")
        elif ev.acao == "curar":
            self.audio.tocar("cura")
        elif ev.acao == "veneno":
            self.audio.tocar("veneno")
        elif ev.acao == "carregar":
            self.audio.tocar("carregar")
        elif ev.acao == "armadura":
            self.audio.tocar("defesa")
        elif dano_jogador > 0 or dano_inimigo > 0:
            self.audio.tocar("golpe")
            if dano_jogador > 0:
                self.audio.tocar("dano")
        elif ev.quem == "jogador" and ev.acao == "atacar":
            self.audio.tocar("esquiva")
        elif ev.quem == "inimigo" and ev.acao in ("atacar", "carregado"):
            self.audio.tocar("defesa")          # o escudo absorveu tudo

        # --- animações dos sprites
        if ev.quem == "jogador" and ev.acao == "atacar":
            self.sprite_heroi.tocar("ataque2" if ev.extra else "ataque")
            if dano_inimigo > 0:
                self.reagir(self.sprite_inimigo, ev.vida_inimigo, ATRASO_REACAO)
        elif ev.quem == "inimigo":
            if ev.acao in ("atacar", "carregado"):
                self.sprite_inimigo.tocar("ataque")
            elif ev.acao == "armadura":
                self.sprite_inimigo.tocar("escudo")
            if dano_jogador > 0:
                atraso = ATRASO_REACAO if ev.acao in ("atacar", "carregado") else 0.0
                self.reagir(self.sprite_heroi, ev.vida_jogador, atraso)

    def flutuar(self, conteudo, cor, x, y):
        self.flutuantes.append([conteudo, cor, x, y, 0.0])

    def reagir(self, sprite, vida_restante, atraso):
        """Agenda a reação de quem levou o golpe: dano, ou morte se a vida chegou a 0."""
        if vida_restante <= 0:
            self.agenda.append([atraso, sprite, "morte", False])
        else:
            self.agenda.append([atraso, sprite, "dano", True])

    def terminar_turno(self):
        if self.combate.terminou:
            if not self.combate.jogador_venceu:
                self.estado = DERROTA
                self.audio.tocar("derrota")
            elif self.indice_luta == len(C.INIMIGOS) - 1:
                self.estado = VITORIA
                self.audio.tocar("vitoria")
            else:
                self.cura_recebida = self.jogador.curar_entre_lutas()
                self.opcoes = cartas.sortear(self.jogador, self.rng)
                self.troca_disponivel = True
                self.carta_hover = None
                self.estado = CARTAS
                self.audio.tocar("carta")
        else:
            self.mensagem = "Escolha uma ação."
            self.anunciar_vez()

    # ================================================================ menus (teclado e mouse)
    def ativar_menu(self, indice):
        self.audio.tocar("menu_ok")
        if indice == 0:
            self.novo_jogo()
        elif indice == 1:
            self.abrir_ajuda()
        elif indice == 2:
            self.opcoes_indice = 0
            self.estado = OPCOES
        elif indice == 3:
            self.estado = CREDITOS
        else:
            self.sair = True

    def abrir_ajuda(self):
        """Abre a tela "Como jogar" e, ao fechar, volta para onde estava (o combate fica pausado)."""
        self.estado_antes_ajuda = self.estado
        self.pagina_ajuda = 0
        self.estado = AJUDA

    def mudar_pagina_ajuda(self, passo):
        nova = min(len(ajuda.TITULOS) - 1, max(0, self.pagina_ajuda + passo))
        if nova != self.pagina_ajuda:
            self.pagina_ajuda = nova
            self.audio.tocar("menu_mover")

    def escolher_carta(self, indice):
        if indice >= len(self.opcoes):
            return
        self.audio.tocar("carta")
        self.carta_escolhida = self.opcoes[indice]
        self.cartas_obtidas.append(self.carta_escolhida)
        cartas.aplicar(self.carta_escolhida, self.jogador)
        self.estado = INTERVALO

    def trocar_cartas(self):
        """Sorteia 3 cartas novas (diferentes das atuais). Só vale uma vez por tela de cartas."""
        if not self.troca_disponivel:
            return
        self.troca_disponivel = False
        self.opcoes = cartas.sortear(self.jogador, self.rng, excluir=[c["nome"] for c in self.opcoes])
        self.audio.tocar("carta")

    def mudar_volume(self, indice, direcao):
        passo = 0.1 * direcao
        if indice == 0:
            self.audio.mudar_musica(passo)
        elif indice == 1:
            self.audio.mudar_efeitos(passo)

    def tratar_tecla(self, tecla):
        if tecla == pygame.K_F1 and self.estado in (COMBATE, CARTAS, INTERVALO):
            self.abrir_ajuda()
            return
        if self.estado == MENU:
            if tecla == pygame.K_UP:
                self.menu_indice = (self.menu_indice - 1) % len(ITENS_MENU)
                self.audio.tocar("menu_mover")
            elif tecla == pygame.K_DOWN:
                self.menu_indice = (self.menu_indice + 1) % len(ITENS_MENU)
                self.audio.tocar("menu_mover")
            elif tecla in TECLAS_ENTER:
                self.ativar_menu(self.menu_indice)
            elif tecla == pygame.K_ESCAPE:
                self.sair = True
        elif self.estado == OPCOES:
            if tecla == pygame.K_UP:
                self.opcoes_indice = (self.opcoes_indice - 1) % len(ITENS_OPCOES)
                self.audio.tocar("menu_mover")
            elif tecla == pygame.K_DOWN:
                self.opcoes_indice = (self.opcoes_indice + 1) % len(ITENS_OPCOES)
                self.audio.tocar("menu_mover")
            elif tecla in (pygame.K_LEFT, pygame.K_RIGHT):
                self.mudar_volume(self.opcoes_indice, -1 if tecla == pygame.K_LEFT else 1)
            elif tecla in TECLAS_ENTER and self.opcoes_indice == 2:
                self.audio.tocar("menu_ok")
                self.estado = MENU
            elif tecla == pygame.K_ESCAPE:
                self.estado = MENU
        elif self.estado == CREDITOS:
            if tecla in TECLAS_ENTER or tecla == pygame.K_ESCAPE:
                self.audio.tocar("menu_ok")
                self.estado = MENU
        elif self.estado == AJUDA:
            if tecla == pygame.K_LEFT:
                self.mudar_pagina_ajuda(-1)
            elif tecla == pygame.K_RIGHT:
                self.mudar_pagina_ajuda(1)
            elif tecla in TECLAS_ENTER or tecla == pygame.K_ESCAPE:
                self.audio.tocar("menu_ok")
                self.estado = self.estado_antes_ajuda
        elif self.estado == COMBATE:
            if tecla in TECLAS_ACAO:
                self.escolher(TECLAS_ACAO[tecla])
            elif tecla == pygame.K_ESCAPE:
                self.ir_para_menu()
        elif self.estado == CARTAS:
            if tecla in TECLAS_CARTA:
                self.escolher_carta(TECLAS_CARTA[tecla])
            elif tecla == pygame.K_r:
                self.trocar_cartas()
            elif tecla == pygame.K_ESCAPE:
                self.ir_para_menu()
        elif self.estado == INTERVALO:
            if tecla in TECLAS_ENTER:
                self.indice_luta += 1
                self.iniciar_luta()
            elif tecla == pygame.K_ESCAPE:
                self.ir_para_menu()
        elif self.estado in (VITORIA, DERROTA):
            if tecla in TECLAS_ENTER or tecla == pygame.K_ESCAPE:
                self.ir_para_menu()

    def tratar_mouse_movimento(self, posicao):
        self.mouse = posicao
        if self.estado == MENU:
            for i, retangulo in enumerate(BOTOES_MENU):
                if retangulo.collidepoint(posicao) and self.menu_indice != i:
                    self.menu_indice = i
                    self.audio.tocar("menu_mover")
        elif self.estado == OPCOES:
            for i, linha in enumerate(LINHAS_OPCOES):
                if linha.collidepoint(posicao):
                    self.opcoes_indice = i
            if BOTAO_VOLTAR_OPCOES.collidepoint(posicao):
                self.opcoes_indice = 2
        elif self.estado == CARTAS:
            self.carta_hover = next((i for i, r in enumerate(CARTAS_RECTS[:len(self.opcoes)])
                                     if r.collidepoint(posicao)), None)

    def tratar_mouse_clique(self, posicao):
        if self.estado == MENU:
            for i, retangulo in enumerate(BOTOES_MENU):
                if retangulo.collidepoint(posicao):
                    self.menu_indice = i
                    self.ativar_menu(i)
        elif self.estado == OPCOES:
            for i, linha in enumerate(LINHAS_OPCOES):
                if seta_esquerda(linha).collidepoint(posicao):
                    self.opcoes_indice = i
                    self.mudar_volume(i, -1)
                elif seta_direita(linha).collidepoint(posicao):
                    self.opcoes_indice = i
                    self.mudar_volume(i, 1)
            if BOTAO_VOLTAR_OPCOES.collidepoint(posicao):
                self.audio.tocar("menu_ok")
                self.estado = MENU
        elif self.estado == CREDITOS:
            if BOTAO_VOLTAR_CREDITOS.collidepoint(posicao):
                self.audio.tocar("menu_ok")
                self.estado = MENU
        elif self.estado == AJUDA:
            if BOTAO_AJ_ANT.collidepoint(posicao):
                self.mudar_pagina_ajuda(-1)
            elif BOTAO_AJ_PROX.collidepoint(posicao):
                self.mudar_pagina_ajuda(1)
            elif BOTAO_AJ_VOLTAR.collidepoint(posicao):
                self.audio.tocar("menu_ok")
                self.estado = self.estado_antes_ajuda
        elif self.estado == CARTAS:
            for i, retangulo in enumerate(CARTAS_RECTS[:len(self.opcoes)]):
                if retangulo.collidepoint(posicao):
                    self.escolher_carta(i)
                    return
            if BOTAO_TROCA.collidepoint(posicao):
                self.trocar_cartas()

    # ================================================================ tempo
    def atualizar(self, dt):
        """Chamado todo quadro; dt = segundos desde o quadro anterior."""
        self.fundo.atualizar(dt)
        self.tempo_ui += dt
        self.tremor = max(0.0, self.tremor - dt)
        self.sprite_heroi.atualizar(dt)
        for sprite in self.sprites_inimigos.values():
            sprite.atualizar(dt)
        for item in list(self.agenda):         # reações atrasadas
            item[0] -= dt
            if item[0] <= 0:
                item[1].tocar(item[2], voltar=item[3])
                self.agenda.remove(item)
        if self.estado == COMBATE:
            self.barra_jogador.atualizar(dt)
            self.barra_inimigo.atualizar(dt)
            for f in list(self.flutuantes):
                f[4] += dt
                if f[4] >= DURACAO_FLUTUANTE:
                    self.flutuantes.remove(f)

        if self.estado != COMBATE:
            return
        if self.fase == "anunciando":              # aviso de "sua vez" antes de liberar os botões
            self.t_anuncio += dt
            if self.t_anuncio >= C.TEMPO_ANUNCIO:
                self.fase = "escolher"
            return
        if self.fase != "animando":
            return
        self.t_evento += dt
        ev = self.evento
        if self.fase_evento == "rolando":
            self.t_giro -= dt
            if self.t_giro <= 0:               # troca a face; a troca fica cada vez mais lenta
                self.dados_exibidos = [(lados, random.randint(1, lados)) for lados, _ in ev.dados]
                progresso = min(1.0, self.t_evento / C.TEMPO_ROLAR)
                self.t_giro = 0.05 + 0.30 * progresso ** 2
                self.audio.tocar("tique")
            if self.t_evento >= C.TEMPO_ROLAR:  # o dado parou: mostra o resultado
                self.dados_exibidos = list(ev.dados)
                self.mensagem = ev.rolagem
                self.fase_evento = "resultado"
                self.t_evento = 0.0
                self.audio.tocar("dado_final")
        elif self.fase_evento == "resultado":
            if self.t_evento >= C.TEMPO_RESULTADO:
                self.fase_evento = "efeito"
                self.t_evento = 0.0
                self.aplicar_efeito()
        elif self.t_evento >= C.TEMPO_EFEITO:
            self.proximo_evento()

    # ================================================================ desenho
    def desenhar(self, tela):
        self.dicas = []
        if self.estado == MENU:
            self.desenhar_menu(tela)
        elif self.estado == OPCOES:
            self.desenhar_opcoes(tela)
        elif self.estado == CREDITOS:
            self.desenhar_creditos(tela)
        elif self.estado == AJUDA:
            self.desenhar_ajuda(tela)
        elif self.estado == COMBATE:
            self.desenhar_combate(tela)
        elif self.estado == CARTAS:
            self.desenhar_cartas(tela)
        elif self.estado == INTERVALO:
            self.desenhar_intervalo(tela)
        else:
            self.desenhar_fim(tela)
        if self.tremor > 0:                              # crítico: a tela treme um pouquinho
            copia = tela.copy()
            forca = int(10 * self.tremor / 0.4) + 1
            tela.fill((0, 0, 0))
            tela.blit(copia, (random.randint(-forca, forca), random.randint(-forca, forca)))
        for retangulo, titulo, texto in self.dicas:     # tooltip: por cima de tudo
            if retangulo.collidepoint(self.mouse):
                D.dica(tela, self.fonte, self.fonte_pequena, titulo, texto, self.mouse)
                break

    def fundo_com_sombra(self, tela, alfa=150):
        """Fundo + uma película escura, para os textos ficarem legíveis."""
        self.fundo.desenhar(tela)
        pelicula = pygame.Surface((C.LARGURA, C.ALTURA), pygame.SRCALPHA)
        pelicula.fill((10, 10, 18, alfa))
        tela.blit(pelicula, (0, 0))

    def painel(self, tela, retangulo, alfa=200):
        pelicula = pygame.Surface(retangulo.size, pygame.SRCALPHA)
        pelicula.fill((12, 12, 22, alfa))
        tela.blit(pelicula, retangulo)
        pygame.draw.rect(tela, C.CINZA, retangulo, 2)

    def desenhar_menu(self, tela):
        self.fundo_com_sombra(tela, 90)
        cx = C.LARGURA // 2
        D.texto_sombra(tela, self.fonte_grande, C.TITULO, cx, 38, C.AMARELO)      # nome do jogo
        for i, nome in enumerate(ITENS_MENU):
            D.botao(tela, self.fonte, BOTOES_MENU[i], nome, self.menu_indice == i)
        # controles (o enunciado pede os comandos escritos na tela do menu)
        painel = pygame.Rect(70, 345, 660, 215)
        self.painel(tela, painel)
        D.texto(tela, self.fonte, "Controles", cx, painel.y + 24, C.AMARELO)
        linhas = [
            "1 Atacar    2 Concentrar    3 Curar",
            "1 / 2 / 3: escolher carta   |   R: trocar cartas",
            "Setas + Enter: menus   |   Esc: voltar",
            "Mouse nos status e cartas: dicas   |   F1: ajuda",
            "Derrote os 4 monstros para vencer!",
        ]
        for i, linha in enumerate(linhas):
            D.texto(tela, self.fonte_pequena, linha, cx, painel.y + 66 + i * 29, C.BRANCO if i != 4 else C.VERDE)
        self.sprite_heroi.desenhar(tela, 100, 335)
        self.sprites_inimigos["esqueleto"].desenhar(tela, 700, 335)

    def desenhar_opcoes(self, tela):
        self.fundo_com_sombra(tela, 160)
        cx = C.LARGURA // 2
        D.texto(tela, self.fonte_titulo, "Áudio", cx, 70, C.AMARELO)
        valores = [self.audio.volume_musica, self.audio.volume_efeitos]
        for i, nome in enumerate(ITENS_OPCOES[:2]):
            linha = LINHAS_OPCOES[i]
            selecionada = self.opcoes_indice == i
            self.painel(tela, linha, 220 if selecionada else 120)
            if selecionada:
                pygame.draw.rect(tela, C.AMARELO, linha, 3)
            D.texto(tela, self.fonte, nome, linha.x + 24, linha.centery - self.fonte.get_height() // 2 + 2,
                    C.AMARELO if selecionada else C.BRANCO, centro=False)
            esquerda, direita = seta_esquerda(linha), seta_direita(linha)
            for seta, simbolo in ((esquerda, "<"), (direita, ">")):
                pygame.draw.rect(tela, (38, 38, 56), seta, border_radius=6)
                pygame.draw.rect(tela, C.BRANCO, seta, 2, border_radius=6)
                D.texto(tela, self.fonte, simbolo, seta.centerx, seta.centery)
            blocos = int(round(valores[i] * 10))
            for b in range(10):                               # barrinha de 10 blocos
                bloco = pygame.Rect(esquerda.right + 14 + b * 15, linha.y + 14, 12, 28)
                pygame.draw.rect(tela, C.VERDE if b < blocos else C.CINZA_ESCURO, bloco)
            D.texto(tela, self.fonte_pequena, f"{blocos * 10}%", linha.x + 190, linha.centery, C.BRANCO)
        D.botao(tela, self.fonte, BOTAO_VOLTAR_OPCOES, "Voltar", self.opcoes_indice == 2)
        D.texto(tela, self.fonte_pequena, "Setas esquerda/direita ou mouse para ajustar. Esc volta.", cx, 460, C.CINZA)
        if not self.audio.ativo:
            D.texto(tela, self.fonte_pequena, "Nenhuma saída de áudio encontrada neste computador.", cx, 500, C.VERMELHO)

    def desenhar_creditos(self, tela):
        self.fundo_com_sombra(tela, 170)
        cx = C.LARGURA // 2
        D.texto(tela, self.fonte_titulo, "Créditos", cx, 55, C.AMARELO)
        y = 100
        for titulo, linhas in creditos.SECOES:
            D.texto(tela, self.fonte, titulo, cx, y, C.AMARELO)
            y += 26
            for linha in linhas:
                D.texto(tela, self.fonte_pequena, linha, cx, y, C.BRANCO)
                y += 23
            y += 8
        D.botao(tela, self.fonte, BOTAO_VOLTAR_CREDITOS, "Voltar", True)

    def desenhar_status(self, tela, x, y, itens):
        """Escreve uma linha de status; cada item tem uma dica (tooltip) ao passar o mouse."""
        separador = " · "
        for i, (conteudo, cor, titulo, texto) in enumerate(itens):
            if i:
                D.texto(tela, self.fonte_pequena, separador, x, y, C.CINZA, centro=False)
                x += self.fonte_pequena.size(separador)[0]
            D.texto(tela, self.fonte_pequena, conteudo, x, y, cor, centro=False)
            largura = self.fonte_pequena.size(conteudo)[0]
            self.dicas.append((pygame.Rect(x - 2, y - 2, largura + 4, self.fonte_pequena.get_height() + 4), titulo, texto))
            x += largura

    def desenhar_combate(self, tela):
        self.fundo.desenhar(tela)
        chao = pygame.Surface((C.LARGURA, C.ALTURA - CHAO), pygame.SRCALPHA)   # faixa escura embaixo, para o texto
        chao.fill((12, 12, 22, 215))
        tela.blit(chao, (0, CHAO))
        pygame.draw.line(tela, C.CINZA, (0, CHAO), (C.LARGURA, CHAO), 2)
        topo = pygame.Surface((C.LARGURA, 190), pygame.SRCALPHA)           # faixa escura em cima, para os status
        for y in range(190):
            topo.fill((10, 10, 20, int(205 * (1 - y / 190) ** 0.8)), (0, y, C.LARGURA, 1))
        tela.blit(topo, (0, 0))
        cx = C.LARGURA // 2
        j = self.jogador
        D.texto(tela, self.fonte, f"Luta {self.indice_luta + 1} de {len(C.INIMIGOS)}", cx, 24, C.CINZA)
        D.texto(tela, self.fonte_pequena, "Esc - Menu", C.LARGURA - 75, 24, C.CINZA)
        self.barra_jogador.desenhar(tela, self.fonte_pequena, j.nome)
        self.barra_inimigo.desenhar(tela, self.fonte_pequena, self.inimigo.nome)

        # status do jogador (embaixo da barra de vida dele)
        dano = f"{'melhor de ' if j.dados_ataque > 1 else ''}{j.dados_ataque}d{C.LADOS_DADO_JOGADOR}"
        if j.dano_extra:
            dano += f"+{j.dano_extra}"
        dicas = C.DICAS
        self.desenhar_status(tela, 40, 112, [
            (f"Dano {dano}", C.CINZA, *dicas["dano"]),
            (f"Cura +{j.cura_extra}", C.CINZA, *dicas["cura"]),
        ])
        poderes = []                                   # o que as cartas já deram
        if j.chance_critico > 0:
            poderes.append((f"Crítico {round(j.chance_critico * 100)}%", C.LARANJA, *dicas["critico"]))
        if j.chance_duplo > 0:
            poderes.append((f"Duplo {round(j.chance_duplo * 100)}%", C.AMARELO, *dicas["duplo"]))
        if j.escudo_dados > 0 or j.escudo_d4 > 0:
            dados_escudo = ([f"{j.escudo_dados}d3"] if j.escudo_dados else []) + ([f"{j.escudo_d4}d4"] if j.escudo_d4 else [])
            poderes.append((f"Barreira {'+'.join(dados_escudo)}", C.CIANO, *dicas["barreira"]))
        if poderes:
            self.desenhar_status(tela, 40, 138, poderes)
        agora = []                                     # o que está valendo agora
        if self.status["veneno"] > 0:
            agora.append((f"Envenenado: {self.status['veneno']} turnos", C.ROXO, *dicas["veneno"]))
        if self.status["concentrado"]:
            agora.append(("Concentrado", C.AMARELO, *dicas["concentrado"]))
        if self.status["escudo"] > 0:
            agora.append((f"Escudo {self.status['escudo']}", C.CIANO, *dicas["escudo"]))
        if agora:
            self.desenhar_status(tela, 40, 164, agora)

        # status do inimigo
        d = self.dados_inimigo
        self.desenhar_status(tela, 460, 112, [
            (d["modificador"], C.AMARELO, d["modificador"], d["dica"]),
            (f"dano {d['dado']}", C.CINZA, *dicas["dano_inimigo"]),
        ])
        extras = []
        if self.inimigo.tipo == "esqueleto":
            extras.append((f"Armadura {self.status['armadura']}", C.AMARELO, *dicas["armadura"]))
        if self.inimigo.tipo == "cogumelo" and self.status["veneno"] > 0:
            extras.append(("Na defensiva", C.AMARELO, *dicas["defensiva"]))
        if self.status["carregando"]:
            extras.append(("Carregando!", (255, 120, 110), *dicas["carregando"]))
        if extras:
            self.desenhar_status(tela, 460, 138, extras)

        # personagens
        self.sprite_inimigo.desenhar(tela, X_INIMIGO, CHAO)
        self.desenhar_aura_fundo(tela)
        self.sprite_heroi.desenhar(tela, X_HEROI, CHAO)
        self.desenhar_cartas_obtidas(tela)
        self.desenhar_dados(tela)
        self.desenhar_aviso_de_turno(tela)

        for conteudo, cor, x, y, t in self.flutuantes:
            D.texto_flutuante(tela, self.fonte_grande, conteudo, x, y, cor, t / DURACAO_FLUTUANTE)
        D.texto_quebrado(tela, self.fonte, self.mensagem, cx, 466, 760)
        self.desenhar_botoes(tela)

    def desenhar_dados(self, tela):
        """Os dados aparecem perto de QUEM está rolando: à esquerda (herói) ou à direita (inimigo)."""
        if not self.dados_exibidos or self.evento is None:
            return
        jogador_rola = self.evento.quem == "jogador"
        ancora = X_HEROI + 150 if jogador_rola else X_INIMIGO - 150
        nome = self.jogador.nome if jogador_rola else self.inimigo.nome
        D.texto_sombra(tela, self.fonte_pequena, f"{nome} rola", ancora, 232, self.cor_dados)
        marca = MARCAS_DADO.get(self.evento.acao)          # ícone que mostra PARA QUE serve o dado
        # depois que os dados param, os que não valeram (o menor) ficam acinzentados
        descartados = self.evento.descartados if self.fase_evento in ("resultado", "efeito") else []
        n = len(self.dados_exibidos)
        for i, (lados, valor) in enumerate(self.dados_exibidos):
            x = ancora + (i - (n - 1) / 2) * 92
            D.dado(tela, self.fonte_dado, self.fonte_pequena, int(x), 332, valor, lados, cor_borda=self.cor_dados, marca=marca,
                   apagado=i in descartados)

    def quem_age(self):
        """De quem é a vez agora: 'jogador', 'inimigo' ou None."""
        if self.fase in ("anunciando", "escolher"):
            return "jogador"
        return self.evento.quem if self.evento is not None else None

    def desenhar_aviso_de_turno(self, tela):
        """Texto no centro dizendo de quem é a vez (e pulsando quando é a SUA vez)."""
        cx = C.LARGURA // 2
        pulso = 0.5 + 0.5 * math.sin(self.tempo_ui * 7)
        if self.fase == "anunciando":
            cor = tuple(int(a + (255 - a) * pulso) for a in C.AMARELO)
            D.texto_sombra(tela, self.fonte_titulo, "SUA VEZ!", cx, 224, cor)
        elif self.fase == "escolher":
            D.texto_sombra(tela, self.fonte_grande, "SUA VEZ", cx, 224, C.AMARELO)
        elif self.evento is not None and self.evento.quem == "jogador":
            D.texto_sombra(tela, self.fonte, "SUA AÇÃO", cx, 204, (150, 200, 255))
        elif self.evento is not None:
            D.texto_sombra(tela, self.fonte, f"VEZ DO {self.inimigo.nome.upper()}", cx, 204, (255, 120, 120))

    def desenhar_cartas_obtidas(self, tela):
        """As cartas que você já pegou (ícones pequenos; passe o mouse para ver o que fazem)."""
        grupos = {}
        for carta in self.cartas_obtidas:
            grupos.setdefault(carta["nome"], [carta, 0])[1] += 1
        x, y = 40, 192
        for carta, quantidade in grupos.values():
            cor = D.CORES_RARIDADE[carta["raridade"]]
            caixa = pygame.Rect(x, y, 36, 36)
            pygame.draw.rect(tela, (14, 12, 22), caixa)
            pygame.draw.rect(tela, cor, caixa, 2)
            tela.blit(icones.icone(carta["icone"], 2), (x + 2, y + 2))
            if quantidade > 1:
                D.texto_sombra(tela, self.fonte_pequena, f"x{quantidade}", caixa.right - 10, caixa.bottom - 9, C.BRANCO)
            titulo = carta["nome"] + (f" (x{quantidade})" if quantidade > 1 else "")
            texto = f"[{cartas.RARIDADES[carta['raridade']]}] {carta['descricao']}"
            if quantidade > 1:
                texto += f". Você tem {quantidade} destas e os efeitos se somam."
            self.dicas.append((caixa, titulo, texto))
            x += 42

    def desenhar_aura_fundo(self, tela):
        """Atrás do herói: bolha azul quando há escudo, brilho dourado no chão quando está concentrado."""
        pulso = 0.5 + 0.5 * math.sin(self.tempo_ui * 5)
        ator = self.quem_age()                      # anel no chão de quem está jogando agora
        if ator is not None:
            x = X_HEROI if ator == "jogador" else X_INIMIGO
            cor = (C.AMARELO if self.fase in ("anunciando", "escolher") else C.AZUL) if ator == "jogador" else C.VERMELHO
            anel = pygame.Surface((230, 56), pygame.SRCALPHA)
            pygame.draw.ellipse(anel, (*cor, int(40 + 40 * pulso)), (0, 0, 230, 56))
            pygame.draw.ellipse(anel, (*cor, int(150 + 90 * pulso)), (0, 0, 230, 56), 4)
            tela.blit(anel, anel.get_rect(center=(x, CHAO - 2)))
        if self.status["escudo"] > 0:
            bolha = pygame.Surface((260, 260), pygame.SRCALPHA)
            pygame.draw.circle(bolha, (*C.CIANO, 38), (130, 130), 125)
            pygame.draw.circle(bolha, (*C.CIANO, 150), (130, 130), 125, 3)
            tela.blit(bolha, bolha.get_rect(center=(X_HEROI, CHAO - 105)))
        if self.status["concentrado"]:
            brilho = pygame.Surface((200, 60), pygame.SRCALPHA)
            pygame.draw.ellipse(brilho, (*C.AMARELO, int(70 + 80 * pulso)), (0, 0, 200, 60))
            pygame.draw.ellipse(brilho, (*C.BRANCO, int(120 + 100 * pulso)), (40, 14, 120, 32), 3)
            tela.blit(brilho, brilho.get_rect(center=(X_HEROI, CHAO - 6)))

    def desenhar_botoes(self, tela):
        """Os botões só ficam ativos na SUA vez; no resto do tempo aparecem apagados (desabilitados)."""
        ativo = self.fase == "escolher"
        botoes = [
            ("1  Atacar", True),
            ("2  Concentrar", True),
            (f"3  Curar ({self.jogador.usos_cura})", self.jogador.usos_cura > 0),
        ]
        largura, altura, espaco = 225, 40, 18
        x = (C.LARGURA - (3 * largura + 2 * espaco)) // 2
        pulso = 0.5 + 0.5 * math.sin(self.tempo_ui * 6)
        for nome, disponivel in botoes:
            habilitado = ativo and disponivel
            retangulo = pygame.Rect(x, 552, largura, altura)
            if habilitado:
                borda = tuple(int(a + (255 - a) * pulso * 0.5) for a in C.AMARELO)
                pygame.draw.rect(tela, (44, 44, 66), retangulo, border_radius=8)
                pygame.draw.rect(tela, borda, retangulo, 3, border_radius=8)
                D.texto(tela, self.fonte, nome, retangulo.centerx, retangulo.centery, C.BRANCO)
            else:                                           # desabilitado: escuro, sem brilho
                pygame.draw.rect(tela, (18, 18, 26), retangulo, border_radius=8)
                pygame.draw.rect(tela, (62, 62, 76), retangulo, 2, border_radius=8)
                D.texto(tela, self.fonte, nome, retangulo.centerx, retangulo.centery, (84, 84, 98))
            x += largura + espaco

    def desenhar_ajuda(self, tela):
        self.fundo_com_sombra(tela, 205)
        cx = C.LARGURA // 2
        pagina = self.pagina_ajuda
        D.texto(tela, self.fonte_grande, ajuda.TITULOS[pagina], cx, 38, C.AMARELO)
        D.texto(tela, self.fonte_pequena, f"{pagina + 1}/{len(ajuda.TITULOS)}", C.LARGURA - 50, 38, C.CINZA)
        x, y, largura = 50, 76, 700
        pequena = self.fonte_pequena
        if pagina in (0, 1):
            for titulo, texto in (ajuda.COMO_JOGAR_1, ajuda.COMO_JOGAR_2)[pagina]:
                y = D.paragrafo(tela, pequena, titulo, texto, x, y, largura) + 12
        elif pagina in (2, 3):
            for titulo, texto in ajuda.status(pagina - 2):
                y = D.paragrafo(tela, pequena, titulo, texto, x, y, largura) + 18
        elif pagina in (4, 5):
            for dados in ajuda.monstros(pagina - 4):
                quadro = self.sprites_inimigos[dados["tipo"]].animacoes["parado"].quadros[0]
                altura = 120
                imagem = pygame.transform.scale(quadro, (int(quadro.get_width() * altura / quadro.get_height()), altura))
                tela.blit(imagem, imagem.get_rect(center=(x + 80, y + 70)))
                y2 = D.paragrafo(tela, self.fonte, dados["nome"], f"vida {dados['vida']}, dano {dados['dado']}",
                                 x + 190, y, 520, C.VERDE)
                y2 = D.paragrafo(tela, pequena, dados["modificador"], dados["dica"], x + 190, y2 + 4, 520, C.AMARELO)
                y = max(y + 150, y2) + 22
        else:
            if pagina == 6:
                D.texto(tela, pequena, "Mais rara = mais forte e mais difícil de aparecer:", cx, 82)
                for i, nome in enumerate(cartas.RARIDADES):
                    cor = D.CORES_RARIDADE[i]
                    caixa = pygame.Rect(105 + i * 160, 104, 140, 26)
                    pygame.draw.rect(tela, tuple(c // 4 for c in cor), caixa)
                    pygame.draw.rect(tela, cor, caixa, 2)
                    D.texto(tela, pequena, nome, caixa.centerx, caixa.centery, cor)
                y = 146
            for carta in ajuda.cartas_da_pagina(pagina - 6):
                cor = D.CORES_RARIDADE[carta["raridade"]]
                caixa = pygame.Rect(x, y, 40, 40)
                pygame.draw.rect(tela, (14, 12, 22), caixa)
                pygame.draw.rect(tela, cor, caixa, 2)
                tela.blit(icones.icone(carta["icone"], 2), (x + 4, y + 4))
                y2 = D.paragrafo(tela, pequena, carta["nome"], carta["descricao"], x + 56, y, largura - 56, cor)
                y = max(y + 40, y2) + 10
        # navegação
        for retangulo, rotulo, habilitado in ((BOTAO_AJ_ANT, "< Anterior", pagina > 0),
                                              (BOTAO_AJ_PROX, "Próxima >", pagina < len(ajuda.TITULOS) - 1)):
            if habilitado:
                D.botao(tela, pequena, retangulo, rotulo, False)
            else:
                pygame.draw.rect(tela, (18, 18, 26), retangulo, border_radius=8)
                pygame.draw.rect(tela, (62, 62, 76), retangulo, 2, border_radius=8)
                D.texto(tela, pequena, rotulo, retangulo.centerx, retangulo.centery, (84, 84, 98))
        D.botao(tela, pequena, BOTAO_AJ_VOLTAR, "Voltar", True)

    def desenhar_cartas(self, tela):
        self.fundo_com_sombra(tela, 175)
        cx = C.LARGURA // 2
        D.texto(tela, self.fonte_grande, f"{self.inimigo.nome} derrotado!", cx, 30, C.VERDE)
        D.texto(tela, self.fonte_pequena,
                f"Você descansou e recuperou {self.cura_recebida} de vida. Escolha uma carta:", cx, 70)
        for i, carta in enumerate(self.opcoes):
            D.carta(tela, self.fonte, self.fonte_pequena, CARTAS_RECTS[i], carta, i,
                    self.carta_hover == i, self.tempo_ui)
        if self.troca_disponivel:
            D.botao(tela, self.fonte_pequena, BOTAO_TROCA, "R - Trocar cartas (1 vez)", False)
        else:
            D.texto(tela, self.fonte_pequena, "Troca já usada", cx, BOTAO_TROCA.centery, C.CINZA)
        D.barra_vida(tela, self.fonte_pequena, 40, 546, 300, self.jogador.vida,
                     self.jogador.vida_max, self.jogador.nome)
        D.texto(tela, self.fonte_pequena, "1, 2 ou 3 (ou clique) escolhe", 560, 560, C.VERDE)

    def desenhar_intervalo(self, tela):
        self.fundo_com_sombra(tela, 175)
        cx = C.LARGURA // 2
        D.texto(tela, self.fonte_grande, "Carta escolhida", cx, 34, C.AMARELO)
        indice = self.opcoes.index(self.carta_escolhida) if self.carta_escolhida in self.opcoes else 0
        D.carta(tela, self.fonte, self.fonte_pequena, pygame.Rect(cx - 115, 66, 230, 340), self.carta_escolhida,
                indice, True, self.tempo_ui)
        D.barra_vida(tela, self.fonte_pequena, 250, 462, 300, self.jogador.vida,
                     self.jogador.vida_max, self.jogador.nome)
        proximo = C.INIMIGOS[self.indice_luta + 1]["nome"]
        D.texto(tela, self.fonte, f"Próximo inimigo: {proximo}", cx, 520, C.AMARELO)
        D.texto(tela, self.fonte, "Enter - Próxima luta", cx, 566, C.VERDE)

    def desenhar_fim(self, tela):
        self.fundo_com_sombra(tela)
        cx = C.LARGURA // 2
        if self.estado == VITORIA:
            D.texto(tela, self.fonte_titulo, "VITÓRIA!", cx, 100, C.AMARELO)
            D.texto(tela, self.fonte_grande, "Todos os monstros foram derrotados!", cx, 170)
        else:
            D.texto(tela, self.fonte_titulo, "DERROTA...", cx, 100, C.VERMELHO)
            D.texto(tela, self.fonte_grande,
                    f"O guerreiro caiu na luta {self.indice_luta + 1} de {len(C.INIMIGOS)}.", cx, 170)
        self.sprite_heroi.desenhar(tela, cx, 440)
        D.texto(tela, self.fonte_grande, "Enter - Voltar ao menu", cx, 520, C.VERDE)


def main():
    pygame.init()
    tela = pygame.display.set_mode((C.LARGURA, C.ALTURA))
    pygame.display.set_caption(C.TITULO)
    relogio = pygame.time.Clock()
    jogo = Jogo()

    while not jogo.sair:
        dt = relogio.tick(C.FPS) / 1000.0
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:        # clicou no X da janela
                jogo.sair = True
            elif evento.type == pygame.KEYDOWN:
                jogo.tratar_tecla(evento.key)
            elif evento.type == pygame.MOUSEMOTION:
                jogo.tratar_mouse_movimento(evento.pos)
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                jogo.tratar_mouse_clique(evento.pos)
        jogo.atualizar(dt)
        jogo.desenhar(tela)
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
