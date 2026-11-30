"""Os inimigos e o comportamento (modificador) de cada um.

Todos herdam de Inimigo, que herda de Lutador. É como em TypeScript:
    class Goblin extends Inimigo { agir(...) { ... } }
Cada inimigo implementa dois "ganchos" que o Combate chama:
    agir(combate)                 -> o que ele faz no turno dele (devolve eventos)
    reduzir_dano(combate, dano)   -> como ele reage a um ataque do jogador
                                     (armadura, esquiva, guarda...)
Dados de dano: Cogumelo 1d3 | Goblin 2d4 (fica com o maior) | Olho Voador 1d4 | Esqueleto 1d8 ou 2d4.
"""

import math

import config as C
from combate import Lutador


class Inimigo(Lutador):
    def __init__(self, nome: str, vida: int, tipo: str):
        super().__init__(nome, vida, vida)
        self.tipo = tipo
        self.armadura = 0     # só o Esqueleto usa
        self.carga = None     # só o Esqueleto usa (valor guardado do ataque carregado)

    def preparar(self, combate):
        """Chamado quando a luta começa."""

    def reduzir_dano(self, combate, dano, ignora=False):
        """Devolve (dano_final, comentario, esquivou). Padrão: nada muda.
        ignora=True (golpe concentrado): armadura, guarda e esquiva não valem."""
        return dano, "", False

    def agir(self, combate):
        raise NotImplementedError

    # ferramenta comum: ataque simples com um dado de 'lados' lados
    def _atacar(self, c, lados, acao="atacar", extra=""):
        dado = c.rolar(lados)
        entrou, bloqueado = c.jogador.receber_dano(dado)
        texto = f"{self.nome} causou {entrou} de dano"
        if bloqueado:
            texto += f" (o escudo bloqueou {bloqueado})"
        return c.evento("inimigo", acao, [(lados, dado)], texto + extra, f"{self.nome} rolou {dado}")


class Cogumelo(Inimigo):
    """Ataca com 1d3 e envenena. Enquanto o veneno dura, não ataca: só
    causa o dano do veneno (1d3 por turno) e fica na defensiva."""

    def reduzir_dano(self, c, dano, ignora=False):
        if c.jogador.veneno > 0 and not ignora:        # na defensiva
            bloqueado = min(dano, C.COGUMELO_BLOQUEIO)
            return dano - bloqueado, f" (a guarda do {self.nome} bloqueou {bloqueado})", False
        return dano, "", False

    def agir(self, c):
        j = c.jogador
        if j.veneno > 0:
            dado = c.rolar(3)
            j.veneno -= 1
            entrou, _ = j.receber_dano(dado, ignora_escudo=True)  # veneno ignora o escudo
            texto = f"O veneno causa {entrou} de dano em {j.nome}"
            texto += f" (restam {j.veneno} turnos)" if j.veneno else " (o veneno acabou)"
            return [c.evento("inimigo", "veneno", [(3, dado)], texto, f"O veneno rolou {dado}")]
        j.veneno = C.VENENO_TURNOS    # o veneno vale mesmo se o escudo bloquear o golpe
        return [self._atacar(c, 3, extra=f" e envenenou por {C.VENENO_TURNOS} turnos")]


class Goblin(Inimigo):
    """Berserk e ágil: ataca SEMPRE, rolando 2 dados de 1d4 e ficando com o maior.
    Se os dois dados saírem IGUAIS, o golpe é crítico (dano x1,5)."""

    def agir(self, c):
        j = c.jogador
        a, b = c.rolar(4), c.rolar(4)
        critico = a == b
        dano = max(a, b)
        if critico:
            dano = math.ceil(dano * (1 + C.GOBLIN_BONUS_CRITICO))
        entrou, bloqueado = j.receber_dano(dano)
        texto = f"{self.nome} causou {entrou} de dano"
        if bloqueado:
            texto += f" (o escudo bloqueou {bloqueado})"
        rolagem = f"{self.nome} rolou {a} e {b}" + (" - CRÍTICO!" if critico else "")
        if critico:
            descartado = []                                          # os dois valem
        else:
            descartado = [0] if a < b else [1]                       # o dado menor não vale (a tela o acinzenta)
        return [c.evento("inimigo", "atacar", [(4, a), (4, b)], texto, rolagem,
                         critico=critico, descartados=descartado)]


class OlhoVoador(Inimigo):
    """O mais comum: ataca com 1d4. Voador: 20% de chance de desviar dos ataques."""

    def reduzir_dano(self, c, dano, ignora=False):
        if not ignora and c.sorte(C.OLHO_CHANCE_ESQUIVA):
            return 0, "", True
        return dano, "", False

    def agir(self, c):
        return [self._atacar(c, 4)]


class Esqueleto(Inimigo):
    """Resiliente. Ataque simples (1d8) ou carregado: rola 2d4 e guarda, não ataca;
    no turno seguinte rola 2d4 de novo e causa o MAIOR dos dois (ignora o escudo).
    No fim de cada turno rola 1d3 de armadura, que reduz o próximo ataque do jogador."""

    def preparar(self, c):
        self.armadura = c.rolar(3)       # já começa a luta com armadura

    def reduzir_dano(self, c, dano, ignora=False):
        if ignora:
            return dano, "", False
        final = max(0, dano - self.armadura)
        bloqueado = dano - final
        return final, (f" (a armadura bloqueou {bloqueado})" if bloqueado else ""), False

    def agir(self, c):
        j = c.jogador
        if self.carga is not None:
            a, b = c.rolar(4), c.rolar(4)
            guardado, novo = self.carga, a + b
            maior = max(guardado, novo)
            self.carga = None
            entrou, _ = j.receber_dano(maior, ignora_escudo=True)
            rolagem = f"{self.nome} rolou {a}+{b} = {novo} (guardado: {guardado})"
            texto = f"{self.nome} soltou o ataque carregado e causou {entrou} de dano"
            eventos = [c.evento("inimigo", "carregado", [(4, a), (4, b)], texto, rolagem)]
        elif c.sorte(C.ESQUELETO_CHANCE_CARREGAR):
            a, b = c.rolar(4), c.rolar(4)
            self.carga = a + b
            texto = f"{self.nome} começa a carregar um ataque!"
            eventos = [c.evento("inimigo", "carregar", [(4, a), (4, b)], texto,
                                f"{self.nome} rolou {a}+{b} = {self.carga} (guardado)")]
        else:
            eventos = [self._atacar(c, 8)]
        if j.esta_vivo():
            self.armadura = c.rolar(3)
            eventos.append(c.evento("inimigo", "armadura", [(3, self.armadura)],
                                    f"{self.nome} reforça a armadura: {self.armadura}",
                                    f"{self.nome} rolou {self.armadura}"))
        return eventos


CLASSES = {"cogumelo": Cogumelo, "goblin": Goblin, "olho": OlhoVoador, "esqueleto": Esqueleto}


def criar(dados: dict) -> Inimigo:
    """Cria o inimigo a partir de uma entrada de config.INIMIGOS."""
    return CLASSES[dados["tipo"]](dados["nome"], dados["vida"], dados["tipo"])
