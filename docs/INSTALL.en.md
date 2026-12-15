# Installation guide (English)

Mods for **Digimon World 3 (USA, `SLUS-01436`)** and **Digimon World 2003 (Europe, `SLES-03936`, the same game under another name)**, for the **DuckStation** emulator on Windows.
Versão em português: [INSTALL.pt-BR.md](INSTALL.pt-BR.md)

> No game data is in this repository. You need **your own disc**, obtained legally. The patches only read your image and write new files; the original is never modified.

## 1. What each mod does

| Mod | What it does | How to use it in game |
|---|---|---|
| **XP Share** | All 3 party Digimon get the full XP (x3, no splitting), and digivolutions get full DVEXP. | Automatic. |
| **No DVEXP penalty** | Removes the skill-XP penalty at high levels and for Super/Mega forms: each battle gives 1 skill level. | Automatic. |
| **Fast travel** | Travel straight from the status-menu map, only to places you already visited. | Status menu → map → cursor on an icon → **X**. |
| **Server switch** | On the map, switches between the two servers (Asuka/Amaterasu). | On the map press **Square**, then **X** on the destination. |
| **Digivolution swap** | Change equipped digivolutions without going to Pixiemon. | Digimon status → "Choose digivolve" page → **R1/L1**. |
| **Encounter cheat** | More random battles (2x/3x). | Enable in DuckStation (section 6). |
| **Save converter** | Converts a USA save into the European format. | Section 7. |

Test status: the **USA** version was tested in game (fast travel, servers, digivolution swap; the converted save). XP share and the penalty removal passed simulation but are not confirmed in a real battle. The **European** version passed all simulations but has **not been tested in game**. The encounter cheat was never verified.

## 2. Which method to use

| | **A. PPF (recommended)** | **B. Patched image** |
|---|---|---|
| Result | A small `.ppf` file next to the disc; DuckStation applies it on load. | A full new copy of the disc (650–690 MB). |
| Space | 3 KB to 100 KB | ~650 MB per variant |
| Needs Python | Only to create the `.ppf` | Yes |

A `.ppf` contains pieces of game code, so it is **not kept in the repository**. You create it with `tools/make_ppf.py` (section 4) or use one generated locally.

## 3. Preparation (once)

1. Install **Python 3.10 or newer** (https://www.python.org). Tick "Add python.exe to PATH".
2. Download this repository (Code → Download ZIP) and extract it, or `git clone` it.
3. Open PowerShell **inside the repository folder** (`dw3-tools`).
4. Have the game as a raw `.bin` + `.cue` (2352 bytes per sector, "MODE2/2352").
   - **USA:** the known MD5 of the original `.bin` is `20370072F9309828A33916B44AF059D4`. If yours differs, the patches refuse to write (they check the original bytes).
   - **European in `.ecm`:** decode it first:
     ```powershell
     python tools\unecm.py "Digimon World 2003 (E) [SLES-03936].bin.ecm" "Digimon World 2003 (E).bin"
     ```
     Also create a `.cue` with the same base name (template in section 5).
   - **`.chd`, `.iso` or `.img`:** convert to `.bin/.cue` first (for example with `chdman extractcd`).

## 4. Create the files

### 4.1 USA (SLUS-01436)

Everything at once (XP share x3 + full DVEXP + no penalties + fast travel + servers + digivolution swap):

```powershell
python patches\usa.py "Digimon World 3 (USA).bin" "Digimon World 3 (USA) [Completo].bin"
```

XP share only (x3 and full DVEXP; use `1` instead of `3` for normal XP):

```powershell
python patches\patch_xp_share.py "Digimon World 3 (USA).bin" "Digimon World 3 (USA) [XP Share].bin" 3
```

Individual mods, in the right order (each command reads the previous result):

```powershell
python patches\patch_xp_share.py "Digimon World 3 (USA).bin" step1.bin 3
python patches\patch_dvexp_penalty.py step1.bin step2.bin
python patches\patch_extend_status.py step2.bin step3.bin
python patches\patch_fast_travel.py step3.bin step4.bin
python patches\patch_evo_swap.py step4.bin "Digimon World 3 (USA) [Completo].bin"
```

For a smaller combination, skip the steps you do not want. Rule: **`patch_extend_status.py` goes before** fast travel and the digivolution swap, and is only needed when **both** are used together (or for the server switch). Alone, fast travel or the swap fit in the original space.

### 4.2 European (SLES-03936)

Everything at once:

```powershell
python patches\europe.py "Digimon World 2003 (E).bin" "Digimon World 2003 (E) [Completo].bin"
```

There are no separate European mods beyond that (the script applies all of them); for XP share only use the `[XP Share]` PPF (section 4.3) or:

```powershell
python -c "import sys; sys.path.insert(0,'patches'); import europe; europe.apply(); europe.xp_share('Digimon World 2003 (E).bin','Digimon World 2003 (E) [XP Share].bin')"
```

### 4.3 Create the PPF from the patched image

After creating the patched image (4.1 or 4.2):

```powershell
python tools\make_ppf.py make "Digimon World 3 (USA).bin" "Digimon World 3 (USA) [Completo].bin" "Digimon World 3 (USA) [Completo].ppf"
python tools\make_ppf.py check "Digimon World 3 (USA).bin" "Digimon World 3 (USA) [Completo].bin" "Digimon World 3 (USA) [Completo].ppf"
```

`check` applies the PPF to the original and compares it with the patched image; it must print `True`. You can then **delete the patched image** and keep only the `.ppf`.

Expected sizes: European 3 KB (complete) and 1 KB (XP); USA 100 KB (complete) and 1 KB (XP).

## 5. Install in DuckStation

### Method A: PPF

1. Keep the original disc (`.bin` + `.cue`) in a folder, e.g. `C:\ISOS\Digimon World 3\`.
2. Copy the `.ppf` **into the same folder with exactly the same name as the `.bin`**, changing only the extension:
   ```
   Digimon World 3 (USA).bin
   Digimon World 3 (USA).cue
   Digimon World 3 (USA).ppf     <- the patch, same name
   ```
   If you have several PPFs, only one can carry the disc's name; keep the others under different names and rename the one you want.
3. Start the game from DuckStation as usual (`.cue` or `.bin`). It applies the `.ppf` on load; there is no button.
4. To go back to the original game, rename or remove the `.ppf`.

> **Important:** what I know about DuckStation comes from reading its source: it supports PPF1/2/3 and applies patches by raw file offset. I have **not tested** the automatic `.ppf` loading on your DuckStation. If the game starts without the mods (for example a status menu without fast travel), use Method B.
>
> The PPF must be applied to the **same `.bin`** it was created from. A different dump (other region, other rip) will not have the right bytes at those places and may crash.

### Method B: patched image

1. Put the patched image (`[Completo].bin`) in a folder and create a `.cue` next to it with the **same name**:
   ```
   FILE "Digimon World 3 (USA) [Completo].bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```
2. In DuckStation: **System → Start File** and pick the `.cue`. To list it, use **Settings → Game List → Add Search Directory**.

## 6. Random-encounter cheat (optional)

1. Copy `cheats\SLUS-01436.cht` (USA) or `cheats\SLES-03936.cht` (Europe) to `%LOCALAPPDATA%\DuckStation\cheats\`. Create the `cheats` folder if missing.
2. With the game running, open DuckStation's cheat list (the **Cheats** menu, or right-click the game in the list → Properties → Cheats; the exact name varies by version) and tick "More Random Battles 2x" or "3x". Enable only one.
3. The USA code was never confirmed in game; the European one is derived and also untested.

## 7. Saves

- The mods **do not change the save format**. Use your normal memory card.
- **Do not use "Resume" or old save states** the first time: they keep the old code in RAM (without the mods). Start the disc from scratch and load the save from the in-game memory card menu.
- Converting a USA save → European (the European game uses a slightly different format):
  1. Back up both cards in `%LOCALAPPDATA%\DuckStation\memcards\`.
  2. Create the new card:
     ```powershell
     python tools\convert_save.py "Digimon World 3 (USA)_1.mcd" "converted.mcd" --name eur
     ```
     (Conversion is USA → European only. `--name usa` merely keeps the USA file name inside the card; the default is the European name.)
  3. Close DuckStation and copy `converted.mcd` over the European game's card (`Digimon World 2003 (Europe) (En,Fr,De,Es,It)_1.mcd`), **after backing it up**.
  4. Start the European game and load the save from the title screen. Tested: the converted save loaded.

## 8. How to check it worked

1. Load the save and open the **status menu**; it opens normally.
2. **Map:** cursor on an unlocked icon and **X** (teleports). **Square** on the map switches server; **X** on a place on the other side.
3. **Digivolutions:** "Choose digivolve" page → right, up/down, **R1**.
4. One battle: XP goes to all 3 Digimon and each form used gains 1 skill level.

## 9. Common problems

| Symptom | Likely cause |
|---|---|
| Game freezes at start | Old Resume/save state or an image from another region. Start from scratch. |
| Status menu looks original | The `.ppf` was not applied: name differs from the `.bin`, or an old resume state. |
| Script says "unexpected bytes ... nothing written" | The image is not the expected dump (other region or a different rip). |
| No fast travel to a place | You have not visited it yet (only places the map shows). |
| Server does not switch | Only works on the status-menu map, with the server patch applied. |

## 10. Limitations

- EDC/ECC of changed sectors is not recalculated: fine for emulators, not for burning to real media.
- No mods for other regions (Japan).
