# Camera procedure

Build the files first (`python3 card/make_card.py`, see the main README). Each folder in `card/out/` holds exactly
one update file. **Part 1** (Sea&Sea → Ricoh swap) and **Part 2** (GX8 snap-distance mod) are independent: do either
one, or both in any order.

## Applying one file

1. Charge the battery fully.
2. Format the SD card in the camera, then copy **one** `LRFLECT7` or `LRFLECT3` to the card root. No other
   `LRFLECT*` files and no `SCRIPT.JC8` on the card. (On macOS, `cp -X` avoids `._` files; `dot_clean -m` removes them.)
3. Turn the mode dial to **SETUP**, hold **UP + T** (zoom tele), and power on.
4. Confirm the prompt. Don't touch the camera while it says REWRITING PROGRAM. It powers off by itself when done.
5. Remove the file from the card afterwards.

## Part 1: Sea&Sea → Ricoh swap (DX-8000G only, no firmware change)

| Step | Folder | Writes? | What it does |
|---|---|---|---|
| 1 | `part1-1-backup` | no | Saves the settings/calibration block to `ADJROM.DAT` on the card. Copy it somewhere safe and run `python3 tools/check_adjrom.py ADJROM.DAT`: it must say OK (8192 bytes, first byte 0xAA or 0x55). Don't continue otherwise. |
| 2 | `part1-2-to-ricoh` | settings block | Branding flag → Ricoh. New photos say RICOH / Caplio GX8, files start with `R`. |

Undo: `part1-undo-to-seasea` (flag back to Sea&Sea), or `part1-restore-backup` with your `ADJROM.DAT` on the card.

## Part 2: GX8 snap-distance mod (any Caplio GX8 on 1.12, firmware change)

Making a settings backup first (`part1-1-backup`, read only) is still a good idea.

| Step | Folder | Writes? | What it does |
|---|---|---|---|
| 1 | `part2-fw-snapmenu-A` | main firmware | FOCUS: AF MF 1M 1.5M 2M 2.5M 5M ∞ in normal, A/M and scene modes |

Test: MENU → FOCUS should scroll with arrows; pick 5M, reopen FOCUS, shoot; power off and check the lens retracts.

Undo: `part2-undo-stock-firmware` (Ricoh's unmodified GX8 1.12, exactly what the DX-8000G ships with).

Extras:

| Folder | What it does |
|---|---|
| `part2-fw-snapmenu-B` | Alternative list: AF MF SNAP ∞ 1M 1.5M 2M 5M (emulated, not flashed) |
| `part2-extra-fixed-snap-1m` … `-5m` | Without the firmware mod: permanently changes the one stock SNAP distance (no menu). `part2-extra-fixed-snap-2.5m-stock` undoes it. The values assume the stock calibration (snap 410, ∞ 0); `check_adjrom.py` prints the right values if yours differ. |

## Research only

| Folder | What it does |
|---|---|
| `extra-dump-flash` | Read-only dump of the firmware partition to `FPROM.DAT` |

Adjust-engine lines per file are printed by `make_card.py` (`X12C0 X12C0` header, `UEEF1` reload, `Vaddr Wvalue`
edit, `UEE00` commit; `UEE52` backup, `UEE53` restore, `UEE5C` flash dump).
