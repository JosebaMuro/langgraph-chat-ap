# LangGraph Chat

Aplicación de chat con un agente [LangGraph](https://github.com/langchain-ai/langgraph) para **Windows**, **Linux** y **Android**.

- **Escritorio (Windows/Linux):** incluye el servidor del agente (LangGraph + Python, empaquetado con PyInstaller) y la interfaz de chat. No necesita instalar Python.
- **Android:** la interfaz de chat; se conecta por Wi‑Fi al servidor del PC.
- **Modelos:** Ollama (local, por defecto), o cualquier API compatible con OpenAI (OpenAI, LM Studio, OpenRouter, Groq…).

Descargas: pestaña **Releases**. Manuales: [`docs/`](docs/).

## Estructura

| Carpeta | Contenido |
|---|---|
| `server/` | Agente LangGraph (`lgchat/graph.py`), herramientas, configuración y receta PyInstaller |
| `src/` | Interfaz (fork de [agent-chat-ui](https://github.com/langchain-ai/agent-chat-ui), MIT) exportada como estática |
| `src-tauri/` | Envoltorio Tauri 2: arranca el servidor en escritorio y genera EXE, MSI, AppImage, deb y APK |
| `scripts/` | Instalador `.run` y ajustes del proyecto Android |
| `.github/workflows/build.yml` | Compila todo; al subir una etiqueta `v*` publica una release |

## Desarrollo rápido

```sh
cd server && pip install -r requirements.txt && python -m lgchat   # servidor en :2024
pnpm install && pnpm dev                                           # interfaz en :3000
```

Licencias: código propio y agent-chat-ui bajo MIT. El servidor empaquetado incluye `langgraph-api` (Elastic License 2.0).
