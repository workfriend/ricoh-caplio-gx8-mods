# Sea&Sea DX-8000G → Ricoh swap, and a Caplio GX8 snap-distance mod

This repo holds **two separate, independent fixes** for the same camera family:

| | **Part 1: Sea&Sea → Ricoh swap** | **Part 2: GX8 snap-distance mod** |
|---|---|---|
| What it does | Makes a Sea&Sea DX-8000G identify itself as a Ricoh Caplio GX8 (EXIF, file and folder names) | Adds 1 m, 1.5 m, 2 m, 2.5 m and 5 m snap distances to the FOCUS menu, replacing Ricoh's fixed 2.5 m |
| For | Sea&Sea DX-8000G only | Any Caplio GX8 on firmware 1.12, including a DX-8000G (with or without Part 1) |
| What it changes | One flag in the camera's settings memory | The main firmware (a patched Ricoh GX8 1.12) |
| Firmware modified? | **No.** Uses Ricoh's own update-file format; the firmware stays stock | **Yes** |
| Needs the other part? | No | No |
| Undo | `part1-undo-to-seasea` (or restore your backup) | `part2-undo-stock-firmware` (Ricoh's stock 1.12) |
| Tested on hardware | Yes (DX-8000G) | Yes (DX-8000G, after Part 1) |

## Just want to use it?

Download **`dx8000g-gx8-v1.1.zip`** from [Releases](../../releases). It contains `gx8tool.py` (Python 3 only,
nothing to install) and `QUICKSTART.txt`.

**Dependency (not included):** Ricoh's Caplio GX8 firmware updater 1.12, `gx8-112.exe`. It is Ricoh's software, so
you supply your own copy; the tool only points to it and checks it
(sha256 `d53ed193ddde9213a6a477bd5b821a175620aee79f101a667075d28c2b0c9bd2`, 1,247,504 bytes) and refuses
anything else. Every card file is built from it on your machine.

`python3 gx8tool.py` shows a menu, writes the chosen step's file to your SD card, removes old update files and
checks the copy. `python3 gx8tool.py --all SD-CARD-FILES` makes all the files to copy yourself.

> **Use at your own risk.** Both parts write to the camera's flash. Use a full battery, and never power off or open
> the battery door while the camera says REWRITING PROGRAM. Only use these files on a DX-8000G or Caplio GX8
> (model code JC8).

---

## Part 1: Sea&Sea DX-8000G → Ricoh Caplio GX8 swap

The Sea&Sea DX-8000G is an underwater camera built by Ricoh, an OEM Caplio GX8. Inside it runs Ricoh's GX8 firmware
1.12 byte for byte. Sea&Sea's only change is one flag in the camera's settings memory that switches on Ricoh's
built-in generic OEM profile. Photos then carry placeholder EXIF (`DSC_Maker` / `DSC` / `(C) by DSC User`) that no
photo software recognises as a GX8, and files are named `M0010436.JPG` in `DSC01` folders. That was annoying, and
because the camera is a GX8 it can be fixed with Ricoh's own update tooling.

**What changes.** One small adjust file, in the same "type-5" format Ricoh's GX8 updater uses, sets that flag back to
Ricoh. Nothing else changes: the firmware stays stock, so Ricoh's GX8 1.12 firmware update applies to the camera as
normal.

EXIF before and after, from real files off this camera (exiftool names):

| Field | Sea&Sea DX-8000G (stock) | After the swap |
|---|---|---|
| Make | `DSC_Maker` | `RICOH` |
| Model | `DSC` | `Caplio GX8` |
| Copyright | `(C) by DSC User` | `(C) by Caplio GX8 User` |
| MakerNote | header `Dnote`, shown as `MakerNoteUnknown` | header `Ricoh`, parsed as Ricoh (`MakerNoteType: Rdc`) |
| MakerNote 0x0002 | `Rev0112` (unparsed) | `FirmwareVersion: 1.12` (`Rev0112`) |
| MakerNote 0x2001 | `[Maker Camera Info]` | `[Ricoh Camera Info]` |
| PrintIMVersion | `0250` | `0300` |
| Software tag | none | none |
| File name prefix | `M` (e.g. `M0010436.JPG`) | `R` (e.g. `R0010440.JPG`) |
| Folder | `DCIM/1xxDSC01` | `DCIM/1xxRICOH` |
| Card label after in-camera format | `DSCDRIVE` | `RICOHDCX` (from the firmware's profile strings) |

Lens, exposure, ISO and everything else in the EXIF are identical either way. Only the identity changes.

**Files** (built into `card/out/` by `card/make_card.py`, procedure in [`card/README.md`](card/README.md)):

| Folder | Writes? | What it does |
|---|---|---|
| `part1-1-backup` | no | Saves the settings/calibration block to `ADJROM.DAT` on the card. Keep it. |
| `part1-2-to-ricoh` | settings block | The swap: branding flag → Ricoh |
| `part1-undo-to-seasea` | settings block | Branding flag back to Sea&Sea / generic |
| `part1-restore-backup` | settings block | Writes your `ADJROM.DAT` back |

**How it works.** The camera keeps an 8 KB settings/calibration block in flash, copied to RAM at boot. Halfword
`+0xAC` in it selects the branding profile at startup (identity setup at `0x89d6c`):

- `0` = Ricoh (`RICOH`, `Caplio GX8`, `RICOHDCX`, `[Ricoh Camera Info]`)
- `1` = Ricoh's hard-coded generic OEM profile (`DSC_Maker`, `DSC`, `DSCDRIVE`, `DSC01`, `[Maker Camera Info]`,
  MakerNote `Dnote`)
- anything else = custom OEM strings from the same block

The DX-8000G ships with `1`. These generic strings are in every GX8, 500G and GRD firmware; they aren't Sea&Sea code.
The type-5 file drives the camera's adjust engine with text commands: `X12C0 X12C0 UEEF1 V00AC W0000 UEE00` reads
the block, sets `+0xAC` to 0 and commits it with Ricoh's own write-and-verify routine. Checked against a backup, only
the flag and the block's checksum change.

---

## Part 2: Caplio GX8 snap-distance mod

The GX8's SNAP focus mode always focuses at 2.5 m. This firmware mod replaces that single SNAP entry with a choice of
distances in the FOCUS menu, so you pick the snap distance in camera:

| Mode | FOCUS menu (stock → modded) |
|---|---|
| Normal still (green camera) | AF, MF, SNAP, ∞ → AF, MF, **1M, 1.5M, 2M, 2.5M, 5M**, ∞ |
| A/M | AF, MF, SNAP, ∞ → AF, MF, **1M, 1.5M, 2M, 2.5M, 5M**, ∞ |
| Scene modes (Portrait, Sport, Nightscape, High Sensitivity) | AF, SNAP, ∞ → AF, **1M, 1.5M, 2M, 2.5M, 5M**, ∞ (scenes have no MF on stock either) |
| Landscape, Text, Movie | unchanged (Landscape is fixed at ∞, Text has no FOCUS) |

| Green still mode | A/M | Scene modes |
|---|---|---|
| ![FOCUS menu, still mode](docs/mockup/focus_normal.gif) | ![FOCUS menu, A/M](docs/mockup/focus_am.gif) | ![FOCUS menu, scene](docs/mockup/focus_scene.gif) |

*Mockups rendered from the firmware's own draw calls: the modded GX8 menu code runs in an emulator and every
rectangle and string it places is drawn at its real position (`docs/mockup/`). Colours, font, frame line and the
bottom help bar are approximations of the real LCD.*

- The list scrolls like the stock picture-quality list.
- The chosen distance resets to 2.5 m at power-on (it lives in RAM).
- The ADJ button's quick focus pop-up keeps its 4 stock entries; its SNAP uses the last distance you chose.
- It does not depend on Part 1. On a DX-8000G without Part 1 the photos simply keep the Sea&Sea EXIF.

Tested on a DX-8000G: 1 m and 5 m shots show the focus moving (near detail sharper at 1 m, background sharper at 5 m).
Not yet tried on a Ricoh-branded GX8, which runs the same 1.12 firmware.

**Files:**

| Folder | Writes? | What it does |
|---|---|---|
| `part2-fw-snapmenu-A` | main firmware | The mod: AF MF 1M 1.5M 2M 2.5M 5M ∞ |
| `part2-fw-snapmenu-B` | main firmware | Alternative order: AF MF SNAP ∞ 1M 1.5M 2M 5M (emulated, not flashed) |
| `part2-undo-stock-firmware` | main firmware | Ricoh's unmodified GX8 1.12 |
| `part2-extra-fixed-snap-*` | settings block | No firmware mod: permanently changes the one stock SNAP distance (1, 1.5, 2, 5 m; `2.5m-stock` undoes it) |

Variant A built from Ricoh's 1.12 has sha256 `4be334fb3082673f75b0d93436d0180d7df63db828b20cbac631b6910a84cc7c`,
the build tested on the camera.

**How it works.** SNAP focus reads a distance word from the settings block (`+0x892`, inverse distance × 1024;
410 = 2.5 m) and converts it to a lens position for each zoom step. The mod extends the FOCUS lists. When you pick a
distance it sets focus mode SNAP and writes the matching word into the RAM copy of the block, so the stock snap code
does the rest. The words are scaled from the camera's own calibration (`inf + (snap − inf) × 2.5 / d`).

Free space comes from factory-only code that nothing in normal use calls: two SDRAM-dump helpers and the handler for
the adjust engine's `F` command (Ricoh's own update files only use `U`, `V`, `W`, `X`).

The first version froze the camera. The GUI's drop-down code hardcodes a layout per menu item, and FOCUS's layout was
"4 entries, no scrolling". With 8 entries it drew the saved-value marker below the 240-line screen buffer, and the
fill routine doesn't clip, so it overwrote memory. The current version sends FOCUS through the same scrolling layout
the 7-entry picture-quality list uses. The emulator tests reproduce the old overflow and check that every saved value
and cursor combination now stays on screen.

---

## Build (both parts)

No Ricoh files, camera dumps or built firmware are committed. Everything is generated from Ricoh's GX8 1.12 updater,
a dependency you supply in `firmware/` (see [`firmware/README.md`](firmware/README.md) for the hashes).

Needs Python 3, `lha` (to unpack Ricoh's updater) and the GNU ARM toolchain (`arm-none-eabi-as/ld/objcopy/objdump`).
The tests need `unicorn`, the mockups need Pillow.

```sh
cd firmware && lha xw=gx8-112_extracted gx8-112.exe && cd ..
python3 tools/build_type5.py selftest     # rebuilds Ricoh's lrflect7 byte-identically   (Part 1 files)
python3 snapmenu/build.py selftest        # rebuilds Ricoh's lrflect3 byte-identically   (Part 2)
python3 snapmenu/build.py A               # Part 2 firmware, variant A
python3 snapmenu/emu_test.py A            # Part 2: every menu, every entry: saved mode/distance + reopen
python3 snapmenu/emu_dropdown.py          # Part 2: drop-down drawing scrolls and stays on screen
python3 card/make_card.py                 # -> card/out/part1-* and part2-*
python3 release/make_release.py v1.1      # -> dist/dx8000g-gx8-v1.1.zip (tool + quick start)
```

Then follow [`card/README.md`](card/README.md).

## What's in here

| Path | Part | What |
|---|---|---|
| `tools/build_type5.py` | 1 | Builds and checks type-5 adjust files (`LRFLECT7`) |
| `tools/check_adjrom.py` | 1 | Checks a settings backup (`ADJROM.DAT`) before writing anything |
| `snapmenu/build.py` | 2 | Builds the snap-distance firmware from Ricoh's 1.12 |
| `snapmenu/emu_test.py`, `emu_dropdown.py` | 2 | Unicorn emulator tests of the modded menu code |
| `docs/mockup/` | 2 | Menu mockup GIFs and their renderer |
| `card/make_card.py`, `card/README.md` | both | Builds every card file; camera procedure |
| `release/` | both | End-user tool `gx8tool.py`, quick start, release builder |
| `firmware/` | both | Where you put Ricoh's GX8 1.12 updater (dependency, not included; hashes listed) |
| `tools/re/` | both | Small reverse-engineering helpers |
| `docs/RESEARCH.md` | both | The full reverse-engineering notebook, including dead ends |
