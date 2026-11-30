"""Sons e música do jogo, com volumes ajustáveis (e lembrados entre as partidas).

Os arquivos ficam em assets/sons (efeitos .wav) e assets/musica (musica.wav).
Se não houver placa de som ou algum arquivo faltar, o jogo continua normal, só sem som.
"""

import json

import pygame

from recursos import caminho

ARQUIVO_CONFIG = "config_usuario.json"
NOMES_EFEITOS = ["tique", "dado_final", "golpe", "dano", "cura", "defesa", "veneno", "esquiva",
                 "carregar", "vitoria", "derrota", "menu_mover", "menu_ok", "carta", "critico", "sua_vez"]


class Audio:
    def __init__(self):
        self.ativo = False
        self.sons = {}
        self.volume_musica = 0.5     # de 0.0 a 1.0
        self.volume_efeitos = 0.7
        self._carregar_config()
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.ativo = True
        except pygame.error:
            return                    # sem placa de som: segue sem áudio
        for nome in NOMES_EFEITOS:
            try:
                self.sons[nome] = pygame.mixer.Sound(str(caminho("assets", "sons", nome + ".wav")))
            except (pygame.error, FileNotFoundError):
                pass
        self._musica_tocando = False

    # ------------------------------------------------------------ efeitos e música
    def tocar(self, nome):
        som = self.sons.get(nome)
        if self.ativo and som is not None:
            som.set_volume(self.volume_efeitos)
            som.play()

    def iniciar_musica(self):
        if not self.ativo or self._musica_tocando:
            return
        try:
            pygame.mixer.music.load(str(caminho("assets", "musica", "musica.wav")))
            pygame.mixer.music.set_volume(self.volume_musica)
            pygame.mixer.music.play(-1)     # -1 = repete para sempre
            self._musica_tocando = True
        except (pygame.error, FileNotFoundError):
            pass

    # ------------------------------------------------------------ volumes (passos de 10%)
    def mudar_musica(self, passo):
        self.volume_musica = min(1.0, max(0.0, round(self.volume_musica + passo, 1)))
        if self.ativo:
            pygame.mixer.music.set_volume(self.volume_musica)
        self._salvar_config()

    def mudar_efeitos(self, passo):
        self.volume_efeitos = min(1.0, max(0.0, round(self.volume_efeitos + passo, 1)))
        self._salvar_config()
        self.tocar("tique")                  # toca um exemplo para ouvir o volume novo

    # ------------------------------------------------------------ guardar as escolhas
    def _carregar_config(self):
        try:
            with open(caminho(ARQUIVO_CONFIG), encoding="utf8") as f:
                dados = json.load(f)
            self.volume_musica = min(1.0, max(0.0, float(dados.get("musica", self.volume_musica))))
            self.volume_efeitos = min(1.0, max(0.0, float(dados.get("efeitos", self.volume_efeitos))))
        except (OSError, ValueError):
            pass                              # primeira vez ou arquivo ruim: usa o padrão

    def _salvar_config(self):
        try:
            with open(caminho(ARQUIVO_CONFIG), "w", encoding="utf8") as f:
                json.dump({"musica": self.volume_musica, "efeitos": self.volume_efeitos}, f)
        except OSError:
            pass                              # pasta sem permissão: só não lembra da escolha
