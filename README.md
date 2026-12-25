# Sea&Sea DX-8000G → Ricoh Caplio GX8

The Sea&Sea DX-8000G is an underwater camera built by Ricoh: it is a Caplio GX8 inside, running Ricoh's GX8
firmware 1.12 byte for byte. Sea&Sea's only change is one flag in the camera's settings memory that switches on
Ricoh's built-in generic OEM profile. Photos then carry placeholder EXIF (`DSC_Maker` / `DSC` /
`(C) by DSC User`) that no photo software recognises as a GX8, and files are named `M0010436.JPG` in `DSC01` folders instead of Ricoh's `R…` in `RICOH` folders. That was
annoying, and it turned out to be fixable with Ricoh's own update tooling.

This repo has two parts:

1. **Ricoh identity.** One small adjust file, in the same format as Ricoh's own GX8 updater, flips that flag. The
   firmware is not touched, and Ricoh's GX8 1.12 firmware update applies to the camera as normal. EXIF before and
   after, from real files off this camera (exiftool names):

   | Field | Sea&Sea DX-8000G (stock) | After `2-to-ricoh` |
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

2. **Snap distances (optional firmware patch).** The GX8's SNAP focus mode is fixed at 2.5 m. The patch adds
   1 m, 1.5 m, 2 m, 2.5 m and 5 m to the FOCUS menu, so you choose the snap distance in camera:

   | Mode | FOCUS menu |
   |---|---|
   | Normal still (green camera) | AF, MF, 1M, 1.5M, 2M, 2.5M, 5M, ∞ |
   | A/M | AF, MF, 1M, 1.5M, 2M, 2.5M, 5M, ∞ |
   | Scene modes (Portrait, Sport, Nightscape, High Sensitivity) | AF, 1M, 1.5M, 2M, 2.5M, 5M, ∞ (stock has no MF in scenes) |
   | Landscape, Text, Movie | unchanged (Landscape is fixed at ∞, Text has no FOCUS) |

   | Green still mode | A/M | Scene modes |
   |---|---|---|
   | ![FOCUS menu, still mode](docs/mockup/focus_normal.gif) | ![FOCUS menu, A/M](docs/mockup/focus_am.gif) | ![FOCUS menu, scene](docs/mockup/focus_scene.gif) |

   *Mockups rendered from the firmware's own draw calls: the patched GX8 menu code runs in an emulator and every
   rectangle and string it places is drawn at its real position (`docs/mockup/`). Colours, font, frame line and the
   bottom help bar are approximations of the real LCD.*

   The list scrolls like the stock picture-quality list. The chosen distance resets to 2.5 m at power-on (it lives
   in RAM). The ADJ button's quick focus pop-up keeps its 4 stock entries; its SNAP uses the last distance you chose.

Both have been run on a real DX-8000G. The identity switch was confirmed by the EXIF of new photos (table above), and the snap
distances by comparing 1 m and 5 m shots (near detail sharper at 1 m, background sharper at 5 m).

> **Use at your own risk.** This writes to the camera's settings flash and main firmware. Use a full battery, and
> never power off or open the battery door while the camera says REWRITING PROGRAM. Only use these files on a
> DX-8000G or Caplio GX8 (model code JC8). A way back for every step is included.

## What's in here

| Path | What |
|---|---|
| `firmware/` | Put Ricoh's GX8 1.12 updater here (not included, see `firmware/README.md`) |
| `card/make_card.py` | Builds every card file into `card/out/` |
| `card/README.md` | Step-by-step camera procedure |
| `snapmenu/build.py` | Builds the snap-distance firmware from Ricoh's 1.12 (variant A or B) |
| `snapmenu/emu_test.py`, `emu_dropdown.py` | Unicorn emulator tests of the patched menu code |
| `docs/mockup/` | Menu mockup GIFs and the renderer that makes them from the firmware's draw calls (`render.py`, needs Pillow) |
| `tools/build_type5.py` | Builds and checks type-5 adjust files (`LRFLECT7`) |
| `tools/check_adjrom.py` | Checks a settings backup (`ADJROM.DAT`) before writing anything |
| `tools/re/` | Small helpers used during reverse engineering (literal/xref finders) |
| `docs/RESEARCH.md` | The full reverse-engineering notebook, including dead ends |

No Ricoh files, camera dumps or built firmware are committed. Everything is generated from Ricoh's updater.

## Build

Needs Python 3, `lha` (to unpack Ricoh's updater) and the GNU ARM toolchain (`arm-none-eabi-as/ld/objcopy/objdump`).
The tests also need `unicorn` (`pip install unicorn`).

```sh
cd firmware && lha xw=gx8-112_extracted gx8-112.exe && cd ..
python3 tools/build_type5.py selftest     # rebuilds Ricoh's lrflect7 byte-identically
python3 snapmenu/build.py selftest        # rebuilds Ricoh's lrflect3 byte-identically
python3 snapmenu/build.py A               # snap firmware, variant A (AF MF 1M 1.5M 2M 2.5M 5M ∞)
python3 snapmenu/emu_test.py A            # every menu, every entry: saved mode/distance + reopen
python3 snapmenu/emu_dropdown.py          # drop-down drawing: scrolls, stays on screen
python3 card/make_card.py                 # -> card/out/<step>/LRFLECT7 or LRFLECT3
```

Variant A built from Ricoh's 1.12 has sha256 `4be334fb3082673f75b0d93436d0180d7df63db828b20cbac631b6910a84cc7c`
(the build tested on the camera). Variant B (`AF MF SNAP ∞ 1M 1.5M 2M 5M`) is built and emulated but was not
flashed.

Then follow [`card/README.md`](card/README.md).

## How it works

**Identity.** The camera keeps an 8 KB settings/calibration block in flash, copied to RAM at boot. Halfword `+0xAC`
in it selects the branding profile, read at startup (identity setup at `0x89d6c`): `0` = Ricoh (`RICOH`,
`Caplio GX8`, `RICOHDCX`, `[Ricoh Camera Info]`), `1` = Ricoh's hard-coded generic OEM profile (`DSC_Maker`, `DSC`,
`DSCDRIVE`, `DSC01`, `[Maker Camera Info]`, MakerNote `Dnote`), anything else = custom OEM strings from the same
block. The DX-8000G ships with `1`; these strings are in every GX8, 500G and GRD firmware, not Sea&Sea code. Ricoh's updater format has a "type-5" file that
drives the camera's adjust engine with text commands. `2-to-ricoh` reads the block, sets `+0xAC` to 0 and commits it
with Ricoh's own write-and-verify routine. Nothing else in the block changes (checked against a backup: only the
selector and the block's checksum differ).

**Snap distances.** SNAP focus reads a distance word from the same block (`+0x892`, inverse distance × 1024;
410 = 2.5 m) and converts it to a lens position per zoom step. The patch extends the FOCUS lists. When you pick a
distance it sets focus mode SNAP and writes the matching word into the RAM copy of the block, so the stock snap code
does the rest. The words are scaled from this camera's own calibration (`inf + (snap − inf) × 2.5 / d`).

Free space comes from factory-only code that nothing in normal use calls: two SDRAM-dump helpers and the handler for
the adjust engine's `F` command (Ricoh's own update files only use `U`, `V`, `W`, `X`).

The first version froze the camera. The GUI's drop-down code hardcodes a layout per menu item, and FOCUS's layout was
"4 entries, no scrolling". With 8 entries it drew the saved-value marker below the 240-line screen buffer, and the
fill routine doesn't clip, so it overwrote memory. The current version sends FOCUS through the same scrolling layout
the 7-entry picture-quality list uses. The emulator tests reproduce the old overflow and check that every
saved value and cursor combination now stays on screen.

Details, addresses and the full path to them are in [`docs/RESEARCH.md`](docs/RESEARCH.md).
