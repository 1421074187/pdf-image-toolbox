# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files("customtkinter") + collect_data_files("tkinterdnd2")
a = Analysis(["main.py"], datas=datas)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="工具箱v1.3", console=False)
coll = COLLECT(exe, a.binaries, a.datas, name="工具箱v1.3")
