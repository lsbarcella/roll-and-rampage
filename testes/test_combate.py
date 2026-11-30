"""Testes das regras do combate (rodam sem abrir janela).

Rodar:  python3 -m unittest discover -s testes -t .

Nos testes o "acaso" é combinado: RngFalso devolve os números na ordem em que
as regras pedem. 'dados' = resultados dos randint (dados); 'sorteios' = os
random() usados para chances (0.1 = deu sorte, 0.9 = não deu).
"""
import random
import unittest
from collections import Counter

import cartas
import inimigos
from combate import Combate, Lutador


class RngFalso:
    def __init__(self, dados=(), sorteios=()):
        self.dados = list(dados)
        self.sorteios = list(sorteios)

    def randint(self, a, b):
        return self.dados.pop(0)

    def random(self):
        return self.sorteios.pop(0) if self.sorteios else 0.99


def montar(tipo, dados, sorteios=(), vida_jogador=30, vida_inimigo=10, usos_cura=3, **jogador_extra):
    jogador = Lutador("Guerreiro", 30, vida_jogador, usos_cura=usos_cura, **jogador_extra)
    inimigo = inimigos.criar({"nome": tipo.title(), "tipo": tipo, "vida": vida_inimigo})
    return Combate(jogador, inimigo, RngFalso(dados, sorteios))


class TesteJogador(unittest.TestCase):
    def test_ataque_causa_o_dano_do_dado(self):
        c = montar("goblin", [4, 2, 1])        # jogador 4 | goblin rola 2 e 1 (fica com 2)
        eventos = c.turno("atacar")
        self.assertEqual(c.inimigo.vida, 6)
        self.assertEqual(c.jogador.vida, 28)
        self.assertEqual([e.quem for e in eventos], ["jogador", "inimigo"])
        self.assertEqual(eventos[0].vida_jogador, 30)   # snapshot: o goblin ainda não tinha atacado
        self.assertEqual(eventos[0].dados, [(6, 4)])

    def test_dois_dados_ficam_com_o_maior(self):
        c = montar("goblin", [2, 5, 1, 1], dados_ataque=2)   # jogador 2 e 5 | goblin 1 e 1
        eventos = c.turno("atacar")
        self.assertEqual(c.inimigo.vida, 5)
        self.assertEqual(len(eventos[0].dados), 2)

    def test_dado_menor_e_descartado_e_o_texto_nao_diz_qual_ficou(self):
        c = montar("goblin", [5, 2, 1, 1], dados_ataque=2)    # jogador 5 e 2 | goblin 1 e 1
        eventos = c.turno("atacar")
        self.assertEqual(eventos[0].descartados, [1])          # o 2 (posição 1) não vale
        self.assertEqual(eventos[0].rolagem, "Guerreiro rolou 5 e 2")
        self.assertNotIn("ficou com", eventos[0].rolagem)

    def test_empate_descarta_so_um_dado(self):
        c = montar("goblin", [3, 3, 1, 1], dados_ataque=2)
        self.assertEqual(c.turno("atacar")[0].descartados, [1])

    def test_um_dado_so_nao_descarta_nada(self):
        c = montar("goblin", [3, 1, 1])
        self.assertEqual(c.turno("atacar")[0].descartados, [])

    def test_cura_respeita_vida_maxima_e_usos(self):
        c = montar("goblin", [6, 1, 2], vida_jogador=28)   # cura 6, mas só faltam 2; goblin 1 e 2 (dano 2)
        c.turno("curar")
        self.assertEqual(c.jogador.vida, 28)
        self.assertEqual(c.jogador.usos_cura, 2)

    def test_nao_cura_sem_usos(self):
        c = montar("goblin", [3, 3], usos_cura=0)
        self.assertEqual(c.turno("curar"), [])
        self.assertEqual(c.jogador.vida, 30)

    def test_acao_defender_nao_existe_mais(self):
        c = montar("goblin", [3, 3])
        self.assertFalse(c.pode_fazer("defender"))

    def test_inimigo_morto_nao_ataca_e_fim_de_luta(self):
        c = montar("goblin", [6], vida_inimigo=5)
        eventos = c.turno("atacar")
        self.assertEqual(len(eventos), 1)
        self.assertTrue(c.jogador_venceu)
        self.assertEqual(c.turno("atacar"), [])

    def test_derrota_do_jogador(self):
        c = montar("goblin", [1, 4, 4], vida_jogador=3)
        c.turno("atacar")
        self.assertTrue(c.terminou)
        self.assertFalse(c.jogador_venceu)

    def test_cura_entre_lutas_limpa_veneno_escudo_e_foco(self):
        j = Lutador("Guerreiro", 30, 25, veneno=2, escudo=3, concentrado=True)
        self.assertEqual(j.curar_entre_lutas(), 5)
        self.assertEqual((j.veneno, j.escudo, j.concentrado), (0, 0, False))


class TesteConcentrar(unittest.TestCase):
    def test_concentrar_gasta_o_turno_sem_atacar(self):
        c = montar("goblin", [2, 1])            # só o goblin rola (2 e 1)
        eventos = c.turno("concentrar")
        self.assertTrue(c.jogador.concentrado)
        self.assertEqual(c.inimigo.vida, 10)
        self.assertEqual(eventos[0].acao, "concentrar")
        self.assertEqual(eventos[0].dados, [])

    def test_golpe_concentrado_da_50_por_cento_a_mais_e_ignora_armadura(self):
        # armadura 3 | concentrar (esqueleto simples d8=1, armadura nova 1) | ataque 4 (x1,5 = 6) ...
        c = montar("esqueleto", [3, 1, 1, 4, 1, 1], vida_inimigo=20, sorteios=[0.9, 0.9])
        c.turno("concentrar")
        c.turno("atacar")
        self.assertEqual(c.inimigo.vida, 20 - 6)          # 4 x1,5 = 6 inteiros, a armadura não valeu
        self.assertFalse(c.jogador.concentrado)            # o foco foi gasto

    def test_golpe_concentrado_nunca_e_esquivado(self):
        c = montar("olho", [2, 5, 2], sorteios=[], vida_inimigo=20)   # sem sorteios: nem tenta esquivar
        c.turno("concentrar")
        eventos = c.turno("atacar")
        self.assertEqual(c.inimigo.vida, 20 - 8)           # 5 x1,5 = 7,5 -> 8
        self.assertNotIn("desviou", eventos[0].texto)

    def test_golpe_concentrado_ignora_a_guarda_do_cogumelo(self):
        c = montar("cogumelo", [1, 1, 2, 4, 1], vida_inimigo=30)
        c.turno("atacar")                       # j 1 (sem guarda ainda) | cogumelo ataca e envenena
        c.turno("concentrar")                   # veneno rola 2
        c.turno("atacar")                       # j 4 x1,5 = 6, sem bloquear 2 | veneno rola 1
        self.assertEqual(c.inimigo.vida, 30 - 1 - 6)

    def test_respiracao_cura_ao_concentrar(self):
        c = montar("goblin", [2, 1], vida_jogador=20, cura_concentrar=3)
        c.turno("concentrar")                   # +3 e o goblin rola 2
        self.assertEqual(c.jogador.vida, 20 + 3 - 2)


class TesteCriticoEDuplo(unittest.TestCase):
    def test_critico_dobra_o_dano(self):
        c = montar("goblin", [4, 1, 1], sorteios=[0.1], chance_critico=0.5)
        eventos = c.turno("atacar")
        self.assertEqual(c.inimigo.vida, 10 - 8)
        self.assertTrue(eventos[0].critico)
        self.assertIn("CRÍTICO", eventos[0].rolagem)

    def test_sem_sorte_nao_ha_critico(self):
        c = montar("goblin", [4, 1, 1], sorteios=[0.9], chance_critico=0.5)
        eventos = c.turno("atacar")
        self.assertEqual(c.inimigo.vida, 10 - 4)
        self.assertFalse(eventos[0].critico)

    def test_critico_e_foco_somam(self):
        c = montar("goblin", [2, 1, 3, 1, 1], sorteios=[0.1], chance_critico=0.5, vida_inimigo=30)
        c.turno("concentrar")                   # goblin rola 2 e 1
        c.turno("atacar")                       # j 3, crítico + foco = x2,5 = 7,5 -> 8 | goblin rola 1
        self.assertEqual(c.inimigo.vida, 30 - 8)

    def test_golpe_duplo_ataca_duas_vezes(self):
        c = montar("goblin", [3, 4, 2, 1], sorteios=[0.1], chance_duplo=0.5)   # j 3 | duplo! j 4 | goblin 2 e 1
        eventos = c.turno("atacar")
        self.assertEqual(c.inimigo.vida, 10 - 3 - 4)
        self.assertEqual([e.extra for e in eventos], [False, True, False])
        self.assertEqual([e.quem for e in eventos], ["jogador", "jogador", "inimigo"])   # os 2 golpes são ANTES do inimigo
        self.assertIn("Golpe duplo", eventos[1].rolagem)

    def test_golpe_duplo_nao_acontece_se_o_inimigo_morreu(self):
        c = montar("goblin", [6], vida_inimigo=5, chance_duplo=1.0)
        eventos = c.turno("atacar")
        self.assertEqual(len(eventos), 1)


class TesteEscudo(unittest.TestCase):
    def test_o_escudo_rola_primeiro_em_evento_proprio_e_absorve_dano(self):
        # escudo 2+3 = 5 | ataque 4 | goblin rola 4 e 1 (fica com 4)
        c = montar("goblin", [2, 3, 4, 4, 1], escudo_dados=2)
        eventos = c.turno("atacar")
        self.assertEqual([e.acao for e in eventos], ["escudo", "atacar", "atacar"])
        self.assertEqual(eventos[0].dados, [(3, 2), (3, 3)])
        self.assertEqual(eventos[0].escudo, 5)
        self.assertEqual(c.jogador.vida, 30)                  # os 4 de dano foram absorvidos
        self.assertEqual(c.jogador.escudo, 0)                 # acabou junto com o turno do inimigo
        self.assertEqual(eventos[-1].escudo, 0)

    def test_escudo_so_cobre_ate_o_seu_valor(self):
        c = montar("goblin", [1, 4, 4, 1], escudo_dados=1)    # escudo 1 | goblin 4 -> entram 3
        c.turno("atacar")
        self.assertEqual(c.jogador.vida, 27)

    def test_escudo_tambem_nasce_ao_concentrar(self):
        c = montar("goblin", [3, 1, 1], escudo_dados=1)       # escudo 3 | goblin 1 (absorvido)
        eventos = c.turno("concentrar")
        self.assertEqual(c.jogador.vida, 30)
        self.assertEqual(eventos[0].dados, [(3, 3)])

    def test_muralha_rola_d4_de_escudo(self):
        c = montar("goblin", [4, 6, 2, 1], escudo_d4=1)       # escudo d4 = 4 | ataque 6 | goblin 2
        eventos = c.turno("atacar")
        self.assertEqual(eventos[0].dados, [(4, 4)])
        self.assertEqual(c.jogador.vida, 30)

    def test_veneno_ignora_o_escudo(self):
        c = montar("cogumelo", [3])
        c.jogador.veneno = 2
        c.jogador.escudo = 5
        c.inimigo.agir(c)
        self.assertEqual(c.jogador.vida, 27)
        self.assertEqual(c.jogador.escudo, 5)

    def test_ataque_carregado_ignora_o_escudo(self):
        c = montar("esqueleto", [1, 3, 2, 3, 1, 4, 4, 2], sorteios=[0.1])
        c.turno("atacar")                                      # esqueleto começa a carregar (2+3)
        c.jogador.escudo_dados = 0
        c.jogador.escudo = 10                                  # escudo "grátis" só para o teste
        c.turno("concentrar")                                  # solta 4+4 = 8: o escudo não vale
        self.assertEqual(c.jogador.vida, 30 - 8)


class TesteCogumelo(unittest.TestCase):
    def test_ataque_envenena_por_3_turnos(self):
        c = montar("cogumelo", [4, 2])
        c.turno("atacar")
        self.assertEqual(c.jogador.vida, 28)
        self.assertEqual(c.jogador.veneno, 3)

    def test_veneno_causa_dano_e_o_cogumelo_nao_ataca(self):
        c = montar("cogumelo", [1, 1, 3])      # j 1 | cogumelo 1 (+veneno) | (concentrar) veneno rola 3
        c.turno("atacar")
        eventos = c.turno("concentrar")
        self.assertEqual(eventos[-1].acao, "veneno")
        self.assertEqual(c.jogador.veneno, 2)
        self.assertEqual(c.jogador.vida, 29 - 3)

    def test_fica_na_defensiva_durante_o_veneno(self):
        c = montar("cogumelo", [4, 1, 6, 1], vida_inimigo=20)
        c.turno("atacar")                      # j 4 (sem guarda) | cogumelo 1 + veneno
        self.assertEqual(c.inimigo.vida, 16)
        eventos = c.turno("atacar")            # j 6 -> guarda bloqueia 2 -> 4 | veneno 1
        self.assertEqual(c.inimigo.vida, 12)
        self.assertIn("bloqueou 2", eventos[0].texto)

    def test_ciclo_volta_a_atacar_quando_o_veneno_acaba(self):
        c = montar("cogumelo", [1] * 10, vida_inimigo=50)
        c.turno("atacar")
        for _ in range(3):
            self.assertEqual(c.turno("atacar")[-1].acao, "veneno")
        self.assertEqual(c.jogador.veneno, 0)
        self.assertEqual(c.turno("atacar")[-1].acao, "atacar")
        self.assertEqual(c.jogador.veneno, 3)


class TesteGoblin(unittest.TestCase):
    def test_sempre_rola_dois_dados_e_fica_com_o_maior(self):
        c = montar("goblin", [1, 2, 4])             # jogador 1 | goblin 2 e 4
        eventos = c.turno("atacar")
        self.assertEqual(c.jogador.vida, 26)        # dano 4
        self.assertEqual(eventos[1].dados, [(4, 2), (4, 4)])
        self.assertEqual(eventos[1].descartados, [0])       # o dado menor (2) não vale
        self.assertEqual(eventos[1].rolagem, "Goblin rolou 2 e 4")

    def test_dois_dados_iguais_sao_critico_x1_5(self):
        c = montar("goblin", [1, 3, 3])             # jogador 1 | goblin 3 e 3 -> 3 x1,5 = 4,5 -> 5
        eventos = c.turno("atacar")
        self.assertEqual(c.jogador.vida, 25)
        self.assertTrue(eventos[1].critico)
        self.assertIn("CRÍTICO", eventos[1].rolagem)
        self.assertEqual(eventos[1].descartados, [])         # nos dois dados iguais, ambos valem

    def test_dados_diferentes_nao_sao_critico(self):
        c = montar("goblin", [1, 3, 4])
        eventos = c.turno("atacar")
        self.assertEqual(c.jogador.vida, 26)
        self.assertFalse(eventos[1].critico)

    def test_critico_do_goblin_tambem_e_absorvido_pelo_escudo(self):
        c = montar("goblin", [3, 2, 2, 2], escudo_dados=1)   # escudo 3 | ataque 2 | goblin 2 e 2 (dano 3)
        c.turno("atacar")
        self.assertEqual(c.jogador.vida, 30)

    def test_ataca_todo_turno(self):
        c = montar("goblin", [1, 1, 1, 1, 1, 1], vida_inimigo=30)
        for _ in range(2):
            self.assertEqual(c.turno("atacar")[-1].quem, "inimigo")


class TesteOlhoVoador(unittest.TestCase):
    def test_esquiva_anula_o_dano(self):
        c = montar("olho", [6, 3], sorteios=[0.1])
        eventos = c.turno("atacar")
        self.assertEqual(c.inimigo.vida, 10)
        self.assertIn("desviou", eventos[0].texto)

    def test_sem_esquiva_leva_o_dano(self):
        c = montar("olho", [6, 3], sorteios=[0.5])
        c.turno("atacar")
        self.assertEqual(c.inimigo.vida, 4)


class TesteEsqueleto(unittest.TestCase):
    def test_comeca_com_armadura_que_reduz_o_dano(self):
        c = montar("esqueleto", [2, 5, 3, 1], sorteios=[0.9])
        self.assertEqual(c.inimigo.armadura, 2)
        eventos = c.turno("atacar")
        self.assertEqual(c.inimigo.vida, 10 - 3)
        self.assertIn("armadura bloqueou 2", eventos[0].texto)
        self.assertEqual(c.inimigo.armadura, 1)
        self.assertEqual(eventos[-1].acao, "armadura")

    def test_armadura_nunca_deixa_dano_negativo(self):
        c = montar("esqueleto", [3, 1, 3, 1], sorteios=[0.9])
        c.turno("atacar")
        self.assertEqual(c.inimigo.vida, 10)

    def test_ataque_carregado_guarda_e_depois_causa_o_maior(self):
        c = montar("esqueleto", [1, 3, 2, 3, 1, 4, 4, 2], sorteios=[0.1, 0.99])
        eventos = c.turno("atacar")
        self.assertEqual(eventos[1].acao, "carregar")
        self.assertTrue(eventos[1].carregando)
        self.assertEqual(c.jogador.vida, 30)
        eventos = c.turno("concentrar")
        self.assertEqual(eventos[1].acao, "carregado")
        self.assertEqual(c.jogador.vida, 30 - 8)
        self.assertFalse(eventos[1].carregando)

    def test_carregado_fica_com_o_valor_guardado_se_for_maior(self):
        c = montar("esqueleto", [1, 3, 4, 4, 1, 1, 1, 2], sorteios=[0.1, 0.99])
        c.turno("atacar")
        c.turno("concentrar")
        self.assertEqual(c.jogador.vida, 30 - 8)


class TesteCartas(unittest.TestCase):
    def carta(self, nome):
        return next(c for c in cartas.CARTAS if c["nome"] == nome)

    def test_carta_soma_efeitos(self):
        j = Lutador("Guerreiro", 30, 20, usos_cura=1)
        cartas.aplicar(self.carta("Vigor"), j)
        self.assertEqual((j.vida_max, j.vida), (36, 26))
        cartas.aplicar(self.carta("Poções"), j)
        self.assertEqual(j.usos_cura, 3)

    def test_chances_somam_sem_erro_de_ponto_flutuante(self):
        j = Lutador("Guerreiro", 30, 30)
        cartas.aplicar(self.carta("Golpe Duplo"), j)
        cartas.aplicar(self.carta("Golpe Duplo"), j)
        self.assertEqual(j.chance_duplo, 0.8)
        cartas.aplicar(self.carta("Lâmina Gêmea"), j)
        self.assertEqual(j.chance_duplo, 1.0)       # chance nunca passa de 100%

    def test_coracao_de_dragao_cura_tudo_sem_passar_do_maximo(self):
        j = Lutador("Guerreiro", 30, 5, usos_cura=0)
        cartas.aplicar(self.carta("Coração de Dragão"), j)
        self.assertEqual((j.vida_max, j.vida, j.usos_cura), (45, 45, 1))

    def test_sorteio_tem_cartas_diferentes_e_respeita_limites(self):
        j = Lutador("Guerreiro", 30, 30, dados_ataque=3, escudo_dados=3, escudo_d4=2)
        for semente in range(60):
            nomes = [c["nome"] for c in cartas.sortear(j, random.Random(semente))]
            self.assertEqual(len(set(nomes)), 3)
            self.assertNotIn("Olho Treinado", nomes)
            self.assertNotIn("Barreira", nomes)
            self.assertNotIn("Muralha", nomes)

    def test_raridades_comum_aparece_mais_que_lendaria(self):
        j = Lutador("Guerreiro", 30, 30)
        rng = random.Random(1)
        contagem = Counter(c["raridade"] for _ in range(1500) for c in cartas.sortear(j, rng))
        self.assertGreater(contagem[0], contagem[1])
        self.assertGreater(contagem[1], contagem[2])
        self.assertGreater(contagem[2], contagem[3])
        self.assertGreater(contagem[3], 0)

    def test_troca_nao_repete_as_cartas_anteriores(self):
        j = Lutador("Guerreiro", 30, 30)
        for semente in range(40):
            rng = random.Random(semente)
            antes = cartas.sortear(j, rng)
            depois = cartas.sortear(j, rng, excluir=[c["nome"] for c in antes])
            self.assertFalse({c["nome"] for c in antes} & {c["nome"] for c in depois})


if __name__ == "__main__":
    unittest.main()
