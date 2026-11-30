"""Joga milhares de partidas sozinho para ver se o balanceamento está razoável.

Rodar:  python3 simular_balanceamento.py
(Não faz parte do jogo entregue, é só uma ferramenta para ajustar config.py.)
"""
import random

import cartas
import config as C
import inimigos
from combate import Combate, Lutador


def estrategia_ingenua(c):
    """Só ataca; cura quando está muito fraco."""
    if c.jogador.vida <= 8 and c.pode_fazer("curar"):
        return "curar"
    return "atacar"


def estrategia_foco(c):
    """Usa Concentrar contra quem tem defesa (esquiva, armadura, guarda) e cura cedo."""
    j, e = c.jogador, c.inimigo
    if j.vida <= 10 and c.pode_fazer("curar"):
        return "curar"
    tem_defesa = e.tipo in ("olho", "esqueleto") or (e.tipo == "cogumelo" and j.veneno > 0)
    if tem_defesa and not j.concentrado and j.vida > 10:
        return "concentrar"
    return "atacar"


def jogar(estrategia, rng, com_cartas=True, lista=None):
    j = Lutador("Guerreiro", C.VIDA_JOGADOR, C.VIDA_JOGADOR,
                usos_cura=C.USOS_CURA, cura_extra=C.BONUS_CURA)
    lista = lista or C.INIMIGOS
    lutas = 0
    for dados in lista:
        c = Combate(j, inimigos.criar(dados), rng)
        for _ in range(400):                 # trava de segurança contra loops
            if c.terminou:
                break
            c.turno(estrategia(c))
        if not c.jogador_venceu:
            return lutas
        lutas += 1
        j.curar_entre_lutas()
        if com_cartas:  # escolhe 1 de 3 cartas ao acaso
            cartas.aplicar(rng.choice(cartas.sortear(j, rng)), j)
    return lutas


def main(n=6000):
    rng = random.Random(1)
    for com_cartas in (False, True):
        print("COM cartas (escolha ao acaso)" if com_cartas else "SEM cartas")
        for nome, est in (("ingênua", estrategia_ingenua), ("com foco", estrategia_foco)):
            res = [jogar(est, rng, com_cartas) for _ in range(n)]
            vit = sum(1 for r in res if r == len(C.INIMIGOS)) / n
            mortes = " ".join(f"L{k + 1}:{sum(1 for r in res if r == k) / n:4.0%}" for k in range(len(C.INIMIGOS)))
            print(f"  {nome:10s} vence {vit:4.0%} | morre em {mortes}")


if __name__ == "__main__":
    main()
