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

## Troca de digievoluções equipadas na tela de status (`patches/patch_evo_swap.py`) — funcionando (testado no jogo)

- A página "Choose digivolve" (objeto de processo na memória dinâmica; `+16` estado, `+92` espaço selecionado, `+108` foco na lista, `+112` rookie, `+116` cópia de 3 valores equipados, `+124` quantidade) tem a máquina de estados em `0x8008927C`; o estado 4 está em `0x8008940C`.
- Dados: bloco do rookie `0x80048C48 + 988*k`; **equipadas** = 3 halfwords em `+0x50`; **aprendidas** = 44 registros de 20 bytes em `+0x58` (halfword `+0` = valor guardado na lista).
- O Lab grava com a função do executável `0x8001746C` (ponteiro em `0x8004AC18`) e lê com `0x80017348` (`0x8004AC14`). A tela de status não confirma trocas sozinha, só lê.
- O patch engancha `0x8008941C` (lista focada) e roda uma rotina de 556 bytes: R1/L1 escolhem a próxima/anterior aprendida que não esteja equipada, gravam pelo commit do Lab e redesenham com `0x80087D5C` (nomes) e `0x80088114` (detalhes).

### Espaço (lição)

- O único espaço comprovadamente livre e carregado é o **preenchimento do último setor de `STSTATUS`** (572 bytes em `0x8009AA0C`). O fast travel (520 bytes) e a troca (556 bytes) **não cabem juntos**; os dois patches usam esse espaço e o segundo recusa gravar se o primeiro já está lá.
- **Erro que congelou o jogo:** uma primeira versão pôs a rotina em `0x80024694`, que parecia função morta (nada referenciava o `addiu sp`). Mas o compilador pôs `lui`/`lw` *antes* do prólogo e a entrada real, `0x8002468C`, é referenciada por tabela em `0x800555B0`. Não deduza código morto só por prólogo.
- Outras tentativas descartadas: bloco zerado de 1.624 bytes de `STSTATUS` (é uma estrutura de execução usada até `+1636`), região `0x800A4800` do executável (dados que mudam em jogo), blocos zerados do executável (provavelmente buffers).
- O carregador lê `(próxima entrada da tabela de LBAs) - (esta)` setores (confirmado: a memória depois dos 49 setores de `STSTATUS` é zero). Aumentar um arquivo exigiria mover todos os seguintes.
- **Tentativa de juntar os dois recursos (sem sucesso):**
  - O código de inicialização do executável **zera** `0x8005C480..0x80082448` a cada boot (loop em `0x80010EC4`). Esse intervalo é BSS, então nada que esteja no arquivo ali sobrevive.
  - `tools/deadchunks.py` divide `STSTATUS` pelos `jr ra` e exige que nada de fora (jal, desvio, ponteiro, constante, em exe e overlays) aponte para o trecho: **0 trechos livres** de 300 bytes ou mais. `tools/exegaps.py` também não achou trechos livres no código do executável.
  - Não achei o carregador de arquivos (nem pelo uso da tabela de LBAs, nem por `CdRead`, nem pelo destino `0x80082448`); o despachante de overlays não lê o cabeçalho por `lui 0x8008`.
  - Tamanho de um overlay: tudo que se viu é compatível com "ler `(próxima entrada) - (esta)` setores" e também com "ler o tamanho do registro do diretório"; não foi possível distinguir. Se for a segunda, realocar `STSTATUS` para o fim do disco com mais setores seria viável.
  - Versão enxuta estimada da troca (~450 bytes) + fast travel reduzido ainda passa dos 572 bytes.
### Solução: realocar e ampliar a tela de status (`patches/patch_extend_status.py`)

A pesquisa na internet resolveu o que faltava: o projeto de descompilação `ReGame-Labs/dw3_decomp` documenta que o jogo tem `FILE_TABLE` com **duas tabelas**: primeiro setor e **quantidade de setores** de cada arquivo (não é a diferença entre entradas vizinhas, como eu supunha).

- Neste disco (confirmado): LBAs em **u32** a partir de `0x800450C0` (entrada de `STSTATUS` em `0x8004535C`, valor 897) e quantidades em **u16** em `0x800471C0` (entrada em `0x800471C6`, valor 49; `WFIGHTTS` tem 8, e não 13).
- O arquivo `DUMMY.;1` (LBA 257930, 17.229 setores, 35 MB) é enchimento de zeros em setores modo 2 forma 1: espaço livre de verdade.
- A RAM de `0x8009AC48` a `0x800A4CA4` (41.052 bytes) fica zerada com a tela de status aberta (folga do slot de overlays; os estágios carregam em `0x800A4CA4`).
- O patch copia os 49 setores de `STSTATUS` para o LBA 258000 do `DUMMY`, acrescenta setores zerados e troca só as duas entradas de tabela. O fast travel continua no preenchimento do último setor e a troca de digievoluções vai para o primeiro setor extra (`0x8009AC48`). Os dois patches descobrem o local lendo as tabelas.
- Cadeia de uso: `patch_xp_share` -> `patch_extend_status` -> `patch_fast_travel` -> `patch_evo_swap`.
- No disco combinado, só mudam 2 setores do executável (as entradas) e setores do `DUMMY`.

### Quadrado no mapa: alternar entre os dois servidores (só na tela estendida)

- O mapa preenche os 46 flags de ícones (`objeto+172`) com a função `0x800999CC` (ponteiro em `0x8009AA08`), que pergunta `0x80099984` "estou no segundo servidor?" (área entre `0x270` e `0x2D6`). A flag de visitado é **por área** (`0x2000 | (área & 0xFF)`), então os dois servidores têm flags próprias; a tabela área->ícone fica em `0x8009A910`.
- O patch desvia essa pergunta para uma rotina que faz XOR com um byte de visão (`0x8009B3FC`), e o Quadrado (bit 15, em `0x80097EB8`) inverte o byte, zera os 46 flags e chama `0x800999CC` de novo. O X passa a escolher a versão do servidor **exibido**.
- O byte zera quando o menu é reaberto (o overlay é recarregado do disco). Testado por simulação; a testar no jogo.

## Penalidades das digievoluções (`patches/patch_dvexp_penalty.py`) — a testar no jogo

- **Atributos:** não há penalidade. `DIGIMON_DATA` (`0x8003EB68`, 55 entradas de `0x58` bytes; `tools/digimondata.py`) não tem valor negativo, e a forma digievoluída é somada aos totais do Digimon.
- **DVEXP** (`STFGTREP_getDigimonExp`, `0x80086010`): `n = recompensa*10/nível do Digimon` (ou `recompensa/5` acima do 50); o teto é 10 antes do `expLevel` da forma (byte `+0x3C`, 60 a 100) e 50 depois.
- **Custo** (`STFGTREP_addDigimonExp`, `0x80085CAC`): 10 por nível até o `expLevel`, 50 depois.
- O patch usa `min(nível,10)` no divisor e, depois do `expLevel`, multiplica por 5 o ganho (limitado a 10). A tabela de custo não muda, então o save continua coerente. Resultado: 1 nível de habilidade por batalha para cada forma usada.
- Não muda: nível e EXP do Digimon.

(Memória do que não deu certo antes:)
- Caminhos que sobravam para juntar os dois recursos: (1) realocar arquivos com tamanhos da tabela, (2) carregar código extra com o carregador do jogo a partir de um arquivo de teste não usado, (3) reduzir a tabela do fast travel (X/Z em 13 bits, 5 bytes por local, ~230 bytes) e a rotina da troca.

Limitações do mod original que também valem aqui: viagem pode pular eventos da história, e falar com NPCs que não deveriam estar na área pode travar.

## Ferramentas (`tools/`)

- `mips.py`: desassemblador + montador MIPS (R3000) e leitor de arquivos da imagem.
- `ramdump.py`, `monitor2.py`, `dumpw.py`, `diffram.py`: leitura **somente leitura** da memória do DuckStation e comparação de capturas.
- `find_*.py`, `showcode.py`, `mapscan.py`, `btnscan.py`, `caves.py`…: busca e desassembly nas telas.
- `simulate.py`, `test_div.py`, `test_dv.py`: simulam as rotinas alteradas.


## NPCs no Legendary Gym (EU) - `patches/patch_gym_npcs.py`

WSTAG720 (Asuka, LBA 1449) e WSTAG721 (Amaterasu, LBA 1452). Lista de atores em FieldState+0x4C, eventos em +0x24 (FieldState EU 0x80099D80). Fala com ação 0x7A1E abre a inn; 0x9001 inicia o evento 1200 (save), com o script copiado da inn de Asuka (WSTAG235). Posições (119,137) e (272,90): ajustar se caírem na parede. Ainda não testado no jogo.

## Treino no Legendary Gym (EU) - `patches/patch_gym_training.py`

STGTRAIN LBA 847, 42584 bytes, 21 setores, carrega em 0x80082CB0. Chance = 75 (+3/+6 acessório), bônus 50 ou 0; ganho = base + rand % range (funções 0x800861BC, 0x800863D4, 0x800865A0). Ginásio identificado por 0x80048D68 = 0x267 ou 0x2CF. Níveis de treino: Asuka 5, 6, 13; Amaterasu 11, 12, 13 (13 existe em todos os ginásios).

## Versão europeia (SLES_039.36) - `patches/europe.py`

- Overlays em `0x80082CB0`; tabelas de arquivos em `0x80045788` (setor de STSTATUS = 903) e `0x800478B2` (50 setores).
- `STSTATUS` tem 1464 bytes livres no último setor (`0x8009B6F8`): fast travel, Quadrado e troca cabem sem mover arquivos.
- `GAME` em `0x80048D34`; estrutura de área `0x80048D68`; controle `0x8004B7D0`; som `0x80055C48`; gravação das equipadas `0x8004B470`.
- Objeto do mapa: flags em `+168`, cursor `+384`, id do ícone `+388`. Na página de digievolução o objeto fica em `s3` (na americana, `s2`).
- Endereços achados com `tools/eumatch.py` e conferidos com `tools/euverify.py`. O cheat de encontros europeu não foi testado.
