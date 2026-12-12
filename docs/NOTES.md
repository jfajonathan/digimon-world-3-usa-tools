# Notas técnicas — Digimon World 3 (USA, SLUS-01436)

Tudo abaixo foi lido do disco ou da memória do emulador. O que não foi confirmado está marcado como **hipótese**.

## Disco

- Imagem MODE2/2352. Dados úteis de cada setor: bytes 24..2071.
- O diretório ISO da raiz tem só `SLUS_014.36` (LBA 24), `SYSTEM.CNF` e `DUMMY.;1`. Os arquivos do jogo ficam num **diretório escondido**: `PRO` em LBA 474, `DAT` em 1610 e `STR` em 141851 (`tools/hidden_dir.py` lista).
- Telas e modos são **overlays** (`*.PRO`), carregados em **`0x80082448`** (confirmado pela tabela de recompensas em `STFGTREP`).

| Arquivo | LBA | Tamanho | Função |
|---|---|---|---|
| `FIELDSTG.PRO` | 556 | 100168 | modo de campo (andar pelos mapas) |
| `FIGHTSTG.PRO` | 605 | 135352 | batalha |
| `STFGTREP.PRO` | 789 | 25932 | relatório de batalha (XP) |
| `STGDGLAB.PRO` | 802 | 53644 | Digimon Lab |
| `STSTATUS.PRO` | 897 | 99780 | menu de status, **inclui a tela de mapa** |
| `SDIGIEDT.PRO` | 672 | 13580 | só dados de interface (editor de digievolução) |

O executável (LBA 24, cabeçalho de 0x800) é carregado em `0x80010000`. Há uma tabela de LBAs de arquivos em `0x800450C0`.

## Memória (RAM do PS1 = base `0x80000000`)

| Endereço | O que é |
|---|---|
| `0x80048518` | Contagem regressiva de encontros aleatórios (sorteada 0..~1279; batalha quando chega a 0). O cheat "No Random Battles" grava `0x05F5E0FF` aqui, e esse valor **fica salvo no jogo**. |
| `0x8004851C` | **Estrutura de área**: meia-palavra com o id da área; `+4` X; `+8` Z; `+12` direção/entrada. O código de saída de áreas (`FIELDSTG`) grava isso; o carregador no executável (`0x800126CC`, `0x800132DC`) lê. Ao fechar um menu o jogo **recarrega a área a partir dessa estrutura**. |
| `0x80048530..38` | Relógio do jogo (não é posição). |
| `0x80042796..0x800427A1` | Flags "participou da batalha" por membro/slot de digievolução (usadas pelo XP share). |
| `0x8004AFC4` | Estado do controle (usado por cheats do tipo joker). |

## XP share (`patches/patch_xp_share.py`)

- Rotina em `STFGTREP`, RAM `0x80085010` (arquivo `+0x2BC8`, LBA 794, offset 968 do setor). Código idêntico ao da versão europeia, endereços diferentes.
- O patch força as 12 flags; o jogo então divide XP por 3 e DVEXP por 9. Duas instruções em `0x80085148/0x80085150` retiram a divisão da XP, e uma em `0x80086040` retira a da DVEXP.
- Corrigido um *load delay* em `lw v0,0x70(s4)` do patch original.

## Fast travel pelo mapa (`patches/patch_fast_travel.py`) — funcionando

Testado no jogo: com o mapa aberto, cursor num ícone liberado e X, a área/posição do local foi gravada na estrutura `0x8004851C` (conferido pelo monitor de memória) e o jogo carregou o campo ali ao sair do menu.

Descoberto em `STSTATUS.PRO`:

- Tela de mapa por quadro: `0x80098654` chama, com o mesmo objeto, `0x80097a68` (entrada), `0x80097644` (teste de cursor) e `0x80097f2c` (desenho).
- Objeto do mapa (visto na RAM em `0x800B0374`): **`+172 + 4*(id-1)`** = 46 flags de locais **liberados** (é o que decide quais ícones aparecem); **`+388`** = 1 enquanto o cursor está sobre um ícone; **`+392`** = id desse ícone (1..46).
- Botões são testados por **número de bit**: 4 cima, 5 direita, 6 baixo, 7 esquerda, 10 L1, 11 R1, 12 triângulo, 13 círculo, 14 **X**, 15 quadrado.
- X no mapa (`0x80097ED4`) toca um som e põe `+12(obj) = 3`. O patch troca as duas instruções em `0x80097F0C` por `jal` para a rotina nova e conserva a ação original dentro dela.
- A tabela de 46 destinos (área "normal" e "alt" do outro servidor, X, Z) segue a do mod europeu de Flawe. Escolhe-se "alt" quando a área atual é `>= 0x270`. Só área, X e Z são gravados (gravar também a direção deixou o personagem invisível num teste).
- **Espaço para o código:** o jogo carrega setores inteiros e o último setor de `STSTATUS` tem 572 bytes zerados depois do fim do arquivo (`0x8009AA0C`). Código (176 bytes) e tabela empacotada (368 bytes) ficam ali. Conferido na RAM (`tools/checkloaded.py`).
- **Tamanho de arquivo:** o jogo lê `(próximo LBA - LBA do arquivo)` setores usando a tabela de LBAs do executável (`0x800450C0`). Por isso não dá para aumentar um arquivo sem mexer nos vizinhos; usar o preenchimento do último setor evita isso.

Limitações do mod original que também valem aqui: viagem pode pular eventos da história, e falar com NPCs que não deveriam estar na área pode travar.

## Ferramentas (`tools/`)

- `mips.py`: desassemblador + montador MIPS (R3000) e leitor de arquivos da imagem.
- `ramdump.py`, `monitor2.py`, `dumpw.py`, `diffram.py`: leitura **somente leitura** da memória do DuckStation e comparação de capturas.
- `find_*.py`, `showcode.py`, `mapscan.py`, `btnscan.py`, `caves.py`…: busca e desassembly nas telas.
- `simulate.py`, `test_div.py`, `test_dv.py`: simulam as rotinas alteradas.
