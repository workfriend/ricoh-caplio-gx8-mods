# Ricoh firmware (dependency, not included)

Both parts are built from Ricoh's Caplio GX8 firmware updater version 1.12. It is Ricoh's software and is not part
of this repo. Get your own copy and put it here as `gx8-112.exe`. Every tool checks it before use:

    sha256 d53ed193ddde9213a6a477bd5b821a175620aee79f101a667075d28c2b0c9bd2  gx8-112.exe   (1,247,504 bytes)

Inside it (a self-extracting LHA archive), the files used are:

    sha256 ef4195792b6250e06b4b25bae6d4d7259f18d1b9047b7c9c9c06170ec4135f6d  lrflect3   (main firmware 1.12)
    sha256 033354508f3f51290e60cb321d3948c6a5ef3b61a775efc4b77e10bf181fdb6a  lrflect7   (adjust file, header template)

`release/gx8tool.py` unpacks it by itself. For the developer build unpack it with:

    lha xw=gx8-112_extracted gx8-112.exe

and the selftests (`tools/build_type5.py selftest`, `snapmenu/build.py selftest`) confirm the extracted files.
