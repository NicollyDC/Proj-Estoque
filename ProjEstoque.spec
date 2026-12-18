# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

root = Path(SPECPATH)
a = Analysis([str(root/"main.py")], pathex=[str(root)], binaries=[], datas=[],
             hiddenimports=[], excludes=["tkinter", "_tkinter", "PIL"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="ProjEstoque",
          console=False, upx=False, icon=str(root/"apresentacao/assets/brasao-hotel.ico"))
coll = COLLECT(exe, a.binaries, a.datas, name="ProjEstoque", upx=False)
