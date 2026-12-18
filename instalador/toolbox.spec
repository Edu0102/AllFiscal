# PyInstaller onedir, sem console. Rodar da raiz do repositório:
#   .venv\Scripts\pyinstaller instalador\toolbox.spec --noconfirm
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

datas = collect_data_files("toolbox", includes=["web/templates/*", "web/static/**/*", "dados/*.json"])

a = Analysis(
    ["iniciar.py"],
    pathex=[".."],
    datas=datas,
    hiddenimports=collect_submodules("uvicorn") + ["pystray._win32"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="ToolboxFiscal", console=False)
coll = COLLECT(exe, a.binaries, a.datas, name="ToolboxFiscal")
