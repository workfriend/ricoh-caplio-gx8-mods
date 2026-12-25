# Camera procedure

`release/gx8tool.py` writes these files to the card for you. To copy them yourself, build them with
`python3 card/make_card.py` (see [`docs/DETAILS.md`](../docs/DETAILS.md)). Each folder in `card/out/` holds exactly
one update file.

## Applying one file

1. Charge the battery fully.
2. Format the SD card in the camera, then copy **one** `LRFLECT7` or `LRFLECT3` to the card root. No other
   `LRFLECT*` files and no `SCRIPT.JC8` on the card. (On macOS, `cp -X` avoids `._` files; `dot_clean -m` removes them.)
3. Turn the mode dial to **SETUP**, hold **UP** and the **Telephoto (T, zoom-in)** button, and power on.
4. Confirm the prompt. Don't touch the camera while it says REWRITING PROGRAM. It powers off by itself when done.
5. Remove the file from the card afterwards.

## Snap mod (any Caplio GX8 on 1.12)

| Folder | Writes? | What it does |
|---|---|---|
| `snapmod-install` | main firmware | FOCUS: AF MF 1M 1.5M 2M 2.5M 5M ∞ in still, A/M and scene modes |
| `snapmod-uninstall` | main firmware | Ricoh's unmodified GX8 1.12 (exactly what the DX-8000G ships with) |

Test after installing: MENU → FOCUS should scroll with arrows; pick 5M, reopen FOCUS, shoot; power off and check
the lens retracts.

## Ricoh ID (Sea&Sea DX-8000G only, no firmware change)

| Step | Folder | Writes? | What it does |
|---|---|---|---|
| 1 | `ricoh-id-1-backup` | no | Saves the settings/calibration block to `ADJROM.DAT` on the card. Copy it somewhere safe and run `python3 release/gx8tool.py --check ADJROM.DAT`: it must say OK. Don't continue otherwise. |
| 2 | `ricoh-id-2-swap` | settings block | Branding flag → Ricoh. New photos say RICOH / Caplio GX8, files start with `R`. |
| undo | `ricoh-id-undo` | settings block | Branding flag back to Sea&Sea / generic |
| undo | `ricoh-id-restore-backup` | settings block | Writes `ADJROM.DAT` (must be on the card) back to flash |

## Extras

| Folder | What it does |
|---|---|
| `extra-snapmod-alt-order` | Snap mod with the list AF MF SNAP ∞ 1M 1.5M 2M 5M (emulated, not flashed) |
| `extra-fixed-snap-1m` … `-5m` | Without the firmware mod: permanently changes the one stock SNAP distance (no menu). `extra-fixed-snap-2.5m-stock` undoes it. The values assume the stock calibration (snap 410, ∞ 0); `tools/check_adjrom.py` prints the right values if yours differ. |
| `extra-dump-flash` | Read-only dump of the firmware partition to `FPROM.DAT` (research) |

Adjust-engine lines per file are printed by `make_card.py` (`X12C0 X12C0` header, `UEEF1` reload, `Vaddr Wvalue`
edit, `UEE00` commit; `UEE52` backup, `UEE53` restore, `UEE5C` flash dump).
