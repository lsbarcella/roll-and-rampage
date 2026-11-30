"""Constantes do jogo.

Todos os números de balanceamento e as cores ficam aqui. Para deixar o jogo
mais fácil ou mais difícil, mexa só neste arquivo (não precisa tocar na lógica).
"""

# ---------------------------------------------------------------- Janela
LARGURA = 800
ALTURA = 600
FPS = 60
TITULO = "Dicey Dungeon Adventure"

# ---------------------------------------------------------------- Fonte (arquivo em assets/fontes)
# VT323: fonte monoespaçada com visual de terminal/pixel (licença OFL). Para testar outra,
# coloque o .ttf em assets/fontes e troque o nome aqui.
FONTE = "VT323-Regular.ttf"
TAMANHOS_FONTE = {"titulo": 80, "grande": 50, "normal": 38, "pequena": 29}

# ---------------------------------------------------------------- Cores (R, G, B)
PRETO = (15, 15, 22)
BRANCO = (240, 240, 240)
CINZA = (130, 130, 140)
CINZA_ESCURO = (45, 45, 58)
VERMELHO = (200, 60, 60)
VERDE = (80, 175, 95)
VERDE_ESCURO = (45, 110, 60)
ROXO = (170, 100, 210)
LARANJA = (240, 140, 40)
CIANO = (130, 220, 255)
AZUL = (70, 110, 200)
AMARELO = (235, 200, 70)
PELE = (230, 190, 150)

# ---------------------------------------------------------------- Jogador
VIDA_JOGADOR = 30
LADOS_DADO_JOGADOR = 6   # o jogador rola 1d6
USOS_CURA = 4            # quantas vezes pode usar "Curar" na partida inteira
BONUS_CURA = 3           # somado ao dado quando o jogador usa "Curar"
FOCO_BONUS = 0.5         # bônus de dano do golpe concentrado (0.5 = +50%, 1.0 = dobro)
CURA_ENTRE_LUTAS = 8     # vida recuperada automaticamente depois de cada vitória

# ---------------------------------------------------------------- Modificadores dos inimigos
VENENO_TURNOS = 3              # Cogumelo: quantos turnos dura o veneno
COGUMELO_BLOQUEIO = 2          # Cogumelo: dano que ele bloqueia enquanto está na defensiva
OLHO_CHANCE_ESQUIVA = 0.20     # Olho Voador (Voador): chance de desviar de um ataque
GOBLIN_BONUS_CRITICO = 0.5        # Goblin: dois dados iguais = crítico (dano +50%)
ESQUELETO_CHANCE_CARREGAR = 0.50  # Esqueleto: chance de começar um ataque carregado

# ---------------------------------------------------------------- Inimigos (em ordem)
# Dados de dano de cada um (ver inimigos.py):
#   Cogumelo 1d3 | Goblin 2d4 (fica com o maior) | Olho Voador 1d4 | Esqueleto 1d8 (simples) ou 2d4 (carregado)
INIMIGOS = [
    {"nome": "Cogumelo", "tipo": "cogumelo", "vida": 16, "modificador": "Venenoso", "dado": "1d3",
     "descricao": "Venenoso: seus esporos envenenam",
     "dica": "Seus esporos envenenam. Depois ele se protege até o veneno passar."},
    {"nome": "Goblin", "tipo": "goblin", "vida": 20, "modificador": "Ágil", "dado": "2d4",
     "descricao": "Ágil: ataca sempre, com dois dados",
     "dica": "Ataca todo turno com dois dados. Se saírem iguais, o golpe é crítico."},
    {"nome": "Olho Voador", "tipo": "olho", "vida": 22, "modificador": "Voador", "dado": "1d4",
     "descricao": "Voador: difícil de acertar",
     "dica": "Difícil de acertar: às vezes desvia dos seus golpes."},
    {"nome": "Esqueleto", "tipo": "esqueleto", "vida": 28, "modificador": "Resiliente", "dado": "1d8/2d4",
     "descricao": "Resiliente: armadura e ataque carregado",
     "dica": "Tem armadura e pode carregar um golpe forte."},
]

# ---------------------------------------------------------------- Tempos (segundos)
# Cada evento do turno acontece em 3 etapas: o dado rola, o resultado do dado
# fica na tela, e só então o efeito (dano, cura...) é aplicado. Aumente para ficar mais lento.
TEMPO_ANUNCIO = 1.0      # o aviso "SUA VEZ" fica na tela por esse tempo antes de liberar os botões
TEMPO_ROLAR = 1.5        # o dado gira (começa rápido e vai freando até parar)
TEMPO_RESULTADO = 1.0    # o dado parado, com o texto "rolou X"
TEMPO_EFEITO = 1.6       # o efeito: barra de vida, número de dano e texto do que aconteceu

# ---------------------------------------------------------------- Textos das dicas (tooltips) dos status
DICAS = {
    "dano": ("Dano", "O dado do seu ataque. As cartas podem melhorá-lo."),
    "cura": ("Cura", "Bônus somado à vida que você recupera ao curar."),
    "critico": ("Crítico", "Chance de um golpe causar dano dobrado."),
    "duplo": ("Ataque duplo", "Chance de atacar duas vezes no mesmo turno."),
    "barreira": ("Barreira", "Gera um escudo no começo do seu turno."),
    "escudo": ("Escudo", "Absorve dano até o fim do turno do inimigo."),
    "concentrado": ("Concentrado", "Seu próximo ataque será certeiro e mais forte."),
    "dano_inimigo": ("Dano do inimigo", "O dado que ele usa para te atacar."),
    "veneno": ("Envenenado", "Você perde vida a cada turno, até o veneno passar."),
    "defensiva": ("Na defensiva", "Está se protegendo e não ataca por enquanto."),
    "armadura": ("Armadura", "Reduz o dano dos seus ataques."),
    "carregando": ("Carregando", "Está preparando um golpe forte."),
}
