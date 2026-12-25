# Ricoh Caplio GX8 snap-distance mod

Pick your snap focus distance in camera: **1 m, 1.5 m, 2 m, 2.5 m or 5 m**, instead of the GX8's single SNAP
setting fixed at 2.5 m.

| Green still mode | A/M | Scene modes |
|---|---|---|
| ![FOCUS menu, still mode](docs/mockup/focus_normal.gif) | ![FOCUS menu, A/M](docs/mockup/focus_am.gif) | ![FOCUS menu, scene](docs/mockup/focus_scene.gif) |

*Mockups drawn from the modded firmware's own menu code; colours and font approximate the real screen.*

- **FOCUS menu:** AF, MF, 1M, 1.5M, 2M, 2.5M, 5M, ∞ in still and A/M modes. Scene modes get the same without MF
  (scenes have no MF on stock either).
- **Works like stock:** the list scrolls like the picture-quality list. Landscape stays at ∞, Movie and Text are
  unchanged.
- **Resets at power-on:** the distance goes back to 2.5 m when you turn the camera off and on.
- **Tested on a real camera:** 1 m and 5 m shots show the focus moving.

For any Caplio GX8 on firmware 1.12, including the Sea&Sea DX-8000G (a rebadged GX8).

## Install

**You need:**
- Python 3. Nothing else to install.
- [`gx8tool.py`](../../releases/latest), from the latest release.
- Ricoh's Caplio GX8 firmware updater 1.12, `gx8-112.exe`. It is Ricoh's software, so it's not included: get your own
  copy and put it next to `gx8tool.py`. The tool only accepts this exact file:
  sha256 `d53ed193ddde9213a6a477bd5b821a175620aee79f101a667075d28c2b0c9bd2`.

**Then:**
1. Run `python3 gx8tool.py`, choose **snapmod-install**, and choose your SD card. The tool writes one file to the
   card.
2. On the camera, with a full battery: turn the dial to **SETUP**, hold **UP** and the **Telephoto (T, zoom-in)** button, power on, and confirm. Don't touch
   it while it says REWRITING PROGRAM. It turns itself off when done.
3. Delete the file from the card. Done: open MENU → FOCUS.

**Undo:** do the same with **snapmod-uninstall** to go back to Ricoh's original 1.12.

## Also: make a Sea&Sea DX-8000G say "Ricoh"

The DX-8000G is a Caplio GX8 that Sea&Sea set to a generic identity. Its photos say `DSC_Maker` / `DSC` in the EXIF,
and files are named `M0010001.JPG`. The swap makes it a Ricoh again: `RICOH` / `Caplio GX8`, with `R0010001.JPG`
files. It changes one setting and doesn't touch the firmware. You don't need it for the snap mod, and it's not for
Ricoh-branded GX8s.

Same tool, same camera steps:
1. Run **ricoh-id-1-backup** first. It saves your settings to `ADJROM.DAT` on the card; keep that file.
2. Run **ricoh-id-2-swap**.

Undo with **ricoh-id-undo**.

## Safety

Use at your own risk. Use a full battery every time, and never power off or open the battery door while the camera
says REWRITING PROGRAM. Only use this on a Caplio GX8 or DX-8000G.

## More

- [`docs/DETAILS.md`](docs/DETAILS.md): EXIF before and after, how both fixes work, every file, building from source
- [`card/README.md`](card/README.md): manual card procedure and extra files
- [`docs/RESEARCH.md`](docs/RESEARCH.md): the full reverse-engineering notebook

## License

MIT for this project's code and docs (see [`LICENSE`](LICENSE)). Ricoh's firmware and updater are Ricoh's and are not
covered by it or included here; the tools only verify and patch your own copy.
