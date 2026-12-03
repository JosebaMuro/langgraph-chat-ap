---
title: "LangGraph Chat 1.0 — Manual técnico"
subtitle: "Arquitectura, compilación, empaquetado y mantenimiento"
date: "Diciembre de 2026"
lang: es
---

# 1. Resumen

| Dato | Valor |
|---|---|
| Repositorio | `github.com/JosebaMuro/langgraph-chat-ap` |
| Versión | 1.0.0 |
| Identificador | `com.josebamuro.langgraphchat` |
| Agente | LangGraph 1.2.25 (`StateGraph` con `MessagesState`, patrón ReAct) |
| Servidor | `langgraph-api` 0.19.3 en modo memoria (`langgraph-runtime-inmem`), el mismo que usa `langgraph dev` |
| Interfaz | Fork de `langchain-ai/agent-chat-ui` (Next.js 16.5, React 19, Tailwind), exportada como sitio estático |
| Envoltorio | Tauri 2 (Rust): Windows (NSIS y MSI), Linux (AppImage y deb) y Android (APK) |
| Empaquetado de Python | PyInstaller 6.22 (`--onedir`) |
| CI | GitHub Actions: `.github/workflows/build.yml` |

**Por qué hay un desarrollo propio.** `langchain-ai/langgraph` es una librería de Python para programar agentes: no tiene interfaz ni ejecutable. Para obtener una aplicación instalable se ha creado un agente de ejemplo sobre LangGraph, servido con el servidor oficial de LangGraph y con la interfaz oficial agent-chat-ui, todo empaquetado con Tauri.

# 2. Arquitectura

**Escritorio (Windows y Linux):**

1. Al arrancar, el proceso Tauri (`src-tauri/src/desktop.rs`) elige un puerto: 2024 si está libre, si no uno libre cualquiera. La variable `LGCHAT_PORT` lo fuerza.
2. Lanza el proceso hijo `lgchat-server`, el servidor PyInstaller incluido como recurso en `<recursos>/lgchat-server/`. Le pasa `LGCHAT_PORT`, oculta la consola en Windows (`CREATE_NO_WINDOW`) y redirige la salida a `servidor.log`.
3. Abre la ventana en `loading.html?port=N`. Esa página consulta `GET /ok` cada 0,7 s y, cuando el servidor responde, salta a `index.html?apiUrl=http://127.0.0.1:N&assistantId=agent`.
4. La interfaz usa `@langchain/langgraph-sdk` contra la API REST y de *streaming* del servidor (`/threads`, `/runs/stream`…).
5. Al cerrar la app (`RunEvent::Exit`) se cierra el stdin del hijo, lo que detiene el binario `core-server` porque se lanza con `-exit-on-stdin-close`, y después se mata el proceso Python.

**Android:**

- Es el mismo frontend estático, sin servidor. `tauri.android.conf.json` crea la ventana en `index.html` y vacía los recursos.
- Sin `apiUrl` en la URL, la interfaz muestra el formulario de conexión. Al enviarlo guarda `lgchat:apiUrl` y `lgchat:assistantId` en `localStorage`. En los arranques siguientes, un script en `<head>` (`src/app/layout.tsx`) recupera esos valores y los pone en la URL antes de que React la lea.
- Android bloquea por defecto el HTTP sin cifrar. `scripts/patch-android.py` activa `usesCleartextTraffic` para poder llegar a `http://IP-del-PC:2024`.

**Por qué el agente no corre en el móvil.** `langgraph-api` depende de un binario nativo (`langgraph-api-core-bin`) que solo se publica para Windows, macOS y Linux, además de un intérprete Python completo. No existe una compilación para Android.

## 2.1 Servidor (`server/`)

| Archivo | Función |
|---|---|
| `lgchat/config.py` | Lee `config.json` de `platformdirs.user_config_dir("LangGraphChat")` y lo crea con valores por defecto si no existe. Las variables `LGCHAT_*` tienen prioridad |
| `lgchat/graph.py` | El grafo: nodo `agente` (modelo con `bind_tools`) → `tools_condition` → `ToolNode` → vuelta al `agente`. Si el modelo falla, el error se devuelve como mensaje en vez de abortar el *run* |
| `lgchat/tools.py` | Herramientas `calculadora` (evaluador AST seguro, sin `eval`) y `fecha_hora` |
| `lgchat/__main__.py` | Cambia el directorio de trabajo a `<config>/data`, porque `core-server` crea ahí `.langgraph_api/core.sqlite`. Después llama a `langgraph_api.cli.run_server(...)` con el grafo `agent`, CORS abierto (`*`) y sin recarga |
| `run_server.py` | Punto de entrada de PyInstaller, con `freeze_support` |
| `lgchat-server.spec` | Receta de PyInstaller (ver 4.2) |
| `requirements.txt` | Versiones fijadas |

Variables de entorno: `LGCHAT_PROVIDER`, `LGCHAT_MODEL`, `LGCHAT_BASE_URL`, `LGCHAT_API_KEY`, `LGCHAT_TEMPERATURE`, `LGCHAT_SYSTEM_PROMPT`, `LGCHAT_HOST`, `LGCHAT_PORT` y `LGCHAT_CONFIG_DIR`.

Proveedores: `ollama` usa `ChatOllama`, `openai` usa `ChatOpenAI` (con `base_url` sirve para cualquier API compatible) y `demo` no tiene modelo y responde con instrucciones de configuración.

## 2.2 Interfaz (`src/`)

Cambios respecto a agent-chat-ui:

- `next.config.mjs`: `output: "export"`, imágenes sin optimizar y `trailingSlash`.
- Eliminada la ruta `src/app/api/[..._path]` (proxy hacia LangSmith), que no es compatible con la exportación estática.
- `src/providers/Stream.tsx`: textos en español y persistencia del servidor en `localStorage`.
- `src/app/layout.tsx`: título, `lang="es"` y el script que restaura el servidor guardado.
- `src/components/thread/*`: textos en español.
- `public/loading.html`: pantalla de espera del escritorio.
- Next.js subido a 16.5.0, porque la versión del fork tenía una vulnerabilidad conocida y el propio `next build` se negaba a compilar.

## 2.3 Envoltorio Tauri (`src-tauri/`)

| Archivo | Función |
|---|---|
| `src/lib.rs` | `run()` común. En escritorio hace el `setup` y para el servidor al salir. En móvil usa `mobile_entry_point` |
| `src/desktop.rs` | Puerto, lanzamiento del servidor, registro y ventana |
| `tauri.conf.json` | `frontendDist: ../out`, `csp: null` (la interfaz debe llegar a localhost y a IPs de la red local), el recurso `../server/dist/lgchat-server/` → `lgchat-server/`, NSIS para el usuario actual en español e inglés, WiX en `es-ES` y WebView2 con `downloadBootstrapper` |
| `tauri.android.conf.json` | Ventana `index.html`, sin recursos, `minSdkVersion 24` |
| `capabilities/default.json` | Solo `core:default`: la interfaz no usa ninguna API de Tauri |

`gen/android` no se guarda en git: se genera en CI con `tauri android init --ci` y se ajusta con `scripts/patch-android.py`.

# 3. Puertos y seguridad

| Puerto | Uso |
|---|---|
| 2024 (o uno libre) | API de LangGraph. Escucha en `127.0.0.1` por defecto y en `0.0.0.0` si `host` lo indica |
| Uno aleatorio en 127.0.0.1 | gRPC interno entre `langgraph-api` y `core-server` |
| 11434 | Ollama (externo) |

- El servidor no tiene autenticación (`auth noop`). Con `host: 0.0.0.0`, cualquier equipo de la LAN puede lanzar *runs*. Las herramientas son inocuas (sin archivos ni shell), pero sí se gastan tokens del proveedor. Si se necesita, `run_server(auth=...)` admite un manejador de autenticación propio de LangGraph.
- CORS está abierto (`*`) porque el origen varía entre plataformas (`tauri://localhost`, `http://tauri.localhost`, `http://localhost:3000` en desarrollo).
- La `api_key` se guarda en texto plano en `config.json`, en el perfil del usuario.

# 4. Compilación

## 4.1 Requisitos

- Python 3.12 (también se ha probado 3.13), Node.js 22 y pnpm 10, Rust estable (Tauri 2).
- **Linux:** `libwebkit2gtk-4.1-dev libayatana-appindicator3-dev librsvg2-dev patchelf libgtk-3-dev libssl-dev file`.
- **Windows:** Visual Studio Build Tools con C++ y WebView2. WiX y NSIS los descarga Tauri.
- **Android:** JDK 17, Android SDK y NDK 27.2.12479018, y los objetivos de Rust `aarch64-linux-android armv7-linux-androideabi x86_64-linux-android`.

## 4.2 Servidor

```sh
cd server
pip install -r requirements.txt
python -m lgchat                         # desarrollo
pyinstaller --noconfirm lgchat-server.spec
./dist/lgchat-server/lgchat-server       # binario congelado (~215 MB en Linux)
```

Detalles de la receta PyInstaller:

- `collect_all` de `langgraph_api`, `langgraph_runtime_inmem`, `langgraph_api_core_bin` (incluye el ejecutable nativo `core-server`), `langgraph_license`, `langgraph`, `langchain_ollama`, `langchain_openai` y `tiktoken`.
- `openapi.json`: `langgraph_api/validation.py` lo lee de `<site-packages>/openapi.json`, un nivel por encima del paquete. Se copia a la raíz del bundle. Sin él, el servidor congelado falla al arrancar.
- El grafo se registra como módulo (`lgchat.graph:graph`), no como ruta de archivo: en Windows la letra de unidad (`C:`) rompe el formato `archivo:variable`.
- El aviso `MCP endpoint disabled` en el registro es normal: no se incluye el SDK de MCP.

## 4.3 Interfaz y escritorio

```sh
pnpm install
pnpm dev                 # interfaz en http://localhost:3000 (pide el servidor)
pnpm tauri dev           # app de escritorio en desarrollo (usa server/dist si existe)
pnpm tauri build         # instaladores en src-tauri/target/release/bundle/
```

Linux, instalador `.run`:

```sh
sh scripts/make-run.sh "src-tauri/target/release/bundle/appimage/LangGraph Chat_1.0.0_amd64.AppImage" \
   src-tauri/icons/icon.png LangGraph-Chat_1.0.0_amd64.run
```

El `.run` es un script POSIX seguido de un `tar.gz`. Comprueba que el sistema sea x86_64, instala en `~/.local/share/langgraph-chat`, crea el enlace `~/.local/bin/langgraph-chat` y el `.desktop`, avisa si falta libfuse2 y admite `--uninstall`.

## 4.4 Android

```sh
export ANDROID_HOME=~/Android/Sdk NDK_HOME=$ANDROID_HOME/ndk/27.2.12479018
pnpm tauri android init --ci
python3 scripts/patch-android.py src-tauri/gen/android
# firma: src-tauri/gen/android/keystore.properties con keyAlias, password y storeFile
pnpm tauri android build --apk --target aarch64 --target armv7 --target x86_64
# → src-tauri/gen/android/app/build/outputs/apk/universal/release/app-universal-release.apk
```

# 5. Integración continua

`build.yml` se ejecuta en cada *push* a `main`, en las etiquetas `v*` y a mano (*Run workflow*):

| Job | Runner | Pasos | Artefacto |
|---|---|---|---|
| `desktop (linux)` | ubuntu-22.04 | Dependencias → PyInstaller → prueba de humo (`/ok` y `/runs/wait` en modo demo) → `tauri build` → `.run` | AppImage, deb, run |
| `desktop (windows)` | windows-latest | PyInstaller → prueba de humo → `tauri build` | EXE (NSIS) y MSI |
| `android` | ubuntu-22.04 | NDK → `tauri android init` → parche → keystore → `tauri android build` | APK universal |
| `release` | ubuntu-latest | Solo con etiqueta `v*` o *push* a la rama `release`: junta los artefactos, crea `SHA256SUMS.txt` y publica la *Release* | — |

Se compila en ubuntu-22.04 para que el AppImage funcione en distribuciones con glibc 2.35 o anterior.

**Publicar una versión nueva:**

1. Sube la versión en `package.json`, `src-tauri/tauri.conf.json`, `src-tauri/Cargo.toml` y `server/lgchat/__init__.py`, y actualiza los nombres de archivo en `build.yml`.
2. Publica con `git push origin main:release` (crea la etiqueta `v<versión de package.json>`), subiendo una etiqueta (`git tag v1.0.1 && git push origin v1.0.1`) o creando la *Release* `v1.0.1` desde la web de GitHub.
3. Los paquetes aparecen en *Releases* en unos 30 minutos.

## 5.1 Firma del APK

Un APK solo se puede actualizar encima de otro si los dos están firmados con la **misma clave**. El workflow usa dos secretos del repositorio:

| Secreto | Contenido |
|---|---|
| `ANDROID_KEYSTORE_B64` | El keystore `release.jks` en base64 (`base64 -w0 release.jks`) |
| `ANDROID_KEYSTORE_PASSWORD` | Su contraseña (alias `langgraphchat`) |

Se configuran en GitHub → *Settings* → *Secrets and variables* → *Actions*. Si no existen, el workflow genera una clave temporal en cada ejecución y avisa: ese APK funciona, pero el siguiente no se podrá instalar encima sin desinstalar antes. Con esta entrega va un keystore permanente (`release.jks` y su contraseña): **guárdalo en un sitio seguro**, porque si se pierde no se pueden publicar actualizaciones compatibles.

## 5.2 Firma en Windows

Los instaladores no llevan firma Authenticode, por eso aparece SmartScreen. Para firmarlos hace falta un certificado de firma de código (o un servicio como Azure Trusted Signing o SignPath) y configurar `bundle.windows.certificateThumbprint` o `signCommand` en `tauri.conf.json`.

# 6. Ampliar el agente

- **Nuevas herramientas:** añade una función con `@tool` en `lgchat/tools.py` y súmala a `TOOLS`. El modelo las ve automáticamente.
- **Otro grafo:** cualquier grafo compilado con clave `messages` sirve. Cambia `graphs={"agent": ...}` en `__main__.py`; se pueden registrar varios y elegirlos en la interfaz con `assistantId`.
- **Persistencia del historial:** el servidor en memoria guarda los hilos mientras corre. Para conservarlos entre reinicios habría que usar un *checkpointer* persistente, o `langgraph-api` con Postgres (`runtime_edition="postgres"`).
- **Interrupciones humanas (*human-in-the-loop*):** la interfaz ya incluye la bandeja de interrupciones (`agent-inbox`) de agent-chat-ui.

# 7. Verificación realizada

- Servidor en Python y binario PyInstaller en Linux: `GET /ok` responde `{"ok":true}`, y `POST /runs/wait` ejecuta el grafo y devuelve la respuesta.
- CORS: `OPTIONS` con origen `http://tauri.localhost` devuelve `Access-Control-Allow-Origin: *`.
- Interfaz estática servida por HTTP más el servidor congelado, en Chromium (Playwright): envío de un mensaje y respuesta del agente en pantalla. El formulario de conexión recuerda el servidor tras recargar la página.
- `scripts/make-run.sh`: probado generando un `.run`, instalándolo en un HOME temporal (binario, acceso directo e icono) y desinstalándolo.
- Windows y Android se compilan y prueban en GitHub Actions: en Windows con la misma prueba de humo del servidor. La app de Android no se ha probado en un dispositivo real.

# 8. Licencias

| Componente | Licencia |
|---|---|
| Código de este repositorio y agent-chat-ui | MIT |
| LangGraph, langchain-core y las integraciones | MIT |
| `langgraph-api`, `langgraph-runtime-inmem` y `langgraph-api-core-bin` | Elastic License 2.0: se permite usarlos y redistribuirlos, pero no ofrecerlos a terceros como servicio gestionado |
| Tauri | MIT / Apache‑2.0 |
