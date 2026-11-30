"""Regras do combate. Este arquivo NÃO usa pygame (só Python puro).

Separar as regras da tela deixa o código mais fácil de testar e de explicar:
aqui só se decide "quanto de dano deu", e a tela só desenha o que aconteceu.

O jogador age e depois o inimigo age. Cada inimigo tem um comportamento
próprio (veja inimigos.py); o Combate só organiza a ordem dos turnos.

Ações do jogador:
    atacar      rola o dado de ataque (pode ser crítico e pode atacar duas vezes)
    concentrar  gasta o turno: o PRÓXIMO ataque não erra, ignora armadura/guarda e
                causa +50% de dano
    curar       rola um dado e recupera vida (poucos usos)
"""

import math
import random
from dataclasses import dataclass, field
from typing import List, Tuple

import config as C


def lista_de_dados(valores) -> str:
    """[2, 5] -> '2 e 5'; [2, 5, 3] -> '2, 5 e 3'; [4] -> '4'."""
    textos = [str(v) for v in valores]
    return textos[0] if len(textos) == 1 else ", ".join(textos[:-1]) + " e " + textos[-1]


@dataclass
class Lutador:
    """Quem luta: o guerreiro ou um inimigo (parecido com uma interface/objeto em TS)."""

    nome: str
    vida_max: int
    vida: int
    dano_extra: int = 0          # somado ao dado quando ataca
    cura_extra: int = 0          # somado ao dado quando se cura
    dados_ataque: int = 1        # quantos dados rola ao atacar (fica com o maior)
    chance_critico: float = 0.0  # chance de crítico (dano em dobro)
    chance_duplo: float = 0.0    # chance de atacar duas vezes
    escudo_dados: int = 0        # quantos d3 de escudo gera a cada turno
    escudo_d4: int = 0           # quantos d4 de escudo gera a cada turno
    cura_concentrar: int = 0     # vida recuperada ao usar "Concentrar"
    usos_cura: int = 0           # quantas curas ainda restam
    escudo: int = 0              # escudo atual: absorve dano até o fim do turno do inimigo
    concentrado: bool = False    # True = o próximo ataque é "certeiro" (+50%, não erra)
    veneno: int = 0              # turnos de veneno que ainda restam

    def esta_vivo(self) -> bool:
        return self.vida > 0

    def receber_dano(self, dano: int, ignora_escudo: bool = False):
        """Aplica o dano. Devolve (dano_que_entrou, dano_bloqueado_pelo_escudo)."""
        bloqueado = 0
        if self.escudo > 0 and not ignora_escudo:
            bloqueado = min(dano, self.escudo)
            self.escudo -= bloqueado
            dano -= bloqueado
        self.vida = max(0, self.vida - dano)
        return dano, bloqueado

    def curar_entre_lutas(self) -> int:
        """Cura automática depois de uma vitória. Devolve quanto curou."""
        antes = self.vida
        self.vida = min(self.vida_max, self.vida + C.CURA_ENTRE_LUTAS)
        self.escudo = 0
        self.concentrado = False
        self.veneno = 0
        return self.vida - antes


@dataclass
class Evento:
    """Uma coisa que aconteceu no turno. A tela mostra um evento de cada vez."""

    quem: str                         # "jogador" ou "inimigo"
    acao: str                         # "atacar", "concentrar", "curar", "veneno", ...
    dados: List[Tuple[int, int]]      # dados rolados: (lados, resultado)
    texto: str                        # o EFEITO ("causou 3 de dano"), mostrado depois do dado parar
    vida_jogador: int                 # situação DEPOIS deste evento
    vida_inimigo: int
    rolagem: str = ""                 # o RESULTADO DO DADO ("rolou 5"), mostrado quando o dado para
    veneno: int = 0                   # turnos de veneno no jogador
    armadura: int = 0                 # armadura do inimigo (Esqueleto)
    carregando: bool = False          # inimigo carregando um ataque
    escudo: int = 0                   # escudo do jogador
    concentrado: bool = False         # jogador concentrado
    critico: bool = False             # o golpe foi crítico
    extra: bool = False               # é o segundo golpe de um ataque duplo
    descartados: List[int] = field(default_factory=list)   # posições dos dados que NÃO valeram (a tela os acinzenta)


class Combate:
    """Uma luta entre o jogador e um inimigo, turno a turno."""

    def __init__(self, jogador: Lutador, inimigo, rng=None):
        self.jogador = jogador
        self.inimigo = inimigo
        # rng = gerador de números aleatórios. Nos testes passamos um falso
        # que devolve números combinados, para o resultado ser previsível.
        self.rng = rng or random.Random()
        self.inimigo.preparar(self)

    # ------------------------------------------------------------ consultas
    @property
    def terminou(self) -> bool:
        return not (self.jogador.esta_vivo() and self.inimigo.esta_vivo())

    @property
    def jogador_venceu(self) -> bool:
        return self.jogador.esta_vivo() and not self.inimigo.esta_vivo()

    def pode_fazer(self, acao: str) -> bool:
        if self.terminou:
            return False
        if acao == "curar":
            return self.jogador.usos_cura > 0
        return acao in ("atacar", "concentrar")

    # ------------------------------------------------------------ ferramentas (usadas também pelos inimigos)
    def rolar(self, lados: int) -> int:
        return self.rng.randint(1, lados)

    def sorte(self, chance: float) -> bool:
        """True com a probabilidade 'chance' (0.3 = 30%). Chance 0 nem sorteia."""
        return chance > 0 and self.rng.random() < chance

    def evento(self, quem, acao, dados, texto, rolagem="", **extras) -> Evento:
        """Cria um Evento já guardando a situação do combate neste momento."""
        return Evento(quem, acao, dados, texto,
                      self.jogador.vida, self.inimigo.vida, rolagem=rolagem,
                      veneno=self.jogador.veneno, armadura=self.inimigo.armadura,
                      carregando=self.inimigo.carga is not None,
                      escudo=self.jogador.escudo, concentrado=self.jogador.concentrado, **extras)

    # ------------------------------------------------------------ turno
    def turno(self, acao: str) -> List[Evento]:
        """O jogador age e, se o inimigo sobreviver, é a vez dele.

        Se o jogador tem escudo (carta Barreira/Muralha), os dados de escudo rolam PRIMEIRO,
        em um evento só deles; depois vem a ação escolhida.
        """
        if not self.pode_fazer(acao):
            return []
        j = self.jogador
        eventos = []
        escudo = self._gerar_escudo()
        if escudo is not None:
            eventos.append(escudo)
        if acao == "atacar":
            eventos.append(self._golpe(extra=False))
            if self.inimigo.esta_vivo() and self.sorte(j.chance_duplo):
                eventos.append(self._golpe(extra=True))      # ataque duplo!
        elif acao == "concentrar":
            eventos.append(self._concentrar())
        else:
            eventos.append(self._curar())
        if self.inimigo.esta_vivo():
            eventos += self.inimigo.agir(self)
            if j.escudo:                          # o escudo só vale até o fim do turno do inimigo
                j.escudo = 0
                eventos[-1].escudo = 0
        return eventos

    # ------------------------------------------------------------ ações do jogador
    def _golpe(self, extra: bool) -> Evento:
        j = self.jogador
        rolados = [self.rolar(C.LADOS_DADO_JOGADOR) for _ in range(j.dados_ataque)]
        dado = max(rolados)
        critico = self.sorte(j.chance_critico)
        focado = j.concentrado
        j.concentrado = False                     # o foco é gasto neste golpe
        multiplicador = 1 + (1 if critico else 0) + (C.FOCO_BONUS if focado else 0)  # crítico e foco somam
        bruto = math.ceil((dado + j.dano_extra) * multiplicador)
        dano, nota, esquivou = self.inimigo.reduzir_dano(self, bruto, ignora=focado)
        self.inimigo.vida = max(0, self.inimigo.vida - dano)

        mantido = rolados.index(dado)                              # com vários dados, vale o maior
        descartados = [i for i in range(len(rolados)) if i != mantido]
        rolagem = f"{j.nome} rolou {lista_de_dados(rolados)}"
        if critico:
            rolagem += " - CRÍTICO!"
        if extra:
            rolagem = "Golpe duplo! " + rolagem
        if esquivou:
            texto = f"{self.inimigo.nome} desviou! Nenhum dano"
        else:
            texto = f"{j.nome} causou {dano} de dano{nota}"
        dados = [(C.LADOS_DADO_JOGADOR, v) for v in rolados]
        return self.evento("jogador", "atacar", dados, texto, rolagem, critico=critico, extra=extra,
                           descartados=descartados)

    def _concentrar(self) -> Evento:
        j = self.jogador
        j.concentrado = True
        antes = j.vida
        j.vida = min(j.vida_max, j.vida + j.cura_concentrar)
        texto = f"{j.nome} se concentra"
        if j.vida > antes:
            texto = f"{j.nome} se concentra e recupera {j.vida - antes} de vida"
        return self.evento("jogador", "concentrar", [], texto)

    def _curar(self) -> Evento:
        j = self.jogador
        dado = self.rolar(C.LADOS_DADO_JOGADOR)
        j.usos_cura -= 1
        antes = j.vida
        j.vida = min(j.vida_max, j.vida + dado + j.cura_extra)
        return self.evento("jogador", "curar", [(C.LADOS_DADO_JOGADOR, dado)],
                           f"{j.nome} curou {j.vida - antes} de vida", f"{j.nome} rolou {dado}")

    def _gerar_escudo(self):
        """Cartas de escudo: no começo do turno do jogador rolam dados de escudo (evento próprio)."""
        j = self.jogador
        if j.escudo_dados <= 0 and j.escudo_d4 <= 0:
            return None
        dados = ([(3, self.rolar(3)) for _ in range(j.escudo_dados)]
                 + [(4, self.rolar(4)) for _ in range(j.escudo_d4)])
        j.escudo = sum(valor for _, valor in dados)
        soma = " + ".join(str(valor) for _, valor in dados)
        return self.evento("jogador", "escudo", dados, f"{j.nome} ganhou escudo {j.escudo}",
                           f"{j.nome} rolou {soma} de escudo")
