# Installation guide (English)

Mods for **Digimon World 3 (USA, `SLUS-01436`)** and **Digimon World 2003 (Europe, `SLES-03936`, the same game under another name)**, for the **DuckStation** emulator on Windows.
Versão em português: [INSTALL.pt-BR.md](INSTALL.pt-BR.md)

> No game data is in this repository. You need **your own disc**, obtained legally. The tools only read your image and write new files; the original is never modified.

## 1. The mods

Each mod has its own PPF.

| Mod (PPF folder) | What it does | How to use it in game | USA | EU |
|---|---|---|---|---|
| **XP Share** | All 3 party Digimon get the full XP (x3, no splitting), and digivolutions get full DVEXP. | Automatic. | yes | yes |
| **No DVEXP Penalty** | Removes the skill-XP penalty at high levels and for Super/Mega forms: each battle gives 1 skill level. | Automatic. | yes | yes |
| **Fast Travel** | Travel from the status-menu map, only to places already visited. | Status → map → cursor on an icon → **X**. | yes | (*) |
| **Fast Travel + Servers** | Same, and **Square** on the map switches between the Asuka/Amaterasu servers. | On the map press **Square**, then **X** on the destination. | yes | yes |
| **Evo Swap** | Change equipped digivolutions without going to Pixiemon. | Digimon status → "Choose digivolve" → **R1/L1**. | yes | yes |

| **Gym NPCs** | An inn NPC (Gatomon) and a save NPC (Guardromon) in the North Sector Legendary Gym, on Asuka and Amaterasu. Not tested in game yet. | Talk to the NPC, near the entrance. | no | yes |
| **Gym Training** | In the Legendary Gym, training never fails and always gives the highest gain, lowering no stat. Other gyms are unchanged. Not tested in game yet. | Train as usual in the Legendary Gym. | no | yes |
| **All Mods** | All the mods above in a single PPF (XP Share, No DVEXP Penalty, Fast Travel + Servers, Evo Swap). | Same as each one. | yes | yes |

(*) The European version only has fast travel with servers.

Extras: random-encounter cheat (section 6) and a USA → European save converter (section 7).

**Only one PPF at a time.** DuckStation loads a single `.ppf` per disc. To get every mod, use the **All Mods** PPF. For a partial combination (say, just 2 mods), use a patched image (section 5).

Test status: the **USA** version was tested in game (fast travel, servers, digivolution swap; converted save). XP share and the penalty removal passed simulation, with no real-battle confirmation. The **European** version passed all simulations but is **not tested in game**. The encounter cheat was never verified. Automatic `.ppf` loading in DuckStation has not been tested either.

## 2. Preparation (once)

1. Install **Python 3.10 or newer** (https://www.python.org). Tick "Add python.exe to PATH".
2. Download this repository (Code → Download ZIP) and extract it, or `git clone` it.
3. Open PowerShell **inside the repository folder** (`dw3-tools`).
4. Have the game as raw `.bin` + `.cue` (2352 bytes per sector, "MODE2/2352").
   - **USA:** the known MD5 of the original `.bin` is `20370072F9309828A33916B44AF059D4`. With another dump the patches refuse to write (they check the original bytes).
   - **European in `.ecm`:** decode it first:
     ```powershell
     python tools\unecm.py "Digimon World 2003 (E) [SLES-03936].bin.ecm" "Digimon World 2003 (E).bin"
     ```
     Also create a `.cue` with the same name (template in section 5).
   - **`.chd`, `.iso`, `.img`:** convert to `.bin/.cue` first (for example with `chdman extractcd`).

## 3. Create the PPFs (one per mod)

One command creates the PPFs for all mods and checks each one (original + PPF must equal the patched image):

```powershell
python tools\build_ppfs.py usa "Digimon World 3 (USA).bin" "PPF"
python tools\build_ppfs.py eu  "Digimon World 2003 (E).bin" "PPF"
```

Result, one folder per mod, with the file already named correctly (same as the `.bin`):

```
PPF\XP Share\Digimon World 3 (USA).ppf
PPF\No DVEXP Penalty\Digimon World 3 (USA).ppf
PPF\Fast Travel\Digimon World 3 (USA).ppf
PPF\Fast Travel + Servers\Digimon World 3 (USA).ppf
PPF\Evo Swap\Digimon World 3 (USA).ppf
PPF\All Mods\Digimon World 3 (USA).ppf
```

To build just one (for example All Mods), add its name at the end: `python tools\build_ppfs.py usa "Digimon World 3 (USA).bin" "PPF" "All Mods"`.

Sizes: about 1 to 2 KB each. The exceptions are **Fast Travel + Servers and All Mods on USA (~100 KB)** (European All Mods is 2.8 KB), because the status screen has to be moved elsewhere on the disc. The script makes a temporary ~650 MB copy next to the original and deletes it when done.

`.ppf` files contain pieces of game code, so they are **not kept in the repository**: everyone creates their own.

## 4. Install in DuckStation with a PPF (Method A)

1. Keep the original disc (`.bin` + `.cue`) in a folder, e.g. `C:\ISOS\Digimon World 3\`.
2. Copy **one** `.ppf` (the mod you want) into that folder, named like the `.bin`:
   ```
   Digimon World 3 (USA).bin
   Digimon World 3 (USA).cue
   Digimon World 3 (USA).ppf     <- from the chosen mod
   ```
3. Start the game normally (via the `.cue`). DuckStation applies the `.ppf` on load; there is no button.
4. To switch mods, replace the `.ppf`. For the original game, remove it.

> **Important:** from DuckStation's source, it supports PPF1/2/3 and applies patches by raw file offset. I did not confirm the file-name rule nor test it on your DuckStation. If the game starts without the mod, use Method B.
>
> A PPF is only valid for the **same `.bin`** it was created from. Another dump (other region or rip) lacks the right bytes at those places and may crash; DuckStation does not check this.

## 5. Alternative: patched image (Method B)

Use it to **combine mods**. Each command reads the previous result; skip the ones you do not want.

**USA** (order matters; `patch_extend_status.py` is only needed to combine fast travel with the digivolution swap, or to get the servers):

```powershell
python patches\patch_xp_share.py "Digimon World 3 (USA).bin" step1.bin 3
python patches\patch_dvexp_penalty.py step1.bin step2.bin
python patches\patch_extend_status.py step2.bin step3.bin
python patches\patch_fast_travel.py step3.bin step4.bin
python patches\patch_evo_swap.py step4.bin "Digimon World 3 (USA) [Mods].bin"
```

(In `patch_xp_share.py`, use `1` instead of `3` for normal XP.)

**European:** the scripts need the European addresses, so run them through Python (all four in order, or just the ones you want):

```powershell
python -c "import sys; sys.path.insert(0,'patches'); sys.path.insert(0,'tools'); import europe as e; e.apply(); e.xp_share('Digimon World 2003 (E).bin','p1.bin'); sys.argv=['x','p1.bin','p2.bin']; e.DV.main(); sys.argv=['x','p2.bin','p3.bin']; e.FT.main(); sys.argv=['x','p3.bin','Digimon World 2003 (E) [Mods].bin']; e.EV.main()"
```

Then create the `.cue` with the **same name** as the new `.bin`:

```
FILE "Digimon World 3 (USA) [Mods].bin" BINARY
  TRACK 01 MODE2/2352
    INDEX 01 00:00:00
```

In DuckStation: **System → Start File** and pick the `.cue`. To list the game, use **Settings → Game List → Add Search Directory**. Delete the `stepN.bin`/`pN.bin` files afterwards.

## 6. Random-encounter cheat (optional)

1. Copy `cheats\SLUS-01436.cht` (USA) or `cheats\SLES-03936.cht` (Europe) to `%LOCALAPPDATA%\DuckStation\cheats\` (create the folder if missing).
2. With the game running, open DuckStation's cheat list (the **Cheats** menu, or right-click the game → Properties → Cheats; the name varies by version) and tick "More Random Battles 2x" or "3x". Only one.
3. The USA code was never confirmed in game; the European one is derived and untested.

## 7. Saves

- The mods **do not change the save format**. Use your normal memory card.
- **Do not use "Resume" or old save states** the first time: they keep the old code in RAM. Start the disc from scratch and load the save from the in-game card menu.
- Converting a USA save → European:
  1. Back up both cards in `%LOCALAPPDATA%\DuckStation\memcards\`.
  2. Create the new card:
     ```powershell
     python tools\convert_save.py "Digimon World 3 (USA)_1.mcd" "converted.mcd" --name eur
     ```
     (USA → European only. `--name usa` just keeps the USA file name inside the card.)
  3. Close DuckStation and copy `converted.mcd` over the European game's card (`Digimon World 2003 (Europe) (En,Fr,De,Es,It)_1.mcd`), **after backing it up**.
  4. Start the European game and load the save from the title screen. Tested: it loaded.

## 8. How to test

1. Load the save and open the **status menu**; it opens normally.
2. **Fast travel:** cursor on an unlocked icon and **X**. With Servers, **Square** switches server.
3. **Evo Swap:** "Choose digivolve" page → right, up/down, **R1**.
4. **XP Share / DVEXP:** one battle: XP to all 3 Digimon and 1 skill level per form used.

## 9. Common problems

| Symptom | Likely cause |
|---|---|
| Freezes at start | Old Resume/save state or an image from another region. Start from scratch. |
| Status menu looks original | The `.ppf` was not applied: name differs from the `.bin`, or an old resume state. |
| Script says "unexpected bytes ... nothing written" | The image is not the expected dump. |
| No fast travel to a place | Not visited yet (only places the map shows). |
| Server does not switch | Use the "Fast Travel + Servers" PPF. |
| I want two mods at once | A PPF loads alone; use a patched image (section 5). |

## 10. Limitations

- EDC/ECC of changed sectors is not recalculated: fine for emulators, not for real media.
- No mods for other regions (Japan).
