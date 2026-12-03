# -*- mode: python ; coding: utf-8 -*-
# PyInstaller: empaqueta el servidor LangGraph (lgchat) en una carpeta autónoma.
# Uso:  pyinstaller --noconfirm lgchat-server.spec
import os
import pathlib
os.environ.setdefault("LANGGRAPH_RUNTIME_EDITION", "inmem")  # necesario para recoger langgraph_api.api
import langgraph_api
from PyInstaller.utils.hooks import collect_all, collect_submodules, copy_metadata

datas = [("lgchat", "lgchat")]
# langgraph_api lee <site-packages>/openapi.json (un nivel por encima del paquete).
datas.append((str(pathlib.Path(langgraph_api.__file__).parent.parent / "openapi.json"), "."))
binaries, hiddenimports = [], []
for pkg in ("langgraph_api", "langgraph_runtime_inmem", "langgraph_api_core_bin", "langgraph_license",
            "langgraph", "langchain_ollama", "langchain_openai", "tiktoken", "tiktoken_ext"):
    try:
        d, b, h = collect_all(pkg)
    except Exception:
        continue
    datas += d; binaries += b; hiddenimports += h
hiddenimports += collect_submodules("langchain_core") + collect_submodules("lgchat")
for dist in ("langgraph-api", "langgraph", "langchain-core", "langgraph-runtime-inmem"):
    datas += copy_metadata(dist)

a = Analysis(["run_server.py"], pathex=["."], binaries=binaries, datas=datas,
             hiddenimports=hiddenimports, noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="lgchat-server", console=True,
          upx=False)
coll = COLLECT(exe, a.binaries, a.datas, name="lgchat-server", upx=False)
