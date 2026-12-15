# Guia de instalação (pt-BR)

Mods para **Digimon World 3 (USA, `SLUS-01436`)** e **Digimon World 2003 (Europa, `SLES-03936`, o mesmo jogo com outro nome)**, para o emulador **DuckStation** no Windows.
English version: [INSTALL.en.md](INSTALL.en.md)

> Nada do jogo está neste repositório. Você precisa do **seu próprio disco**, obtido legalmente. Os patches só lêem a sua imagem e criam arquivos novos; o original nunca é alterado.

## 1. O que cada mod faz

| Mod | O que faz | Como usar no jogo |
|---|---|---|
| **XP Share** | Os 3 Digimon do grupo recebem a XP inteira (x3, sem divisão), e as digievoluções recebem DVEXP cheia. | Automático. |
| **Sem penalidade de DVEXP** | Remove a penalidade de XP de habilidade em nível alto e nas formas Super/Mega: cada batalha rende 1 nível de habilidade. | Automático. |
| **Fast travel** | Viaja direto pelo mapa do menu de status, só para lugares já visitados. | Menu de status → mapa → cursor sobre um ícone → **X**. |
| **Troca de servidor** | No mapa, alterna entre os dois servidores (Asuka/Amaterasu). | No mapa, **Quadrado**, e depois **X** no destino. |
| **Troca de digievoluções** | Troca as digievoluções equipadas sem ir ao Pixiemon. | Status do Digimon → página "Choose digivolve" → **R1/L1**. |
| **Cheat de encontros** | Mais batalhas aleatórias (2x/3x). | Ativar no DuckStation (seção 6). |
| **Conversor de save** | Converte um save americano para o europeu. | Seção 7. |

Estado dos testes: a versão **americana** foi testada no jogo (fast travel, servidores e troca de digievoluções; save convertido). O XP share e a remoção das penalidades passaram em simulação, ainda sem confirmação em batalha real. A versão **europeia** passou em todas as simulações, mas ainda não foi testada no jogo. O cheat de encontros nunca foi verificado.

## 2. Qual método usar

| | **A. PPF (recomendado)** | **B. Imagem patchada** |
|---|---|---|
| Resultado | Um arquivo `.ppf` pequeno ao lado do disco. O DuckStation aplica ao abrir. | Uma cópia nova do disco inteiro (650–690 MB). |
| Espaço | 3 KB a 100 KB | ~650 MB por variante |
| Precisa de Python | Só para gerar o `.ppf` | Sim |

O `.ppf` contém trechos do código do jogo, então **não fica no repositório**. Você o gera com a ferramenta `tools/make_ppf.py` (seção 4) ou usa um que eu gerei localmente.

## 3. Preparação (uma vez)

1. Instale o **Python 3.10 ou mais novo** (https://www.python.org). Marque "Add python.exe to PATH".
2. Baixe este repositório (Code → Download ZIP) e extraia, ou use `git clone`.
3. Abra o PowerShell **dentro da pasta do repositório** (`dw3-tools`).
4. Tenha a imagem do jogo em formato `.bin` + `.cue` crua (2352 bytes por setor, "MODE2/2352").
   - **Versão americana:** o MD5 do `.bin` original conhecido é `20370072F9309828A33916B44AF059D4`. Se o seu for outro, os patches recusam gravar (eles conferem os bytes originais).
   - **Versão europeia em `.ecm`:** descompacte antes:
     ```powershell
     python tools\unecm.py "Digimon World 2003 (E) [SLES-03936].bin.ecm" "Digimon World 2003 (E).bin"
     ```
     Crie também o `.cue` com o mesmo nome do `.bin` (modelo na seção 5).
   - **`.chd`, `.iso` ou `.img`:** converta para `.bin/.cue` antes (por exemplo com `chdman extractcd`).

## 4. Gerar os arquivos

### 4.1 Versão americana (SLUS-01436)

Tudo de uma vez (XP share x3 + DVEXP cheia + sem penalidades + fast travel + servidores + troca de digievoluções):

```powershell
python patches\usa.py "Digimon World 3 (USA).bin" "Digimon World 3 (USA) [Completo].bin"
```

Só o XP share (x3 e DVEXP cheia; troque `3` por `1` para XP normal):

```powershell
python patches\patch_xp_share.py "Digimon World 3 (USA).bin" "Digimon World 3 (USA) [XP Share].bin" 3
```

Mods avulsos, na ordem certa (cada comando lê o resultado do anterior):

```powershell
python patches\patch_xp_share.py "Digimon World 3 (USA).bin" passo1.bin 3
python patches\patch_dvexp_penalty.py passo1.bin passo2.bin
python patches\patch_extend_status.py passo2.bin passo3.bin
python patches\patch_fast_travel.py passo3.bin passo4.bin
python patches\patch_evo_swap.py passo4.bin "Digimon World 3 (USA) [Completo].bin"
```

Para uma combinação menor, pule os passos que não quer. Regra: **`patch_extend_status.py` vem antes** do fast travel e da troca de digievoluções, e só é necessário quando os **dois** são usados juntos (ou para ter os servidores). Sozinho, o fast travel ou a troca cabem no espaço original.

### 4.2 Versão europeia (SLES-03936)

Tudo de uma vez:

```powershell
python patches\europe.py "Digimon World 2003 (E).bin" "Digimon World 2003 (E) [Completo].bin"
```

Na Europa não há mods avulsos além disso (o script aplica todos); para só o XP share use o PPF `[XP Share]` (seção 4.3) ou:

```powershell
python -c "import sys; sys.path.insert(0,'patches'); import europe; europe.apply(); europe.xp_share('Digimon World 2003 (E).bin','Digimon World 2003 (E) [XP Share].bin')"
```

### 4.3 Gerar o PPF a partir da imagem patchada

Depois de gerar a imagem patchada (4.1 ou 4.2):

```powershell
python tools\make_ppf.py make "Digimon World 3 (USA).bin" "Digimon World 3 (USA) [Completo].bin" "Digimon World 3 (USA) [Completo].ppf"
python tools\make_ppf.py check "Digimon World 3 (USA).bin" "Digimon World 3 (USA) [Completo].bin" "Digimon World 3 (USA) [Completo].ppf"
```

O `check` aplica o PPF ao original e compara com a imagem patchada; deve imprimir `True`. Depois você pode **apagar a imagem patchada** e ficar só com o `.ppf`.

Tamanhos esperados: europeu 3 KB (completo) e 1 KB (XP); americano 100 KB (completo) e 1 KB (XP).

## 5. Instalar no DuckStation

### Método A: PPF

1. Deixe o disco original (`.bin` + `.cue`) numa pasta, por exemplo `C:\ISOS\Digimon World 3\`.
2. Copie o `.ppf` **para a mesma pasta, com exatamente o mesmo nome do `.bin`**, trocando só a extensão:
   ```
   Digimon World 3 (USA).bin
   Digimon World 3 (USA).cue
   Digimon World 3 (USA).ppf     <- o patch, mesmo nome
   ```
   Se você tem vários PPFs, só um pode ficar com o nome do disco; guarde os outros com nomes diferentes e renomeie o que quiser usar.
3. Abra o jogo normalmente pelo DuckStation (pelo `.cue` ou `.bin`). Ele aplica o `.ppf` ao carregar; não há botão.
4. Para voltar ao jogo original, renomeie ou remova o `.ppf`.

> **Importante:** a minha confirmação sobre o DuckStation vem da leitura do código dele: ele lê PPF1/2/3 e aplica por posição no arquivo cru. Eu **não testei** o carregamento automático do `.ppf` no seu DuckStation. Se o jogo abrir sem os mods (o menu de status sem o fast travel, por exemplo), use o Método B.
>
> O PPF precisa ser aplicado sobre o **mesmo `.bin`** em que foi gerado. Um dump diferente do jogo (outra região, outro rip) não terá os bytes certos nesses lugares e pode travar.

### Método B: imagem patchada

1. Coloque a imagem patchada (`[Completo].bin`) numa pasta e crie o `.cue` ao lado, com o **mesmo nome**:
   ```
   FILE "Digimon World 3 (USA) [Completo].bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```
2. No DuckStation: **System → Start File** e escolha o `.cue`. Para adicionar à lista, **Settings → Game List → Add Search Directory**.

## 6. Cheat de encontros aleatórios (opcional)

1. Copie `cheats\SLUS-01436.cht` (americano) ou `cheats\SLES-03936.cht` (europeu) para `%LOCALAPPDATA%\DuckStation\cheats\`. Crie a pasta `cheats` se não existir.
2. Com o jogo aberto, abra a lista de cheats do DuckStation (menu **Cheats**, ou clique direito no jogo na lista → Properties → Cheats; o nome exato varia conforme a versão) e marque "More Random Battles 2x" ou "3x". Ative só um.
3. O código do americano nunca foi confirmado em jogo; o europeu foi derivado e também não foi testado.

## 7. Save

- Os mods **não mudam o formato do save**. Use o seu memory card normal.
- **Não use "Resume" nem save states antigos** na primeira vez: eles guardam o código antigo na RAM (sem os mods). Abra o disco do zero e carregue o save pelo cartão do jogo.
- Converter save americano → europeu (o jogo europeu usa um formato levemente diferente):
  1. Faça backup dos dois cartões em `%LOCALAPPDATA%\DuckStation\memcards\`.
  2. Gere o cartão novo:
     ```powershell
     python tools\convert_save.py "Digimon World 3 (USA)_1.mcd" "convertido.mcd" --name eur
     ```
     (A conversão é só americano → europeu. `--name usa` apenas mantém o nome de arquivo americano dentro do cartão; o padrão é o nome europeu.)
  3. Feche o DuckStation e copie `convertido.mcd` sobre o cartão do jogo europeu (`Digimon World 2003 (Europe) (En,Fr,De,Es,It)_1.mcd`), **depois de salvar um backup dele**.
  4. Abra o jogo europeu e carregue o save no menu inicial. Testado: o save convertido carregou.

## 8. Como testar se deu certo

1. Carregue o save e abra o **menu de status**; ele abre normalmente.
2. **Mapa:** cursor num ícone liberado e **X** (teleporta). **Quadrado** no mapa alterna o servidor; **X** num lugar do outro lado.
3. **Digievoluções:** página "Choose digivolve" → direita, cima/baixo, **R1**.
4. Uma batalha: a XP vai para os 3 Digimon e cada forma usada sobe 1 nível de habilidade.

## 9. Problemas comuns

| Sintoma | Causa provável |
|---|---|
| O jogo trava no início | Resume/save state antigo ou imagem de outra região. Abra do zero. |
| Menu de status igual ao original | O `.ppf` não foi aplicado: nome diferente do `.bin`, ou resume antigo. |
| O script diz "unexpected bytes ... nothing written" | A imagem não é o dump esperado (outra região ou rip diferente). |
| Sem fast travel num lugar | O lugar ainda não foi visitado (só os que o mapa mostra). |
| Servidor não alterna | Só funciona no mapa do menu de status, com o patch de servidores aplicado. |

## 10. Limitações

- EDC/ECC dos setores alterados não são recalculados: serve para emulador, não para gravar em mídia real.
- Não há mods para outras regiões (Japão).
