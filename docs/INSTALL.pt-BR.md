# Guia de instalação (pt-BR)

Mods para **Digimon World 3 (USA, `SLUS-01436`)** e **Digimon World 2003 (Europa, `SLES-03936`, o mesmo jogo com outro nome)**, para o emulador **DuckStation** no Windows.
English version: [INSTALL.en.md](INSTALL.en.md)

> Nada do jogo está neste repositório. Você precisa do **seu próprio disco**, obtido legalmente. As ferramentas só lêem a sua imagem e criam arquivos novos; o original nunca é alterado.

## 1. Os mods

Cada mod tem o seu próprio PPF.

| Mod (pasta do PPF) | O que faz | Como usar no jogo | USA | EU |
|---|---|---|---|---|
| **XP Share** | Os 3 Digimon do grupo recebem a XP inteira (x3, sem divisão), e as digievoluções recebem DVEXP cheia. | Automático. | sim | sim |
| **No DVEXP Penalty** | Remove a penalidade de XP de habilidade em nível alto e nas formas Super/Mega: cada batalha rende 1 nível de habilidade. | Automático. | sim | sim |
| **Fast Travel** | Viaja pelo mapa do menu de status, só para lugares já visitados. | Status → mapa → cursor num ícone → **X**. | sim | (*) |
| **Fast Travel + Servers** | O mesmo, e **Quadrado** no mapa alterna entre os servidores Asuka/Amaterasu. | No mapa, **Quadrado**, depois **X** no destino. | sim | sim |
| **Evo Swap** | Troca as digievoluções equipadas sem ir ao Pixiemon. | Status do Digimon → "Choose digivolve" → **R1/L1**. | sim | sim |

| **Gym NPCs** | Um NPC de inn (Gatomon) e um de save (Guardromon) no Legendary Gym do setor norte, em Asuka e Amaterasu. Ainda não testado no jogo. | Falar com o NPC, perto da entrada. | não | sim |
| **Gym Training** | No Legendary Gym, o treino nunca falha e sempre dá o maior ganho possível, sem reduzir nenhum atributo. Outros ginásios não mudam. Ainda não testado no jogo. | Treinar normalmente no Legendary Gym. | não | sim |
| **All Mods** | Todos os mods acima num único PPF (XP Share, No DVEXP Penalty, Fast Travel + Servers, Evo Swap). | O mesmo de cada um. | sim | sim |

(*) A versão europeia só tem o fast travel com servidores.

Extras: cheat de encontros aleatórios (seção 6) e conversor de save americano → europeu (seção 7).

**Só um PPF por vez.** O DuckStation carrega um único `.ppf` por disco. Para ter todos os mods, use o PPF **All Mods**. Para uma combinação parcial (por exemplo só 2 mods), use uma imagem patchada (seção 5).

Estado dos testes: a versão **americana** foi testada no jogo (fast travel, servidores, troca de digievoluções; save convertido). XP share e remoção das penalidades passaram em simulação, sem confirmação em batalha real. A versão **europeia** passou em todas as simulações, mas **não foi testada no jogo**. O cheat de encontros nunca foi verificado. O carregamento automático do `.ppf` no DuckStation também ainda não foi testado.

## 2. Preparação (uma vez)

1. Instale o **Python 3.10 ou mais novo** (https://www.python.org). Marque "Add python.exe to PATH".
2. Baixe este repositório (Code → Download ZIP) e extraia, ou use `git clone`.
3. Abra o PowerShell **dentro da pasta do repositório** (`dw3-tools`).
4. Tenha o jogo em `.bin` + `.cue` crus (2352 bytes por setor, "MODE2/2352").
   - **Americano:** o MD5 conhecido do `.bin` original é `20370072F9309828A33916B44AF059D4`. Com outro dump, os patches recusam gravar (conferem os bytes originais).
   - **Europeu em `.ecm`:** descompacte antes:
     ```powershell
     python tools\unecm.py "Digimon World 2003 (E) [SLES-03936].bin.ecm" "Digimon World 2003 (E).bin"
     ```
     Crie também o `.cue` com o mesmo nome (modelo na seção 5B).
   - **`.chd`, `.iso`, `.img`:** converta para `.bin/.cue` antes (por exemplo com `chdman extractcd`).

## 3. Gerar os PPFs (um por mod)

Um comando cria os PPFs de todos os mods e confere cada um (original + PPF tem de ser igual à imagem patchada):

```powershell
python tools\build_ppfs.py usa "Digimon World 3 (USA).bin" "PPF"
python tools\build_ppfs.py eu  "Digimon World 2003 (E).bin" "PPF"
```

Resultado, uma pasta por mod, com o arquivo já no nome certo (o mesmo do `.bin`):

```
PPF\XP Share\Digimon World 3 (USA).ppf
PPF\No DVEXP Penalty\Digimon World 3 (USA).ppf
PPF\Fast Travel\Digimon World 3 (USA).ppf
PPF\Fast Travel + Servers\Digimon World 3 (USA).ppf
PPF\Evo Swap\Digimon World 3 (USA).ppf
PPF\All Mods\Digimon World 3 (USA).ppf
```

Para gerar só um (por exemplo o All Mods), acrescente o nome no fim: `python tools\build_ppfs.py usa "Digimon World 3 (USA).bin" "PPF" "All Mods"`.

Tamanhos: cerca de 1 a 2 KB cada. As exceções são **Fast Travel + Servers e All Mods na versão americana (~100 KB)** (o All Mods europeu tem 2,8 KB), porque a tela de status precisa ser movida de lugar no disco. O script cria uma cópia temporária de cerca de 650 MB ao lado do original e a apaga ao terminar.

Os `.ppf` contêm trechos do código do jogo, por isso **não ficam no repositório**: cada pessoa gera os seus.

## 4. Instalar no DuckStation com PPF (Método A)

1. Deixe o disco original (`.bin` + `.cue`) numa pasta, por exemplo `C:\ISOS\Digimon World 3\`.
2. Copie para essa pasta **um** `.ppf` (o do mod que quer), com o nome igual ao do `.bin`:
   ```
   Digimon World 3 (USA).bin
   Digimon World 3 (USA).cue
   Digimon World 3 (USA).ppf     <- do mod escolhido
   ```
3. Abra o jogo normalmente (pelo `.cue`). O DuckStation aplica o `.ppf` ao carregar; não há botão.
4. Para trocar de mod, substitua o `.ppf`. Para o jogo original, remova-o.

> **Importante:** pelo código do DuckStation, ele lê PPF1/2/3 e aplica por posição no arquivo cru. Não confirmei a regra do nome nem testei no seu DuckStation. Se o jogo abrir sem o mod, use o Método B.
>
> O PPF só vale para o **mesmo `.bin`** de onde foi gerado. Outro dump (outra região, outro rip) não tem os bytes certos nesses lugares e pode travar. O DuckStation não confere isso.

## 5. Alternativa: imagem patchada (Método B)

Use para **combinar mods**. Cada comando lê o resultado do anterior; pule os que não quer.

**Americano** (ordem importa; `patch_extend_status.py` só é necessário para juntar fast travel com troca de digievoluções, ou para ter os servidores):

```powershell
python patches\patch_xp_share.py "Digimon World 3 (USA).bin" passo1.bin 3
python patches\patch_dvexp_penalty.py passo1.bin passo2.bin
python patches\patch_extend_status.py passo2.bin passo3.bin
python patches\patch_fast_travel.py passo3.bin passo4.bin
python patches\patch_evo_swap.py passo4.bin "Digimon World 3 (USA) [Mods].bin"
```

(No `patch_xp_share.py`, troque o `3` por `1` para XP normal.)

**Europeu:** os scripts usam endereços europeus, então rode pelo Python (os quatro, em ordem, ou só os que quer):

```powershell
python -c "import sys; sys.path.insert(0,'patches'); sys.path.insert(0,'tools'); import europe as e; e.apply(); e.xp_share('Digimon World 2003 (E).bin','p1.bin'); sys.argv=['x','p1.bin','p2.bin']; e.DV.main(); sys.argv=['x','p2.bin','p3.bin']; e.FT.main(); sys.argv=['x','p3.bin','Digimon World 2003 (E) [Mods].bin']; e.EV.main()"
```

Depois crie o `.cue` com o **mesmo nome** do novo `.bin`:

```
FILE "Digimon World 3 (USA) [Mods].bin" BINARY
  TRACK 01 MODE2/2352
    INDEX 01 00:00:00
```

No DuckStation: **System → Start File** e escolha o `.cue`. Para listar o jogo, **Settings → Game List → Add Search Directory**. Apague os `passoN.bin`/`pN.bin` depois.

## 6. Cheat de encontros aleatórios (opcional)

1. Copie `cheats\SLUS-01436.cht` (americano) ou `cheats\SLES-03936.cht` (europeu) para `%LOCALAPPDATA%\DuckStation\cheats\` (crie a pasta se faltar).
2. Com o jogo aberto, abra a lista de cheats do DuckStation (menu **Cheats**, ou clique direito no jogo → Properties → Cheats; o nome varia conforme a versão) e marque "More Random Battles 2x" ou "3x". Só um.
3. O código americano nunca foi confirmado em jogo; o europeu é derivado e também não foi testado.

## 7. Save

- Os mods **não mudam o formato do save**. Use o seu memory card normal.
- **Não use "Resume" nem save states antigos** na primeira vez: guardam o código antigo na RAM. Abra o disco do zero e carregue o save pelo cartão do jogo.
- Converter save americano → europeu:
  1. Faça backup dos dois cartões em `%LOCALAPPDATA%\DuckStation\memcards\`.
  2. Gere o cartão novo:
     ```powershell
     python tools\convert_save.py "Digimon World 3 (USA)_1.mcd" "convertido.mcd" --name eur
     ```
     (Só americano → europeu. `--name usa` apenas mantém o nome de arquivo americano dentro do cartão.)
  3. Feche o DuckStation e copie `convertido.mcd` sobre o cartão do jogo europeu (`Digimon World 2003 (Europe) (En,Fr,De,Es,It)_1.mcd`), **depois de guardar um backup dele**.
  4. Abra o jogo europeu e carregue o save no menu inicial. Testado: carregou.

## 8. Como testar

1. Carregue o save e abra o **menu de status**; ele abre normalmente.
2. **Fast travel:** cursor num ícone liberado e **X**. Com Servers, **Quadrado** alterna o servidor.
3. **Evo Swap:** página "Choose digivolve" → direita, cima/baixo, **R1**.
4. **XP Share / DVEXP:** uma batalha: XP para os 3 Digimon e 1 nível de habilidade por forma usada.

## 9. Problemas comuns

| Sintoma | Causa provável |
|---|---|
| Trava no início | Resume/save state antigo ou imagem de outra região. Abra do zero. |
| Menu de status igual ao original | O `.ppf` não foi aplicado: nome diferente do `.bin`, ou resume antigo. |
| Script diz "unexpected bytes ... nothing written" | A imagem não é o dump esperado. |
| Sem fast travel num lugar | Ainda não visitado (só os que o mapa mostra). |
| Servidor não alterna | Use o PPF "Fast Travel + Servers". |
| Quero dois mods ao mesmo tempo | PPF carrega um só; use imagem patchada (seção 5). |

## 10. Limitações

- EDC/ECC dos setores alterados não são recalculados: serve para emulador, não para mídia real.
- Sem mods para outras regiões (Japão).
