# Reverse-engineering helpers

Quick scanners over the GX8 1.12 payload (`gx8112.bin` = `lrflect3` minus its 0x200-byte header; base 0x1c000, big-endian Thumb).

| Script | Usage | Finds |
|---|---|---|
| `ldrref.py` | `ldrref.py gx8112.bin ADDR...` | `ldr rX, [pc, #n]` loads of the literal at ADDR |
| `adrref.py` | `adrref.py gx8112.bin LO HI` | `adr` instructions pointing into LO..HI |
| `callers.py` | `callers.py ADDR` (reads ./gx8112.bin) | `bl` calls to ADDR |
| `xref.py` | `xref.py VALUE` (reads ./gx8112.bin) | aligned literal words equal to VALUE |

Disassembly: `arm-none-eabi-objdump -D -b binary -marm -EB -Mforce-thumb --adjust-vma=0x1c000 gx8112.bin`.
