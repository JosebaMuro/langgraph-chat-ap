"""Punto de entrada: arranca el servidor LangGraph (en memoria) con el grafo del agente."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> None:
    from lgchat import config
    cfg = config.load()
    graph_file = Path(__file__).with_name("graph.py").resolve()
    # El servidor importa el grafo por ruta; el paquete lgchat debe ser importable.
    sys.path.insert(0, str(graph_file.parent.parent))
    # Estado del servidor (sqlite de la capa core) en la carpeta de datos del usuario.
    data_dir = config.config_dir() / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    os.chdir(data_dir)
    os.environ.setdefault("LANGGRAPH_NO_VERSION_CHECK", "true")
    os.environ.setdefault("LANGSMITH_TRACING", "false")
    print(f"[lgchat] Config: {config.config_path()}")
    print(f"[lgchat] Proveedor: {cfg['provider']}  Modelo: {cfg['model']}")
    print(f"[lgchat] Escuchando en http://{cfg['host']}:{cfg['port']}")

    from langgraph_api.cli import run_server
    run_server(
        host=cfg["host"],
        port=cfg["port"],
        reload=False,
        # Ruta de módulo (no de archivo): "C:\\...\\graph.py:graph" rompe en Windows por la letra de unidad.
        graphs={"agent": "lgchat.graph:graph"},
        open_browser=False,
        http={"cors": {"allow_origins": ["*"], "allow_methods": ["*"], "allow_headers": ["*"]}},
        server_level="WARNING",
    )


if __name__ == "__main__":
    main()
