"""Gera os efeitos sonoros e a música do jogo com código (sons de 8 bits).

Rodar (na pasta do jogo):  python3 ferramentas/gerar_sons.py
Escreve os .wav em assets/sons e assets/musica. Como os sons são gerados aqui,
são do próprio projeto (sem licença de terceiros). Para usar sons melhores
(por exemplo os pacotes CC0 do Kenney), é só trocar os arquivos .wav mantendo o nome.
Usa só a biblioteca padrão do Python.
"""
import math
import os
import random
import struct
import wave

TAXA = 22050
PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")


def onda(tipo, fase):
    """Uma amostra de onda (-1 a 1) para a fase 'fase' (0 a 1)."""
    if tipo == "quadrada":
        return 1.0 if fase < 0.5 else -1.0
    if tipo == "triangular":
        return 4 * abs(fase - 0.5) - 1
    return math.sin(2 * math.pi * fase)


def varredura(f0, f1, dur, tipo="quadrada", vol=0.4, queda=3.0):
    """Tom que vai de f0 a f1 (Hz) durante 'dur' segundos, com volume decaindo."""
    n = int(TAXA * dur)
    amostras, fase = [], 0.0
    for i in range(n):
        p = i / n
        fase = (fase + (f0 + (f1 - f0) * p) / TAXA) % 1.0
        amostras.append(onda(tipo, fase) * vol * math.exp(-queda * p) * min(1.0, i / 60))
    return amostras


def tom(freq, dur, tipo="quadrada", vol=0.4, queda=3.0):
    return varredura(freq, freq, dur, tipo, vol, queda)


def ruido(dur, vol=0.4, suave=0.0, queda=4.0):
    """Ruído branco; 'suave' (0 a 0.95) deixa o som mais grave."""
    n = int(TAXA * dur)
    amostras, anterior = [], 0.0
    for i in range(n):
        anterior = anterior * suave + random.uniform(-1, 1) * (1 - suave)
        amostras.append(anterior * vol * math.exp(-queda * i / n))
    return amostras


def juntar(*partes):
    saida = []
    for p in partes:
        saida += p
    return saida


def misturar(*partes):
    tamanho = max(len(p) for p in partes)
    return [sum(p[i] for p in partes if i < len(p)) for i in range(tamanho)]


def silencio(dur):
    return [0.0] * int(TAXA * dur)


def salvar(caminho, amostras):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with wave.open(caminho, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, a)) * 32000)) for a in amostras))


def efeitos():
    random.seed(7)
    sons = {
        "tique": tom(1000, 0.03, "quadrada", 0.3, 6),
        "dado_final": juntar(tom(660, 0.06, vol=0.35), tom(990, 0.12, vol=0.35)),
        "golpe": misturar(ruido(0.14, 0.5, 0.6, 5), varredura(240, 60, 0.18, "quadrada", 0.5, 4)),
        "dano": varredura(520, 110, 0.32, "quadrada", 0.45, 3),
        "cura": juntar(tom(523, 0.09, "triangular", 0.5), tom(659, 0.09, "triangular", 0.5),
                       tom(784, 0.18, "triangular", 0.5, 2.5)),
        "defesa": misturar(juntar(tom(1500, 0.05, vol=0.3), tom(950, 0.16, vol=0.3, queda=4)), ruido(0.1, 0.15, 0.2)),
        "veneno": varredura(300, 160, 0.4, "triangular", 0.5, 2),
        "esquiva": ruido(0.22, 0.45, 0.85, 3),
        "carregar": varredura(180, 900, 0.5, "quadrada", 0.3, 1.2),
        "vitoria": juntar(tom(523, 0.12, "quadrada", 0.35, 2), tom(659, 0.12, "quadrada", 0.35, 2),
                          tom(784, 0.12, "quadrada", 0.35, 2), tom(1047, 0.45, "quadrada", 0.35, 2.5)),
        "derrota": juntar(tom(392, 0.22, "triangular", 0.55, 2), tom(370, 0.22, "triangular", 0.55, 2),
                          tom(349, 0.22, "triangular", 0.55, 2), tom(262, 0.6, "triangular", 0.55, 2.5)),
        "menu_mover": tom(700, 0.035, "quadrada", 0.25, 5),
        "menu_ok": juntar(tom(900, 0.05, vol=0.3), tom(1300, 0.09, vol=0.3)),
        # crítico: explosão (estouro de ruído + queda grave + estalo agudo + som sub-grave)
        "critico": misturar(ruido(0.55, 0.85, 0.55, 3.2), varredura(900, 45, 0.5, "quadrada", 0.55, 3.0),
                            varredura(2400, 500, 0.16, "quadrada", 0.45, 6.0),
                            varredura(70, 40, 0.5, "triangular", 0.8, 2.0)),
        # aviso de "sua vez": dois toques subindo
        "sua_vez": juntar(tom(660, 0.09, "triangular", 0.55, 2), tom(990, 0.2, "triangular", 0.55, 3)),
        "carta": juntar(tom(784, 0.06, "triangular", 0.5), tom(988, 0.06, "triangular", 0.5),
                        tom(1175, 0.14, "triangular", 0.5, 3)),
    }
    for nome, amostras in sons.items():
        salvar(os.path.join(PASTA, "sons", nome + ".wav"), amostras)
    return len(sons)


def musica():
    """Um loop curto: baixo e arpejo sobre Am - F - C - G (clima de masmorra)."""
    batida = 0.6
    acordes = [  # (baixo, [notas do arpejo])
        (110.00, [220.00, 261.63, 329.63]),
        (87.31, [174.61, 220.00, 261.63]),
        (130.81, [261.63, 329.63, 392.00]),
        (98.00, [196.00, 246.94, 293.66]),
    ]
    faixa = []
    for _ in range(2):
        for baixo, notas in acordes:
            compasso_baixo = juntar(*[tom(baixo, batida, "quadrada", 0.16, 2.2) for _ in range(4)])
            ordem = notas + [notas[1]]            # sobe e desce
            arpejo = juntar(*[tom(f, batida / 2, "triangular", 0.22, 2.5) for f in (ordem * 2)[:8]
                              for _ in range(1)])
            faixa += misturar(compasso_baixo, arpejo)
    salvar(os.path.join(PASTA, "musica", "musica.wav"), faixa)
    return len(faixa) / TAXA


if __name__ == "__main__":
    print(efeitos(), "efeitos gerados em assets/sons")
    print(f"música de {musica():.1f} s gerada em assets/musica")
