"""As cartas de upgrade que o jogador escolhe depois de cada vitória.

Cada carta é só um dicionário (parecido com um objeto literal em TS):
    nome, descricao, raridade (0 a 3), icone, efeitos (campo do Lutador -> quanto soma) e,
    opcionalmente, limite = (campo, valor) para a carta parar de aparecer quando o campo
    do jogador já chegou nesse valor.
Para criar uma carta nova, basta acrescentar mais um item na lista CARTAS.
"""

RARIDADES = ["COMUM", "RARA", "ÉPICA", "LENDÁRIA"]
PESOS_RARIDADE = [60, 28, 10, 2]      # chance relativa de cada raridade aparecer

CARTAS = [
    # ---- comuns
    {"nome": "Força", "raridade": 0, "icone": "espada",
     "descricao": "+1 de dano em todos os ataques", "efeitos": {"dano_extra": 1}},
    {"nome": "Vigor", "raridade": 0, "icone": "coracao",
     "descricao": "+6 de vida máxima e cura 6", "efeitos": {"vida_max": 6, "vida": 6}},
    {"nome": "Poções", "raridade": 0, "icone": "pocao",
     "descricao": "+2 usos de Curar", "efeitos": {"usos_cura": 2}},
    {"nome": "Ervas Fortes", "raridade": 0, "icone": "folha",
     "descricao": "Curar recupera +2 de vida", "efeitos": {"cura_extra": 2}},
    {"nome": "Respiração", "raridade": 0, "icone": "alvo",
     "descricao": "Concentrar também recupera 3 de vida", "efeitos": {"cura_concentrar": 3}},
    # ---- raras
    {"nome": "Olho Treinado", "raridade": 1, "icone": "olho",
     "descricao": "Atacar rola +1 dado e fica com o maior", "efeitos": {"dados_ataque": 1},
     "limite": ("dados_ataque", 3)},
    {"nome": "Golpe Duplo", "raridade": 1, "icone": "espadas",
     "descricao": "+40% de chance de atacar duas vezes", "efeitos": {"chance_duplo": 0.40},
     "limite": ("chance_duplo", 0.6)},
    {"nome": "Golpe Crítico", "raridade": 1, "icone": "estrela",
     "descricao": "+15% de chance de crítico (dano em dobro)", "efeitos": {"chance_critico": 0.15},
     "limite": ("chance_critico", 0.7)},
    {"nome": "Barreira", "raridade": 1, "icone": "escudo",
     "descricao": "Todo turno gera um escudo de +1d3", "efeitos": {"escudo_dados": 1},
     "limite": ("escudo_dados", 3)},
    # ---- épicas
    {"nome": "Furor", "raridade": 2, "icone": "chama",
     "descricao": "+2 de dano e +10% de chance de crítico",
     "efeitos": {"dano_extra": 2, "chance_critico": 0.10}, "limite": ("chance_critico", 0.7)},
    {"nome": "Lâmina Gêmea", "raridade": 2, "icone": "espadas",
     "descricao": "+60% de chance de atacar duas vezes", "efeitos": {"chance_duplo": 0.60},
     "limite": ("chance_duplo", 0.5)},
    {"nome": "Muralha", "raridade": 2, "icone": "escudo",
     "descricao": "Todo turno gera um escudo de +1d4", "efeitos": {"escudo_d4": 1},
     "limite": ("escudo_d4", 2)},
    # ---- lendárias
    {"nome": "Coração de Dragão", "raridade": 3, "icone": "coracao",
     "descricao": "+15 de vida máxima, cura tudo e +1 Curar",
     "efeitos": {"vida_max": 15, "vida": 999, "usos_cura": 1}},
    {"nome": "Dança das Lâminas", "raridade": 3, "icone": "espadas",
     "descricao": "+60% de ataque duplo e +25% de crítico",
     "efeitos": {"chance_duplo": 0.60, "chance_critico": 0.25}, "limite": ("chance_duplo", 0.45)},
]


def disponivel(carta, jogador) -> bool:
    limite = carta.get("limite")
    return limite is None or getattr(jogador, limite[0]) < limite[1] - 1e-9


def sortear(jogador, rng, quantidade=3, excluir=()):
    """Escolhe 'quantidade' cartas diferentes, sorteando a raridade de cada uma (comum é mais comum).

    'excluir' = nomes de cartas que não devem aparecer (usado na troca de cartas).
    """
    sobram = [c for c in CARTAS if disponivel(c, jogador) and c["nome"] not in excluir]
    escolhidas = []
    while len(escolhidas) < quantidade and sobram:
        pesos = [peso if any(c["raridade"] == r for c in sobram) else 0
                 for r, peso in enumerate(PESOS_RARIDADE)]
        raridade = rng.choices(range(len(PESOS_RARIDADE)), weights=pesos)[0]
        carta = rng.choice([c for c in sobram if c["raridade"] == raridade])
        escolhidas.append(carta)
        sobram.remove(carta)
    return escolhidas


def aplicar(carta, jogador) -> None:
    """Soma os efeitos da carta nos números do jogador."""
    for campo, valor in carta["efeitos"].items():
        atual = getattr(jogador, campo)
        novo = atual + valor
        if campo.startswith("chance_"):
            novo = min(1.0, novo)                 # chance nunca passa de 100%
        setattr(jogador, campo, round(novo, 2) if isinstance(novo, float) else novo)
    jogador.vida = min(jogador.vida, jogador.vida_max)
