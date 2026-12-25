# DX-8000G / Caplio GX8 — firmware notes

Raw lab notebook from the reverse-engineering sessions (December 2026), kept as written: dated, newest at the bottom,
including dead ends and the v1 failure. Addresses are GX8 1.12 runtime addresses (payload offset + 0x1c000).
`gx8112.bin` = the 1.12 payload (`lrflect3` without its 0x200-byte header). Personal dumps and photos mentioned here are not in the repo.

## Container (same as 500G/GRD, verified)
| off  | GX8 1.12 | meaning |
|------|----------|---------|
| 0x00 | `R_JC8_REFLECTOR` (XOR 0x80) | **model magic**, checked by firmware |
| 0x10 | `02 01 01 12` | type 2? / byte 0x11 = 1 (must be 1) / version 0x0112 |
| 0x14 | `0000 0000` | optional min/max *installed* version (0 = no limit) |
| 0x18 | `20051109` | date |
| 0x20 | `0001c000 001fadc0` | load addr, payload len |
| 0x30 | `2ee35125` | checksum = sum p[i]*(2+(load+i)%6) — verified OK |
| 0x1f0| `R_JC8_UPDATED!!!` | completion marker |

Model codes: GX8 = **JC8 / file prefix L**, 500G = BV1 / S, GRD = MG1 / Q.

## Every check the camera makes on an update file (GX8 1.12, STATIC)
The camera validates the file with its **own installed** firmware: the DX-8000G applies whatever codes Sea&Sea compiled in.
1. **Filename**: scanner `0x26844` builds `"%s%d"` from `/ATA1/LRFLECT` (0x139da8) for n=0..9. Wrong prefix letter = "no rewrite file".
2. **Model magic**: `0x26404` reads 512 B -> `0x5621c` decodes the header (strip high bit) and memcmp's it against the compiled string `R_JC8_REFLECTOR`.
3. **Type checks** `0x265f8/0x26648/0x266a8/0x266fc/0x2675c/0x26794/0x267f0`: byte 0x11, load range (main fw: 0x1c000..0x3f37ff), file size == hdr[0x2c] (fstat `0x4abf8`), checksum `0x2653c`.
4. **Installed-version window** `0x265b8`: compares hdr[0x14]/[0x16] with the installed firmware's version (hdr+0x12 read via `0x561a6`). GX8 file = 0/0, so no restriction.
No serial number, hardware ID or adjust-data model byte is checked anywhere in this path.

=> The GX8 file will be accepted **if and only if** the DX-8000G firmware still uses prefix `L` and magic `JC8`.
If Sea&Sea changed either one, the camera rejects the file before writing anything.

## Other identifiers (for identifying the DX-8000G safely)
- EXIF Make/Model: `RICOH` / `Caplio GX8` at 0xf59c8/0xf59d0. USB strings `Ricoh Company Ltd.` / `Caplio GX8` at 0x17b4a8.
- Card-script engine `/ATA1/SCRIPT.JC8` (same 24+1 commands as 500G, plus `dialset`), `adjcom`, `UEE40`, `/ATA1/RADJ/NADJ0001.ADJ`, `LREF0001.TXT`.

## Zero-risk identity tests for the DX-8000G
1. EXIF of any DX-8000G JPEG (Make/Model/Software).
2. Version screen (key combo table at GX8 0x2be74 — maps from 500G 0x3216c).
3. `SCRIPT.JC8` containing `@main` / `end` (CRLF). If CONFIG.TST/BAK appear, the model code is JC8. Remove the script afterwards (on the 500G, Play was dead while it was present).

## 500G -> GX8 address map (masked-signature match, STATIC, unverified on HW)
open 0x4a458, read 0x4a6bc, close 0x4a5a4, write 0x4a784, fstat 0x4abf8, path-resolve 0x4b1bc,
alloc 0x122bf8, free 0x122c58, sleep 0x277fa, scanner 0x26844, type-check 0x26648, checksum 0x2653c,
startup 0x1e734, SNAP 0x33144, key combos 0x2be74. No match yet: create, still-AE hook, quality clamp.

## Do NOT
Flash a stock GX8 lrflect3 onto the DX-8000G before we have a dump of its own firmware: if accepted, it overwrites Sea&Sea's code with no way back.

## DX-8000G sample photo (M0010437.jpg, 2025-11-16) — OEM branding switch found
EXIF: Make `DSC_Maker`, Model `DSC`, Copyright `(C) by DSC User`, 3264x2448, 5.8 mm, big-endian EXIF.
The file went through Photomator 3.4.15: Software and MakerNote were overwritten/stripped, and the name may have been changed.
Those strings are **Ricoh's built-in generic OEM profile, present in GX8, 500G and GRD firmware**, not Sea&Sea code.
- Identity setup fn `0x89d6c` (GX8): selector = halfword `0x166406`.
  0 -> Ricoh profile (RICOHDCX, RIMG/RSOU/RMOV, RICOH, "Caplio GX8", "[Ricoh Camera Info]").
  1 -> hard-coded generic (DSCDRIVE/DSCINDRV, IMAG/SOUN/MOVI, DSC01, DSC_Maker, DSC, "(C) by DSC User", "[Maker Camera Info]").
  else -> strings copied from config block `[*0x1373a8]+0x1604..0x166e` (custom OEM text).
- Selector is loaded in **startup fn 0x1e734** from `[*0x1373a8]+0xac`, a config/adjust data block, NOT from the code image.
- `0x4dd64`: version string "JC1 : TYPE=W" gets its first 3 chars replaced by `DSC<n>` when the selector != 0, so the version screen shows the OEM number.
- `0xf5924`: when the selector != 0, the EXIF Software/version field becomes a fixed "1.001001".
=> Strong evidence the DX-8000G runs a GX8 (JC8) firmware build with the OEM flag = 1 set in its stored config,
   not a separately compiled Sea&Sea firmware. To confirm: version screen (expect "DSC1 : TYPE=..."), the SCRIPT.JC8 probe,
   and an original, unedited JPEG straight off the card (filename prefix, Software tag, MakerNote).
   Still unproven: that the config block survives a firmware flash (it is very likely a separate adjust sector).

## Original DX-8000G JPEG (M0010436.JPG, unedited) — firmware revision = 1.12
- IFD0 Make/Model/Copyright = DSC_Maker / DSC / (C) by DSC User; no Software tag. Interop R98/0100. PrintIM **0250** (the generic branch writes 0250, the Ricoh branch 0300).
- MakerNote header **`Dnote`** (generic branch; the Ricoh branch writes `Ricoh`), tag 0x0001 `Rdc`, **tag 0x0002 `Rev0112`**, 0x2001 `[Maker Camera Info]`.
- `Rev%4.4x` is formatted at GX8 `0xdf9e4` from (major<<8 | minor) => firmware **1.12**, the same number as the Ricoh GX8 1.12 update.
- The "M" filename prefix is out-of-the-box DX-8000G behaviour (the owner), so it is not the IMAG prefix. It probably comes from the custom-string path (selector >= 2) or a different setting. TODO: check the folder name and find where the "M" prefix is set.
  Note: Make/Model being DSC_Maker/DSC fits selector 1 exactly; the prefix doesn't fit it. Resolve this before relying on the selector-value claim.
Conclusion: the DX-8000G very likely runs the **GX8 1.12 code base with the OEM branding switch on**. If so, Ricoh's lrflect3 1.12 is both
the patch base and the back-out image. Remaining confirmations before any flash: version screen + SCRIPT.JC8 probe.

## 3:2 on the GX8 (STATIC, 2026-12-19)
- The size table at 0x13a240 has only 7 entries (160x120 … 3264x2448). The 3264x2176 and 2592x1728 entries that the 500G/GRD have are **absent**, and there is no aspect setting.
  The GX8 predates the GRD's 3:2 support: in our taxonomy 3:2 is "carry-own-code" for the menu/selection part.
- The still pipeline is the same family as the 500G: `cp->StillRec.MasterYuvWidth/Lines/HoriOccupy` trace strings (0xb99ac..),
  `CamStillRecGenMasterYUV` (string 0xbe418), CamImageResize, and `CamJpegEncodeQs` = GX8 0x76268 (500G 0x10b6fc).
- Plan: finish the 500G MasterYuvLines crop first (a diagnostic probe, then lines = 2176 with a centred offset), then port it. Selection on the GX8 = module/config-file toggle,
  or repurpose an existing size slot. LCD 3:2 frame lines would be extra work (an OSD overlay).

## DX-8000G version screen (HW, 2026-12-19)
the owner read: TYPE 23, then 1.00 / 1.12 / 1.00 / 1.00 (= CPU1 / CPU2 / MON / ADJ, in on-screen order).
- CPU2 = main firmware = **1.12**, matching Ricoh GX8 1.12.
- TYPE: `0x4dd5c` prints the byte at 0x166430 as two decimal digits; startup `0x1e752` forces it to 0x17 = **23** in GX8 1.12, so this matches exactly.
- The 3-letter prefix of that line (`JC1` vs `DSC1`) wasn't reported yet. `DSC<n>` would confirm the OEM selector value.
- Version screen combo = DOWN + TELE at power-on (combo index 2, keys 0xc + 0xf). GX8 accepts dial codes 0/8/7 (500G: 2/0xb/0xa).
- HW: version screen worked with the mode dial on **SETUP** (= one of dial codes 0/7/8). The update combo (UP+TELE, index 1) uses the same dial check, so SETUP works for flashing too.
- the owner saw only "TYPE 23" (no JC1/DSC1 prefix visible). Template string 0x17a1d0 "JC1 : TYPE=W" is referenced via a pointer table at 0x17a244; the prefix display is unresolved and doesn't matter.

## SCRIPT.JC8 probe — gating (HW + STATIC, 2026-12-19)
- Run 1: SCRIPT.JC8 alone on a camera-formatted FAT16 card (DSCDRIVE, DCIM/100DSC01) -> nothing written. Expected:
- Startup `0x1ef1a` sets flag `[0x165fe0+2]` = 1 only if `/ATA1/RADJ/NADJ0001.ADJ` **opens** (existence only; skipped when `0x34e10()==1`).
- Startup `0x1ec10`: if the flag is set and SCRIPT.JC8 opens -> close it (the script engine runs it). If the flag is set and there is NO script -> `0x490a8` = NADJ factory loader (per Koma docs it also needs a key combo); a 0xff result = power off.
- => The script needs an NADJ0001.ADJ present; with a script present, the ADJ contents are never loaded. An empty file is enough.
- Run 2 card: SCRIPT.JC8 + empty RADJ/NADJ0001.ADJ.
- Card hygiene: never leave RADJ/NADJ0001.ADJ on a card WITHOUT a script (that sends startup into the factory-loader path).
- Run 2 (with an empty NADJ0001.ADJ): still nothing written. Further tracing:
  - tScript is started at `0x2719c` (`0x58670`, msg 0x10000) only if flag **`0x166478`** != 0.
  - `0x166478` is set in state handler `0x10cd6c` (via table 0x183bfc) when `0x34e10()` != 1 AND `0x10cedc` finds SCRIPT.JC8 in /IROM or /ATA1.
  - `0x34e10()` = byte `[0x176b28+0x12]`, set at `0x32bf0` from `0x8837c()` = `0x2545a(8)` (a port/input read; likely the power-on source, e.g. Play-button boot = 1).
  - Correction: the NADJ flag `[0x165fe0+2]` gates only the startup open check at 0x1ec10 (script present -> skip the NADJ loader), not tScript itself. So NADJ0001.ADJ is probably NOT required.
  - tScript `0x58740`: `0x587c8` reads the file (<64 KB, fstat OK) -> `0x58864` parse -> `0x589ac/0x58b98/0x58d34` (write CONFIG.TST/BAK).
  - Open question: why nothing ran on HW. Next: ask how it was powered on (POWER vs PLAY, dial position); emulate 0x10cd6c/0x58740 in Unicorn.

## UI lineage (HW observation by the owner, 2026-12-19)
The GX8/DX-8000G UI is completely different from the GRD, 500G and GX100, and feels older. This fits the firmware: 2005 build, a 7-entry size table with no 3:2, older Caplio menu system.
Low-level layers match the 500G/GRD (reflector container, file API, scanner, script engine, still pipeline, key-combo table).
=> Expect **menu/UI/settings offsets NOT to map from grd240.bin**. UI features (menu entries, 3:2 selection, OSD) need GX8-specific RE.
Low-level hooks (loader, file I/O, capture pipeline) should still port by signature.

## Direction (2026-12-19)
Loader flash + 3:2 shelved for the DX-8000G (risk: Sea&Sea branding/config surviving a flash is unproven). Native NC TIFF already present. Remaining interest: image styles. No-flash idea: SCRIPT.JC8 + adjcom RAM-only writes. Blocked on getting the script engine to run.

## EXIF / branding: what a change would take (STATIC, 2026-12-19)
- The selector-1 path (`0x89e58`) is fully hard-coded: volume DSCDRIVE, DSCINDRV, IMAG/SOUN/MOVI, folder DSC01, Make DSC_Maker, Model DSC, (C) by DSC User, Dnote, PrintIM 0250.
  It also writes 'M' (0x4d) into field 0x17e515, which is where the DX-8000G's stock `M#######.JPG` file names come from. **Resolves the M-prefix question: selector = 1.**
- So Sea&Sea stored NO custom strings; they only set the flag to 1. The string "SEA&SEA" does not exist anywhere in the GX8 firmware.
- A firmware flash can NOT produce SEA&SEA EXIF: the result is either DSC (config survives) or RICOH/Caplio GX8 (if the selector were reset).
- Custom path (selector >= 2, `0x89f2a`): the strings come from config/adjust store `[*0x1373a8]` + 0x160a (volume), 0x1616/0x161c/0x1622 (IMAG/SOUN/MOVI prefixes), 0x1628, 0x1604 (folder?),
  0x162a (Make, into 0x2a2de4), 0x1636 (Model, into 0x2a2df0), 0x1646 (Copyright, into 0x2a2e40), 0x1662/0x166e (MakerNote strings). Selector = store +0xac.
  => "SEA&SEA / DX-8000G" EXIF is possible by editing the adjust store (selector=2 plus strings), not the firmware. A persistent change = committing the adjust store to flash (calibration sector; risk).
  A RAM-only change via script may come too late: identity setup runs at startup.
- Zero-risk alternative: rewrite EXIF on the computer with exiftool.

## Switching the DX-8000G to RICOH / Caplio GX8 identity (STATIC plan, 2026-12-19)
- Branding selector = adjust-store halfword **+0xac** (store = calibration block at 0x08010000, `X12C0` region; RAM base `*0x1373a8`).
- Ricoh `lrflect7` (type 5, 2141 V/W pairs, offsets 0x2..0x18fe) does NOT write +0xac or the custom strings 0x160a..0x166e (it writes only 0x16ca there). It sets +0x2 = 0x0111 (ADJ version 1.11) and +0xae = 0x0017 (TYPE 23).
  The DX-8000G shows ADJ 1.00, so Ricoh's adjust package was never applied to this unit.
- A **main firmware** (type 2, lrflect3) flash is range-checked to 0x1c000..0x3f37ff (`0x26648`), so it cannot touch the store at 0x0801xxxx (type range check `0x266fc`). => Branding/config **survives a firmware flash** (STATIC; strong).
- Selector users: identity fn 0x89d6c (EXIF/DCF/volume), version line 0x4dd64 (JC1 vs DSCn), EXIF/PictBridge strings 0xf5924, USB identity 0x52a54 (custom USB strings from store+0x16c0 when the selector != 0).
- Plan, as a type-5 update file `LRFLECT7` (header type 05 03, R_JC8 magic, checksum formula as lrflect3), applied via SETUP + UP + TELE:
  1. Backup: `UEE52` (dump the flash store to /ATA1/ADJROM.DAT; string present at 0x1393c1). **Verify the GX8 token numbering first.**
  2. Switch: `X12C0`,`X12C0`,`UEEF1`,`V00AC`,`W0000`,`UEE00` (read-modify-write; only +0xac changes). Revert = same with `W0001`.
  Risk: UEE00 erases and reprograms the calibration block; power loss in that window loses per-unit calibration. Full battery; have the backup first.
  Expected result: EXIF RICOH/Caplio GX8, MakerNote "Ricoh", PrintIM 0300, RIMG####.JPG, 100RICOH, RICOHDCX on format, USB as Ricoh, version line JC1.

## Identity-switch files built (2026-12-19) — see card/README.md
VERIFIED (STATIC): UEE token low byte dispatch at `0xb38e0`; jump table 0x42..0x53 decoded:
UEE50 = ADJRAM.DAT dump (0x26c2c), UEE51 = ADJRAM load (0x26cc4), **UEE52 = ADJROM.DAT dump (0x26c7c)**, UEE53 = ADJROM restore + commit (0x26d10), UEEF1 = reload/verify (0x26b98), UEE00 = commit (0x26bcc; byte0 AA/55).
UEE52 -> `0x26a64(src=0, path)`: deletes the old file, creates a new one, reads the flash block 512 B at a time via `0x574c8` and writes 0x2000 B. Read-only on flash.
Store pointer `*0x1373a8` = 0x08010000 (initialised data) = the X12C0 region, so selector = halfword +0xac.
Scanner `0x26844`: type = header byte 0x10 (`0x26404`), jump table: type1 -> 0x265f8, type2 -> 0x26648 (main fw), type3 -> 0x266a8, **type5 -> 0x2675c**, type6 -> 0x26794; 0/4/7 ignored. The filename digit is irrelevant.
Builder `tools/build_type5.py`: selftest rebuilds Ricoh lrflect7 byte-identically; built files pass a mirror of the camera checks.
Risk note: on the 500G, `adjcom UE103` (a different whole-flash dump) produced 0 bytes. UEE52 uses its own path (0x574c8), but the backup must be verified before switching.

## Snap focus distance on the GX8 (STATIC, 2026-12-20)
- The 500G focus functions port by signature (preset getter 0x6eb98 -> GX8 0x80294, interpolator 0x6ee1a -> 0x80518, 0x6ec8c -> 0x80384/0x80e90, flag pack 0xe1f54 -> 0xe2bcc).
  The 500G calibration ladders do NOT match (GX8 = 3x zoom lens, different calibration).
- On the GX8 the focus words live in the **calibration store** `*0x1373a8` (0x08010000), the same block as the branding selector:
  three fixed-focus routines, each `ldrh [store+0x880+off]` -> `bl 0x80384` (distance->pulse) -> strh to 0x2a2d6c+0x16:
  `0x330f4` = +0x894 (infinity, 0), **`0x33144` = +0x892 (SNAP, 410 = 1024/2.5 m)**, `0x33194` = +0x896 (0, third fixed mode).
  This is the same as GRD 0x3c83c / Koma snapdist (+0x892 SNAP, +0x894 inf, inverse distance x1024).
- Preset getter 0x80294 reads store +0x8a0.. (Ricoh/GRD defaults: +0x89e 410, +0x8a0 3413, +0x8a2 1280, +0x8a4/8a6/8aa 410, +0x8a8 0). Other modes / AF fallback; left alone.
- Ricoh lrflect7 and GRD qrflect7 both set +0x892 = 410, +0x894 = 0.
- => Changing the snap distance is a one-word store edit by a type-5 file (no firmware flash, no code patch). Files: card/snap-*. Fixed distance per apply (no in-camera menu).
  Same flash-commit risk as the identity switch (UEE00 reprograms the calibration block). Backup first.
- Focus-mode dispatcher `0x2ce4c`: struct [r7+4] focus mode: **2 = SNAP (0x33144), 3 = inf (0x330f4)**; [r7+0x1e] == 3 (scene enum) -> 0x33194 (+0x896 word, 0 = inf; probably Landscape).
- Menu glyph encoding (Koma P1 font) matches the GX8 too: encoded SNAP x16 @0xcdc2c.., AF/MF option labels @0xcdb90../0xcdbd8.., FOCUS @0xccaa4, A/M @0xd0708/0xd0720/0xd072c.
  => an in-camera SNAP DIST menu is a Koma-style menu patch, but it needs CODE (a firmware flash); the adjust-store route can only set one fixed value.

## Flash dump route (STATIC, 2026-12-20)
UEE token table (dispatcher 0xb38dc, byte compare chain + jump table 0x42..0x53): 0x5C -> 0x27078 = **dump flash to /ATA1/FPROM.DAT**
(0x26d5c geometry header via 0x58194(1), 0x26da8 per page: 0x582f4 read (NAND cmd 0x30 seen in 0x57db0, data pulled from 0x10800400 in 0x57e84) -> spare + 512 B -> file; 0x26e50 second pass; 4-byte sum at end).
0x5E -> 0x26f6c = similar dump to /ATA1/IFPROM.DAT. 0x5D -> 0x27104 = 0x5823c/0x5825c/0x5829c, no file: AVOID (looks like erase/format).
0xFF -> 0x26b4c verify, 0xAB -> 0x26b30 (memcpy 0x2000 store <- 0x08010000 RAM copy). File: card/0-dump-flash.
Open question: does partition 1 contain the main firmware? Find out from the dump size and by searching it for GX8 1.12 code.

## DX-8000G flash dump (HW, 2026-12-20) — `dump/FPROM.DAT`
- UEE5C via card/0-dump-flash worked: "rewriting program", camera powered off by itself. FPROM.DAT = 4,391,332 B, sha1 8b6625602fb9d39806d9890b56d81bbca4f1e048.
  Header 0x20 B (halfwords 1,1,0xc,0xd,0x42,0,0,0,0x80,2,3,0xa,4), trailing 4-byte sum of bytes [0x20:-4] = 0x2d263e82, matches.
- Layout (file offsets): 0x20.. "MON" boot monitor; **0x101a0..+0x1fadc0 = main firmware, BYTE-IDENTICAL to Ricoh GX8 1.12 lrflect3 payload (0 differing bytes)**;
  rest is FF apart from a 16 KB table at 0x411020 (not the adjust store). No SEA&SEA / DX-8000 strings.
- The adjust store (+0xac selector etc.) is NOT in this dump: it lives elsewhere (UEE52 path), consistent with the type-2 range check.
- => Sea&Sea changed no code. Ricoh lrflect3 1.12 = exact back-out for any patched main firmware; branding lives in the adjust store, which a main-fw flash can't touch.

## A/M dial position (2026-12-20)
- HW (the owner): the dial has an A/M position. The front wheel sets the aperture directly, the screen shows camera icon + M, and holding UP sets the shutter speed => it behaves as full manual. the owner wants pure aperture priority.
- Menu text: "MANUAL EXPOSURE" @0xd3f94, then shutter options 1/2000 .. 1/1.3 (+ the TIME EXPOSURE list OFF/15/30 SEC). There is NO "AUTO" shutter entry.
  "APERTURE SETTING" @0xd4f4c with 3 options OPEN / HALF / MIN (= the 3 aperture positions).
- Not yet traced: how the A/M position picks between A and M (state flag, key, or always M). Next: find the A/M handler (exposure mode for that dial code) and whether an A state exists.

## FOCUS menu data (STATIC, 2026-12-20; screenshots IMG_8599 = ADJ AF/MF pop-up, IMG_8600 = MENU tab 1 FOCUS drop-down)
- Label tables (9 languages x 4 B): AF 0x14f6b4, MF 0x14f6d8, SNAP 0x14f6fc, inf 0x14f720; strings @0xcdb90.. (Koma glyph encoding).
- Option lists: **0x17bc30 = [AF, MF, SNAP, inf]**, 0x17bc40 = [AF, SNAP, inf] (a mode without MF).
- Menu rows = 12 B [label tbl:4][option list:4][count:1][?:1][0:2]. Tab-1 row array of normal still mode at 0x17d0f8:
  PIC QUALITY/SIZE (0x14f1c8, 0x17bbf4, **7** opts) / FOCUS (0x14f210, 0x17bc30, 4) / PHOTOMETRY (0x14f258, 0x17bc5c, 3) / SHARPNESS (0x14f2a0, 0x17bc84, 3) / CONT. MODE (0x14f234, 0x17bc4c, 4) ... = screen order.
  The FOCUS row also appears at 0x17d70c, 0x17dbf4 (with 0x17bc30) and 0x17d7bc (with 0x17bc40, 3 opts): other dial modes.
- The 7-option quality row proves the drop-down widget handles at least 7 entries.
- Index -> focus mode presumably 0 AF, 1 MF, 2 SNAP, 3 inf (dispatcher 0x2ce4c: 2 = SNAP, 3 = inf). The handler that commits the index is NOT found yet.
- ADJ pop-up: AF/MF title table 0x151538 <- 0x183584 (different structure, not decoded yet).

## FOCUS menu: load / commit code (STATIC, 2026-12-20)
- Focus mode = byte **0x1b058** (settings struct 0x1b050 +8): getter 0x5e37c, setter **0x5e308** (if != MF also calls 0x5e388(0)),
  validator 0x5e320 resets values outside 0..3 to 0 (AF) => new distances must NOT be new mode values; SNAP stays 2.
- Menu fill fn **0x4edc8** (normal still tab rows 0x17d0f8, RAM): FOCUS cursor [0x17d0fc+0x15]=0x17d111 = {0->1,1->2,2->3,else 4} at 0x4eeaa..0x4eec8.
- Menu commit fn **0x4f3a4**: 0x4f3dc ldrb cursor [r6,#0x15]; 0x4f3de ldr r1,=0x17a3e9 (map [_,0,1,2,3]); ldrb; **0x4f3e2 bl 0x5e308**.
  Commit maps live at 0x17a3be.. (5 B for FOCUS; next map 0x17a3ee = [_,0,2,3] probably the 3-option row). Must relocate the map to grow it.
- No free space past the image (0x217000+ = bss/heap, heavily referenced). Caves must be inside the image.
  Candidate: factory-only SDRAM dump helpers 0xb1708 / 0xb1834 (only callers 0xb1614/0xb1624 in factory command fn 0xb14e4) and 0xb1932..0xb1a3c
  (only called from those two). Neuter the two entries (return -1) and reuse ~500 B. Still to verify.
- Design: commit hook writes the chosen SNAP word into the RAM calibration store (*0x1373a8 = 0x08010000, ADJRAM) +0x892, so the stock snap routine 0x33144 needs no hook.
  Words computed Koma-style from the original word (saved once in a cave variable) and inf +0x894. Load hook maps the current word back to a cursor.
  v1 limitation: the distance resets to stock 2.5 m at power-on (store reloads); ADJ pop-up and the other dial-mode FOCUS rows stay 4-option.

## Snap-menu firmware built (2026-12-20) — snapmenu/
- build.py A|B -> out/LRFLECT3_{A,B}; selftest rebuilds stock lrflect3 identically. emu_test.py: all 16 cursor cases pass (commit -> mode + word; both fill paths -> same cursor).
- Patches: neuter 0xb1708/0xb1834 (factory SDRAM dump, return -1); code at 0xb1934 (hook_commit), 0xb195a (hook_load), data in 0xb170e.., 0xb183a.., code tail;
  0x4f3e2 bl hook_commit; pool 0x4f50c -> new map; 0x4eeaa/0x4f19a bl hook_load + b over the stock mapping; row 0x17d10c list ptr, 0x17d110 count 8.
- Words (ROM default calibration): 1M 1025, 1.5M 683, 2M 512, 2.5M 410 (= orig), 5M 205. Computed at runtime from this unit's +0x892/+0x894.
- NOT emulatable: 0x80384 (needs live lens state); the 8-entry drop-down drawing; whether changing distance while already in SNAP re-drives the lens immediately (may need a half-press / menu exit).

## HW result of fw-snapmenu-A (2026-12-20) — FAILED, rolling back
- Flash accepted. MENU tab-1 FOCUS showed the new entries (1M, 1.5M visible), cursor moved down, but the drop-down did NOT scroll (fixed visible window, ~4 rows).
- Then: the camera froze when trying to stay at a custom snap distance (owner, confirmed 2026-12-25); lens stayed out at power-off, and the camera began freezing. Freeze at the custom distance points at the patch, not the battery. the owner asked for stock: card now holds Ricoh 1.12 lrflect3 (sha1 20fdae92...).
- Do not reflash A/B until the freeze cause is understood. Open leads: drop-down drawing past its window with count 8 (writes outside the menu draw buffer?), lens power-off sequence.

## Identity switch DONE (HW, 2026-12-20)
- 1-backup -> dump/ADJROM.DAT (8192 B, AA, selector 1, snap 410, inf 0). 2-to-ricoh applied OK.
- Result R0010440.JPG: Make RICOH, Model Caplio GX8, (C) by Caplio GX8 User, MakerNote Rdc, FirmwareVersion 1.12, folder 101RICOH, prefix R (not RIMG).
- Back to Sea&Sea: card/undo-to-dsc. Full restore: card/restore-backup + ADJROM.DAT on the card.

## RTC / time-keeper investigation (STATIC, 2026-12-20)
- The RTC sits behind the sub-CPU. Request table 0x1433b0 (65 x 0x44 B: 64-B name + 4-B code), sender 0xadc3e(req, buf).
  0x12 GET_RTC_DATETIME (wrapper 0x46b98 -> 0x28e388..), 0x13 SET_RTC_DATETIME (0x46af0, then clears XSTP, sets 0x1b0ca),
  0x15 GET_RTC_XSTP (0x46a70: bit 0x10 -> status [0x28e384] = 0 stopped / 8 ok), 0x16 SET_RTC_XSTP (0x46a98), 0x40 SET_POWER_OFF.
- Startup 0x1e9ac: if 0x46a64() (status) == 0 -> 0x1e9b4 `ldr r0,=0x139a00; bl 0x2c002` = send 12-B **default date record 0x139a00**
  (00 00 00 01 01 05 20 .. = 2005-01-01 00:00:00) to the sub-CPU task (msg 0x7104). This branch runs ONLY after a clock reset => restore hook point.
- Power-off: fn 0x46f74 sends 0x3e (if flag), then **0x40 SET_POWER_OFF** at 0x46fbe. Save hook candidate, but the card may already be unmounted by then; needs an earlier point or a probe.
- Side note: strings RIMG%04d.RAW / .PRM / .DNG exist (0xc1b94..). Unknown whether reachable.

## Crash check: calibration store (HW, 2026-12-20)
- the owner: camera keeps crashing on stock 1.12 (Ricoh identity). Timeline: first green glitch + power cut at 00:14, after only the read-only dump, BEFORE any patched fw => not caused by the snap patch.
- Re-dumped store (1-backup) -> dump/ADJROM-ricoh-20261220.DAT (sha1 8212d778...). vs pre-switch backup: only 2 bytes differ, 0xad (selector 1 -> 0) and the last byte (checksum 0xd8 -> 0xd7). Calibration intact.
- Photos R0010448-451 on card decode fine. => suspect hardware/power (battery, contacts, lens, CCD flex), not software.

## Full revert to Sea&Sea stock (HW, 2026-12-20)
- the owner: screen went green AND purple, says it never did before the firmware change; asked for full Sea&Sea stock.
- Reflashed restore kit 1-firmware/LRFLECT3 (stock 1.12, sha1 20fdae92), then 2-seasea-branding/LRFLECT7 (selector -> 1).
- Verified: M0010451-453.JPG in 102DSC01, Make DSC_Maker / Model DSC / (C) by DSC User; decode OK. Camera = original state (fw + calibration).
- During/after the branding step the screen went black once and needed a battery pull. Glitches persist on stock => watch for hardware (CCD flex / sensor / DC-DC).

## Firmware bug audit (2026-12-25)
- Every flashed image re-verified: fw-stock-1.12 / restore-kit LRFLECT3 / FPROM dump region == Ricoh lrflect3 1.12 (sha256 ef4195...). Restore kit SHA256SUMS all OK.
- All type-5 files decode to exactly the intended lines and pass the acceptance mirror. ADJROM before/after Ricoh switch: only +0xad (selector) and checksum differ.
- snapmenu A: hook sites keep r0 as the cursor register (correct); no BL/literal/pool from outside points into the reused caves (2 hits = the "/ATA1/DCIM/100RICOH/SDRAM" string, false positives).
  Open risks (A only, not on camera): 8-entry drop-down without scroll (possible draw overrun past the 7-entry max seen in stock); 1 m word 1025 not checked against focus-pulse range (lens-out?).
- Conclusion: the camera runs stock code; glitches began before any write and continue on stock => hardware (CCD/flex/power). GX8 not on Ricoh's 2005 CCD advisory list.

## Manual (2026-12-25) — manual/CaplioGX8_E.pdf (Ricoh official), text in manual/gx8.txt
- Shooting menu = 16 items "on three screens" (5 rows per tab): PIC QUALITY/SIZE, FOCUS, PHOTOMETRY, SHARPNESS, CONT. MODE / AUTO BRACKET, TIME EXPOSURE, INTERVAL, IMAGE WITH SOUND, DATE IMPRINT /
  EXPOSURE COMP., WHITE BALANCE, ISO, COLOR DEPTH, APERTURE SETTING (A/M), RESTORE DEFAULTS (p.83, resets shooting settings).
- p.63 screenshot: the PIC QUALITY/SIZE drop-down shows 5 of 7 entries with a down-arrow => the stock drop-down DOES scroll. fw-snapmenu-A (FOCUS, 8 entries) did not scroll on HW,
  so the patch missed whatever enables scrolling for the quality row. Trace that before any FOCUS extension.

## Drop-down drawer / freeze cause (STATIC + EMULATED, 2026-12-25)
- Chain: 0x4d0c8(layer 2, id 2, desc 0x17d2a0) -> 0xb5566 -> 0x1084f4 (id table) -> **0x1125a4** tabbed menu screen.
  Descriptor 0x17d2a0: +0 rows (0x17d0fc), +4 menu variant (always 0 here; no code writes it), +5 item count, +7 current item (1-based), +8 drop-down open/saved value.
  Drop-down state 0x21146c: +4 open flag, +8 saved value (copied from desc+8 at open, 0x11269e), +16/+20 visible first/last (1-based).
  Drop-down allowed if row count <= 40 (0x11268c).
- **Drawer 0x1135b0** picks (first slot r5, entries r4) per (variant desc+4, item desc+7) with hardcoded compares. Variant 0:
  item 1 PIC QUALITY -> 0x11369e -> (0, 7) **scrolling path 0x113754**; item 2 FOCUS -> 0x1136a4 -> (1, 4) non-scrolling; item 5 likewise.
  Scrolling path: top = row cursor (+9) <= 4 ? 0 : min(cursor-4, count-5); 5 slots y = 69 + 26*slot; up/down arrows; marker for saved value
  only if inside the window. Non-scrolling: draws first r4 entries, **marker y = (r5 + saved)*26 + 43 with no bound**.
- Fill 0x5c922 -> 0xc2950 does NOT clip; plane = 360x240 4bpp, 180 B/line, 0xa8c0 B (0xc223c).
- => v1 (8 entries on the (1,4) layout): only AF MF 1M 1.5M ever shown (matches HW), cursor 5..8 invisible, and with saved = 6/7/8
  (2.5M default snap, 5M, inf) the 8x20 marker is drawn at y 225/251/277 -> up to 57 lines (~10 KB) written past the plane. Likely freeze cause.
- Lens side ruled out: 0x80384 word->pulse with the real dump/ADJROM.DAT (offsets = RAM store offsets) gives 108..161 for words 0..1280 over
  all zoom steps (AF presets reach 210), and 0x804f0 clamps to the lens min/max anyway.
- **v2 fix** (snapmenu/build.py): 0x1135e8 `cmp r0,#2; beq 0x1136a4` -> `bl hook_ddrow` (0xb1934): item 2 with rows[1].count >= 5 ->
  r5=0, r4=count, bx 0x113755; else r0=5 and return (0x1135ec `cmp r0,#5; beq 0x1136a4` = stock). Room made by `pop {..,pc}` epilogues
  (Thumb pop pc stays Thumb on ARMv4T; all callers Thumb). v1 outputs kept in snapmenu/out/v1/.
- Tests: emu_test.py 16/16 (fixed: it hardcoded orig @0xb1a1a, now read from the listing). **emu_dropdown.py** runs 0x1135b0 for all
  saved x cursor: stock 16/16, **v1 16/64 (OVERFLOW rows reproduced)**, v2 A 64/64, v2 B 64/64 (window e.g. cursor 7 -> [4..8]).
  4-entry fallback draws identically to stock; all other variants/items identical to stock except variant 1/3/6 item 2, which never use desc 0x17d2a0.
- Not emulated: the app key handler (HW showed cursor reaching entry 8, so it uses the row count), real LCD look.
- v2 hashes: LRFLECT3_A sha256 fcaeb7f2b4517daf526a9541f9983eca31597c6f89d10930ce17af7fbdbfa91e, LRFLECT3_B d2ad9418....
- Still open/unrelated: the green/purple glitch seen on stock 1.12 before any patch (00:14 event) is NOT explained by this.

## HW 2026-12-25: identity switch + v2
- 1-backup -> dump/ADJROM-20261225-pre-ricoh.DAT, byte-identical to dump/ADJROM.DAT. 2-to-ricoh applied: EXIF RICOH / Caplio GX8, no purple/green.
- v2 (fcaeb7f2...) flashed: scrolling FOCUS works in normal still mode. the owner: wanted it in A/M and scene modes too.

## v3: A/M + scene modes (STATIC + EMULATED, 2026-12-25) — snapmenu/build.py, outputs out/v3/, card/fw-snapmenu-A3 (sha256 4be334fb...)
- Menus (manual p.162 + descriptors): normal desc 0x17d2a0 (variant 0, rows 0x17d0fc), **A/M desc 0x17dd08 (variant 6, rows 0x17dbe8,
  15 items)**, **scene desc 0x17d864 (variant 3, rows 0x17d7b0, 6 items, FOCUS [AF,SNAP,inf] list 0x17bc40)**, movie 0x17d790 (variant 1,
  rows 0x17d700; fills 0x4fde2/0x4fea6) left stock. Text mode has no FOCUS. Landscape: fill skipped (0x50092: 0x5edd0()==3 -> 0x50114),
  focus fixed via 0x33194 (+0x896 = 0 = inf) - untouched.
- Sites: A/M fill 0x50a52 -> strb 0x50a70 [r4+21]; commit 0x50e88 ldrb [r5,#21] / pool 0x50fd0 (map 0x17a3e9) / 0x50e8c / bl 0x50e8e.
  Scene fill 0x500aa -> 0x500be [r5+21] (after stock MF->AF at 0x500a0); commit 0x50308 / pool 0x503a0 (map 0x17a3ee [_,0,2,3]) / 0x5030e.
  Drawer: v6 item 2 at 0x113644 (cmp #2; beq 0x1136a4), v3 item 2 at 0x1136f4 (cmp #2; beq 0x113630 = (1,3)). Not hooked: ADJ pop-up
  0x4fa0c, movie, snapshot 0x5dfa4 / restore 0x4f4bc,0x50f80,0x5036a (store/restore the mode byte only - fine).
  0x50f80 / 0x5036a are settings-snapshot restores, not commits. Shared map 0x17a3e9 (ADJ, movie) is NOT modified (only pools repointed).
- Generic hooks: table S = [cmap[0..8]][n][fallback cursor][0][ktab ptr]; normal + A/M share S8, scene S7 (list without MF).
  commit site: map lookup 'ldrb r0,[r1,r0]' -> nop, pool -> S, bl -> hook_commit(r0 cursor, r1 S). fill site rewritten in place:
  'ldr r1,=S; bl hook_load; b strb' + literal inside the freed stock mapping block. hook_dd / hook_dd_v3 (stock fallback via bx r3).
- Space: also neutered the **F adjust-command handler 0xb14e4** (letter dispatcher 0x48e92 is its only caller; no Ricoh/restore lrflect7
  uses F: Ricoh = U V W X only). Code 282 B in 0xb14ea..0xb1660; data in the old caves.
- Tests: emu_test.py (all menus, every cursor: commit word/mode + reopen) ALL OK A/B; emu_dropdown.py (normal/am/scene x saved x cursor)
  64/64, 64/64, 49/49 for A and B; 132 other-item draws per variant identical to stock; scene fill from 0x5009c keeps MF->AF.
- Not emulated: app key handler per variant (normal proved generic on HW; A/M and scene use the same engine 0x63xxx).

## HW 2026-12-25: v3 flashed — WORKS
- the owner: v3 (card/fw-snapmenu-A3, sha256 4be334fb...) flashed, menus look good. Test pair R0010464 (5M) / R0010465 (1M), 7.2 mm f/2.7:
  EXIF has no focus field (only undocumented Ricoh subdir values differ). Laplacian sharpness 465 vs 464: near bottle +19..39%,
  far drawer -13%, blinds -56% => focus really moves. Effect small at wide (~4 pulses 1m..5m); tele ~32 pulses for a clearer test.
- Camera state now: Ricoh branding (selector 0) + v3 snap firmware. Way back: card/fw-stock-1.12 + card/undo-to-dsc.
