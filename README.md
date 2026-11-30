# Roll & Rampage

Demo de um jogo 2D de combate em turnos com dados e cartas de upgrade (estilo roguelite),
feito em **Python + pygame**. Você é um guerreiro e enfrenta, em sequência, um Cogumelo,
um Goblin, um Olho Voador e um Esqueleto. Cada monstro tem um jeito próprio de lutar, e
depois de cada vitória você escolhe 1 de 3 cartas para ficar mais forte.

Inspirado em *Slice & Dice* e *Die in the Dungeon*.

## Como jogar

| Tecla | Ação |
| --- | --- |
| `1` | Atacar |
| `2` | Concentrar |
| `3` | Curar |
| `1` `2` `3` | Escolher uma carta (ou clicar) |
| `R` | Trocar as cartas (1 vez por escolha) |
| `F1` | Ajuda |
| `Esc` | Voltar |

O menu tem uma tela **Como jogar** com tudo explicado, e passar o mouse nos status e nas
cartas mostra uma dica.

## Rodando o código

Precisa de Python 3.10+ e do pygame.

```bash
# Linux (Mint/Ubuntu)
sudo apt install python3-pygame
python3 main.py

# Windows (ou qualquer sistema com pip)
py -m pip install -r requirements.txt
py main.py
```

Testes: `python3 -m unittest discover -s testes -t .`

## Gerando o executável no Windows

1. Instale o Python em <https://www.python.org/downloads/> (marque **Add python.exe to PATH**).
2. Baixe o projeto (`git clone https://github.com/lsbarcella/roll-and-rampage.git`) e abra a pasta.
3. Dê dois cliques em `build_windows.bat`.
4. O resultado fica em `dist\`: o `RollAndRampage.exe` e a pasta `assets`.
   **Os dois precisam ficar juntos** (as imagens e os sons não ficam dentro do `.exe`).
   Para entregar, compacte o conteúdo de `dist` em um `.zip`.

## Organização do código

| Arquivo | O que faz |
| --- | --- |
| `main.py` | Janela, teclas, mouse e fluxo das telas |
| `combate.py` | Regras do combate (sem pygame, testável) |
| `inimigos.py` | Comportamento de cada monstro |
| `cartas.py` | Cartas de upgrade e raridades |
| `config.py` | Números de balanceamento, cores e textos das dicas |
| `desenho.py`, `icones.py`, `animacao.py`, `fundo.py` | Interface, ícones, sprites e fundo |
| `audio.py`, `ferramentas/gerar_sons.py` | Sons e música (gerados por código) |
| `ajuda.py`, `creditos.py` | Textos da ajuda e dos créditos |
| `simular_balanceamento.py` | Joga milhares de partidas para ajustar a dificuldade |

## Créditos e agradecimentos

Este jogo só existe porque artistas e criadores compartilham o trabalho deles de graça. Obrigado!

| O quê | Autor(a) | Licença / uso | Link |
| --- | --- | --- | --- |
| Guerreiro (*Hero Knight*) | LuizMelo | CC0 | [luizmelo.itch.io/hero-knight](https://luizmelo.itch.io/hero-knight) |
| Cogumelo, Goblin, Olho Voador e Esqueleto (*Monsters Creatures Fantasy*) | LuizMelo | CC0 | [luizmelo.itch.io/monsters-creatures-fantasy](https://luizmelo.itch.io/monsters-creatures-fantasy) |
| Fundo da caverna (*The Dungeon Pack - Parallax Background*) | Pixfinity | uso livre, inclusive em projetos comerciais (conforme a página do autor) | [pixfinity.itch.io/the-dungeon-pack](https://pixfinity.itch.io/the-dungeon-pack) |
| Fonte *VT323* | Peter Hull (The VT323 Project Authors) | SIL Open Font License 1.1 (texto em `assets/fontes/OFL-VT323.txt`) | [fonts.google.com/specimen/VT323](https://fonts.google.com/specimen/VT323) |

Perfis dos autores: [LuizMelo](https://luizmelo.itch.io) e [Pixfinity](https://pixfinity.itch.io).
Vale conhecer o resto do trabalho deles.

**Sons e música:** gerados por código neste próprio projeto (`ferramentas/gerar_sons.py`), sem arquivos de terceiros.

**Ferramentas:** [Python](https://www.python.org), [pygame](https://www.pygame.org) e [PyInstaller](https://pyinstaller.org).

**Inspirações:** *Slice & Dice* e *Die in the Dungeon*.

**Desenvolvimento:** Leonardo dos Santos Barcella, com assistência de IA (Claude, da Anthropic).
