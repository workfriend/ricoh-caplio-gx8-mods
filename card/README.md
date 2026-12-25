# Camera procedure

Build the files first (`python3 card/make_card.py`, see the main README). Each folder in `card/out/` holds exactly
one update file.

## Applying one file

1. Charge the battery fully.
2. Format the SD card in the camera, then copy **one** `LRFLECT7` or `LRFLECT3` to the card root. No other
   `LRFLECT*` files and no `SCRIPT.JC8` on the card. (On macOS, `cp -X` avoids `._` files; `dot_clean -m` removes them.)
3. Turn the mode dial to **SETUP**, hold **UP + T** (zoom tele), and power on.
4. Confirm the prompt. Don't touch the camera while it says REWRITING PROGRAM. It powers off by itself when done.
5. Remove the file from the card afterwards.

## Steps

| Step | Folder | Writes? | What it does |
|---|---|---|---|
| 1 | `1-backup` | no | Saves the settings/calibration block to `ADJROM.DAT` on the card. Copy it somewhere safe and run `python3 tools/check_adjrom.py ADJROM.DAT`: it must say OK (8192 bytes, first byte 0xAA or 0x55). Don't continue otherwise. |
| 2 | `2-to-ricoh` | settings block | Branding selector → Ricoh. New photos say RICOH / Caplio GX8. |
| 3 | `3-fw-snapmenu-A` | main firmware | Optional: snap distances in the FOCUS menu (normal, A/M and scene modes). |

Test after step 3: MENU → FOCUS should scroll with arrows; pick 5M, reopen FOCUS, shoot; power off and check the
lens retracts.

## Way back

| Folder | What it does |
|---|---|
| `fw-stock-1.12` | Ricoh's unmodified GX8 1.12 firmware, exactly what the DX-8000G ships with |
| `undo-to-dsc` | Branding selector back to the Sea&Sea / generic DSC identity |
| `restore-backup` | Writes `ADJROM.DAT` (must be on the card) back to flash |

## Extras

| Folder | What it does |
|---|---|
| `fw-snapmenu-B` | Alternative list: AF MF SNAP ∞ 1M 1.5M 2M 5M (emulated, not flashed) |
| `extra-snap-1m` … `extra-snap-5m` | Without the firmware patch: permanently changes the stock SNAP distance (one value, no menu). `extra-snap-2.5m-stock` undoes it. The values assume the stock calibration (snap 410, ∞ 0); `check_adjrom.py` prints the right values if yours differ. |
| `extra-dump-flash` | Read-only dump of the firmware partition to `FPROM.DAT` (research) |

Adjust-engine lines per file are printed by `make_card.py` (`X12C0 X12C0` header, `UEEF1` reload, `Vaddr Wvalue`
edit, `UEE00` commit; `UEE52` backup, `UEE53` restore, `UEE5C` flash dump).
