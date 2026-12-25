# Ricoh firmware

`gx8-112.exe` is Ricoh's Caplio GX8 firmware updater version 1.12, kept here because Ricoh's download pages for
these old cameras come and go:

    sha256 d53ed193ddde9213a6a477bd5b821a175620aee79f101a667075d28c2b0c9bd2  gx8-112.exe

It is Ricoh's software, included unmodified. It is a self-extracting LHA archive. `release/gx8tool.py` unpacks it
by itself; for the developer build unpack it with:

    lha xw=gx8-112_extracted gx8-112.exe

The build uses `gx8-112_extracted/Caplio GX8 Update/Firmware rel 1.12/lrflect3` (main firmware) and `lrflect7`
(the header template for adjust files). Both selftests check that they are the expected files.
