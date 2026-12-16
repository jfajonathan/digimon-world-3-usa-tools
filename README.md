# Digimon World 3 (USA) — ferramentas e modificações

Engenharia reversa e modificações do **Digimon World 3 (USA, `SLUS-01436`)** para uso no emulador DuckStation.

> **Nada do jogo está neste repositório.** Não há ISO, `.bin`, saves nem dumps de memória, e o `.gitignore` os bloqueia.
> Você precisa do seu próprio disco, obtido legalmente. Todos os patches são aplicados numa **cópia** da imagem.

**Guias de instalação passo a passo / step-by-step install guides:** [pt-BR](docs/INSTALL.pt-BR.md) · [English](docs/INSTALL.en.md) (versões americana e europeia, imagem patchada ou PPF / USA and European, patched image or PPF).

Atalho: `python tools\build_ppfs.py usa|eu "original.bin" "PPF"` gera **um PPF por mod** (XP Share, No DVEXP Penalty, Fast Travel, Fast Travel + Servers, Evo Swap) mais o **All Mods** com tudo, e confere cada um. `tools/make_ppf.py` cria/confere um PPF a partir de qualquer imagem patchada. O DuckStation carrega só um `.ppf` por disco; para combinar mods use uma imagem patchada (veja os guias).

## O que tem aqui

| Pasta | Conteúdo |
|---|---|
| `patches/patch_xp_share.py` | Gera uma cópia da imagem com **XP share** (os 3 Digimon e suas digievoluções recebem XP/DVEXP cheios). |
| `patches/patch_fast_travel.py` | **Fast travel** no mapa do menu de status: cursor num ícone liberado + X; só locais já visitados. Com a tela estendida, **Quadrado** alterna o mapa entre os dois servidores. |
| `patches/patch_evo_swap.py` | **Troca de digievoluções equipadas** na tela de status (R1/L1 na página "Choose digivolve"), sem ir ao Pixiemon. Sozinho cabe no espaço original; junto com o fast travel, aplique antes `patch_extend_status.py`. |
| `patches/patch_extend_status.py` | Move a tela de status para a área livre `DUMMY` do disco com setores extras, para ter espaço de código. Com ele, **fast travel e troca de digievoluções funcionam juntos** (aplique nesta ordem: xp_share, extend_status, fast_travel, evo_swap). |
| `patches/patch_dvexp_penalty.py` | Remove as **penalidades de DVEXP** em nível alto e nas digievoluções avançadas: 1 nível de habilidade por batalha. |
| `patches/patch_gym_npcs.py` | **Só europeu:** NPC de inn e NPC de save no Legendary Gym (setor norte) de Asuka e Amaterasu. Passou em simulação; falta testar no jogo. |
| `patches/patch_gym_training.py` | **Só europeu:** treino no Legendary Gym sempre dá certo, com ganho máximo e sem perda de atributo. Passou em simulação; falta testar no jogo. |
| `tools/convert_save.py` | Converte o save americano (memory card `.mcd`) para o formato da versão europeia. `python tools\convert_save.py usa.mcd novo.mcd [--name eur\|usa]`. Testado: o save convertido carregou no Digimon World 2003. |
| `cheats/SLUS-01436.cht` | Cheats do DuckStation: `More Random Battles` (2x/3x). Vão em `%LOCALAPPDATA%\DuckStation\cheats`. |
| `tools/` | Desassemblador/montador MIPS (`mips.py`), leitor da imagem, leitor **somente-leitura** da memória do DuckStation, simuladores e scripts de análise. |
| `docs/NOTES.md` | Mapa do disco, endereços descobertos e estado de cada trabalho. |

## Versão europeia (SLES-03936)

Os mods europeus usam `patches/europe.py` (endereços europeus, sem linha de comando). Sobre a imagem europeia crua (use `tools\unecm.py` se ela estiver em `.ecm`):

```powershell
python tools\build_ppfs.py eu "Digimon World 2003 (E).bin" "PPF"
```

Simulação: rode os testes de `tools\` com `--eu`. Ainda falta confirmar no jogo.

## Uso rápido

```powershell
# XP share + XP cheia (x3) + DVEXP cheia. Cria um arquivo novo, a imagem original só é lida.
python patches\patch_xp_share.py "Digimon World 3 (USA).bin" "Digimon World 3 (USA) [XP Share].bin" 3
```

```powershell
# Fast travel pelo mapa (aplique sobre a imagem já com XP share, ou sobre a original)
python patches\patch_fast_travel.py "Digimon World 3 (USA) [XP Share].bin" "Digimon World 3 (USA) [XP Share + Fast Travel].bin"
python tools\test_fasttravel.py "Digimon World 3 (USA) [XP Share + Fast Travel].bin"   # simulação
```

Crie também um `.cue` apontando para o novo `.bin` (`FILE "nome.bin" BINARY` / `TRACK 01 MODE2/2352` / `INDEX 01 00:00:00`).
O patch confere os bytes originais antes de gravar e não escreve nada se a imagem for diferente da esperada.

## Estado

- **XP share:** feito e testado por simulação do código MIPS (4096 combinações de flags). Ainda sem teste em batalha real.
- **Encontros aleatórios (cheat):** feito, falta validar no jogo.
- **Fast travel pelo mapa do jogo:** feito e testado no jogo. No mapa do menu de status, cursor num ícone liberado + X. Só lugares já visitados (os que o jogo mostra no mapa).
- **Troca de digievoluções equipadas na tela de status:** feito e testado no jogo (R1/L1 na página Choose digivolve). Convive com o fast travel no mesmo disco (versão americana via `patch_extend_status.py`).

## Créditos

- O XP share é uma adaptação, para a versão americana, do trabalho de **Richard Pacco** (`DMW2003-Exp-Share`, versão europeia), com um erro de leitura de memória corrigido.
- O multiplicador de XP original em forma de cheat é de **Bry-Dev** (`duckstation/chtdb`).
- O fast travel segue a ideia do mod europeu de **Flawe** (*Digimon World 2003 Fast Travel*). Os arquivos dele **não** estão aqui.

## Limites conhecidos

As alterações não recalculam EDC/ECC dos setores; emuladores ignoram isso, mas não serve para gravar em mídia real.
