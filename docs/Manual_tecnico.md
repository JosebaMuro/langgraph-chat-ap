---
title: "LangGraph Chat 1.1 — Manual técnico"
subtitle: "Arquitectura, compilación, empaquetado y mantenimiento"
date: "Diciembre de 2026"
lang: es
---

# 1. Resumen

| Dato | Valor |
|---|---|
| Repositorio | `github.com/JosebaMuro/langgraph-chat-ap` |
| Versión | 1.1.0 |
| Identificador | `com.josebamuro.langgraphchat` |
| Agente | LangGraph 1.2.25 (`StateGraph` con `MessagesState`, patrón ReAct) |
| Servidor | `langgraph-api` 0.19.3 en modo memoria (`langgraph-runtime-inmem`), el mismo que usa `langgraph dev` |
| Interfaz | Fork de `langchain-ai/agent-chat-ui` (Next.js 16.5, React 19, Tailwind), exportada como sitio estático |
| Envoltorio | Tauri 2 (Rust): Windows (NSIS y MSI), Linux (AppImage y deb) y Android (APK) |
| Agente en Android | LangGraph.js (`@langchain/langgraph` 1.x) servido con `@langchain/langgraph-api` 1.9 (`createEmbedServer`), sobre Node.js 22 de Termux |
| Modelo en Android | FreeLLMAPI v0.16.51 (github.com/tashfeenahmed/freellmapi, MIT) integrado en el APK, modo escritorio con `node:sqlite` |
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

**Android (autónomo, desde 1.1):**

El APK lleva dentro tres programas que Android ejecuta como procesos hijos de la app. Es la técnica del proyecto Herrero (github.com/JosebaMuro/Herrero), del mismo autor:

| Pieza | Dónde va en el APK | Qué es |
|---|---|---|
| Node.js 22 | `lib/arm64-v8a/libnode.so` y sus bibliotecas renombradas a `lib*.so` | El binario `node` del paquete `nodejs-lts` de Termux |
| FreeLLMAPI | dentro de `lib/arm64-v8a/libfreellmapi_app.so` (un zip) | Servidor compilado, panel web y dependencias |
| Agente | dentro del mismo zip, en `agent/agent.mjs` | `mobile-agent/` empaquetado con esbuild en un solo archivo |

Desde Android 10 una app no puede ejecutar archivos que haya escrito ella (W^X): solo los que el instalador extrae de `lib/<abi>/` y se llamen `lib*.so`. Por eso `node` viaja como `libnode.so` y el manifiesto lleva `extractNativeLibs="true"` (más `useLegacyPackaging` en Gradle). `scripts/android/android_node.py` busca de forma transitiva las bibliotecas que pide `node` (`DT_NEEDED`), les da nombres `lib*.so` (`libssl.so.3` → `libssl3.so`) y reescribe esos nombres dentro de los ELF en su sitio, sin mover nada, porque el nombre nuevo nunca es más largo.

Arranque (`android-extra/`, copiado al proyecto generado por `scripts/patch-android.py`):

1. `MainActivity` (hereda de `TauriActivity`) arranca `LgChatService` y pide el permiso de notificaciones (Android 13+) y la exención de la optimización de batería (`ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`).
2. `LgChatService` es un servicio en primer plano de tipo `specialUse` con notificación fija, `START_STICKY` y un *wake lock* parcial. La primera vez, o tras actualizar (marca: tamaño del paquete y `lastUpdateTime`), descomprime el zip en `files/pack/`.
3. Lanza dos procesos con `libnode.so` y los vigila: si uno termina, lo vuelve a lanzar con espera creciente (2 s a 60 s). Si el puerto ya está ocupado (un proceso anterior sigue vivo), no lanza otro.
   - FreeLLMAPI: `app/server/dist/index.js` en `127.0.0.1:3001`, con `FREEAPI_DESKTOP=1`, `ENCRYPTION_KEY` (64 hex, en `files/data/encryption.key`), `FREEAPI_DB_PATH` y `FREEAPI_ENV_PATH` en `files/data/`.
   - Agente: `agent/agent.mjs` en `127.0.0.1:2024`, con `FREELLMAPI_URL=http://127.0.0.1:3001`.
   - Comunes: `LD_LIBRARY_PATH` = carpeta de bibliotecas nativas, `SSL_CERT_FILE` y `NODE_EXTRA_CA_CERTS` = `cert.pem` de Termux, `OPENSSL_CONF` vacío, `HOME`, `TMPDIR`.
   - Registros en `files/logs/freellmapi.log` y `files/logs/agente.log` (se vacían al pasar de 2 MB).
4. `BootReceiver` (`BOOT_COMPLETED`, `MY_PACKAGE_REPLACED`, `QUICKBOOT_POWERON`) arranca el servicio al encender o actualizar. Arrancar un servicio en primer plano desde `BOOT_COMPLETED` está permitido para el tipo `specialUse` también en Android 15.
5. La ventana abre `loading.html?port=2024&movil=1`, que espera a `GET /ok` del agente y salta a `index.html?apiUrl=http://127.0.0.1:2024&assistantId=agent`.

El agente obtiene la clave unificada de FreeLLMAPI él solo (`POST /api/auth/desktop-session` y `GET /api/settings/api-key`, que en modo escritorio solo se conceden a peticiones desde el propio equipo) y usa el modelo `auto` por la API compatible con OpenAI (`/v1`). El panel de FreeLLMAPI (`http://127.0.0.1:3001/`) se abre en la misma WebView con el botón de la llave; el botón atrás de Android vuelve al chat.

**Modo PC (opcional):** en `loading.html`, *Usar el agente de mi PC* guarda `lgchat:modo=pc` en `localStorage` y abre el formulario de conexión. Un script en `<head>` (`src/app/layout.tsx`) recupera el servidor guardado. *Usar el agente del móvil* vuelve a `modo=local`. Android bloquea por defecto el HTTP sin cifrar; `scripts/patch-android.py` activa `usesCleartextTraffic`.

**Por qué el agente de Android no es el de Python.** `langgraph-api` (Python) depende de un binario nativo (`langgraph-api-core-bin`) que solo se publica para Windows, macOS y Linux. LangGraph.js, en cambio, es JavaScript puro y corre en el Node.js de Termux. `mobile-agent/` replica el grafo y las herramientas del servidor de Python.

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

## 2.2 Agente de Android (`mobile-agent/`)

| Archivo | Función |
|---|---|
| `src/graph.mjs` | Mismo grafo que en Python: nodo `agente` (`ChatOpenAI` contra FreeLLMAPI, modelo `LGCHAT_MODEL` o `auto`) → `toolsCondition` → `ToolNode`. Los errores del modelo se devuelven como mensaje con instrucciones |
| `src/tools.mjs` | `calculadora` (analizador propio, sin `eval`) y `fecha_hora` |
| `src/freellmapi.mjs` | Obtiene y guarda en memoria la clave unificada de FreeLLMAPI (o usa `FREELLMAPI_KEY`) |
| `src/threads.mjs` | Almacén de hilos en memoria (búsqueda, metadatos y paginación) que pide `createEmbedServer` |
| `src/server.mjs` | Hono + `@hono/node-server`: `/ok`, `/info` y las rutas de LangGraph (`/threads`, `/runs/stream`…) de `createEmbedServer`, con CORS abierto |
| `build.mjs` | esbuild a un único `dist/agent.mjs` (unos 5 MB). Sustituye la comprobación de versiones de `langgraph-api`, que lee un `package.json` que no existe en el paquete |
| `test/` | Pruebas con un modelo OpenAI simulado: conversación y uso de la calculadora, sobre el código fuente y sobre el paquete |

```sh
cd mobile-agent && npm ci && npm test && npm run bundle && AGENT_ENTRY=dist/agent.mjs npm test
```

`createEmbedServer` no ofrece `/runs/wait`; la interfaz solo usa `/runs/stream`.

## 2.3 Interfaz (`src/`)

Cambios respecto a agent-chat-ui:

- `next.config.mjs`: `output: "export"`, imágenes sin optimizar y `trailingSlash`.
- Eliminada la ruta `src/app/api/[..._path]` (proxy hacia LangSmith), que no es compatible con la exportación estática.
- `src/providers/Stream.tsx`: textos en español y persistencia del servidor en `localStorage`.
- `src/app/layout.tsx`: título, `lang="es"` y el script que restaura el servidor guardado.
- `src/components/thread/*`: textos en español.
- `public/loading.html`: pantalla de espera (escritorio y Android, con `movil=1`).
- `src/components/thread/index.tsx`: en Android, botón de la llave hacia el panel de FreeLLMAPI.
- Next.js subido a 16.5.0, porque la versión del fork tenía una vulnerabilidad conocida y el propio `next build` se negaba a compilar.

## 2.4 Envoltorio Tauri (`src-tauri/`)

| Archivo | Función |
|---|---|
| `src/lib.rs` | `run()` común. En escritorio hace el `setup` y para el servidor al salir. En móvil usa `mobile_entry_point` |
| `src/desktop.rs` | Puerto, lanzamiento del servidor, registro y ventana |
| `tauri.conf.json` | `frontendDist: ../out`, `csp: null` (la interfaz debe llegar a localhost y a IPs de la red local), el recurso `../server/dist/lgchat-server/` → `lgchat-server/`, NSIS para el usuario actual en español e inglés, WiX en `es-ES` y WebView2 con `downloadBootstrapper` |
| `tauri.android.conf.json` | Ventana `loading.html?port=2024&movil=1`, sin recursos, `minSdkVersion 24` |
| `capabilities/default.json` | Solo `core:default`: la interfaz no usa ninguna API de Tauri |

`gen/android` no se guarda en git: se genera en CI con `tauri android init --ci` y se ajusta con `scripts/patch-android.py`, que además copia `android-extra/*.kt`, añade al manifiesto los permisos (`FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_SPECIAL_USE`, `POST_NOTIFICATIONS`, `RECEIVE_BOOT_COMPLETED`, `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`, `WAKE_LOCK`), el servicio y el receptor, y activa `useLegacyPackaging`. Es idempotente.

# 3. Puertos y seguridad

| Puerto | Uso |
|---|---|
| 2024 (o uno libre) | API de LangGraph. Escucha en `127.0.0.1` por defecto y en `0.0.0.0` si `host` lo indica |
| Uno aleatorio en 127.0.0.1 | gRPC interno entre `langgraph-api` y `core-server` |
| 11434 | Ollama (externo) |
| 2024 y 3001 en el móvil | Agente y FreeLLMAPI de Android, solo en `127.0.0.1` |

- El servidor no tiene autenticación (`auth noop`). Con `host: 0.0.0.0`, cualquier equipo de la LAN puede lanzar *runs*. Las herramientas son inocuas (sin archivos ni shell), pero sí se gastan tokens del proveedor. Si se necesita, `run_server(auth=...)` admite un manejador de autenticación propio de LangGraph.
- CORS está abierto (`*`) porque el origen varía entre plataformas (`tauri://localhost`, `http://tauri.localhost`, `http://localhost:3000` en desarrollo).
- La `api_key` se guarda en texto plano en `config.json`, en el perfil del usuario.
- En Android, el agente y FreeLLMAPI escuchan solo en `127.0.0.1`: otras apps del mismo móvil podrían usarlos, pero no otros equipos. Las claves de proveedor se guardan cifradas con `ENCRYPTION_KEY` dentro del almacenamiento privado de la app.

# 4. Compilación

## 4.1 Requisitos

- Python 3.12 (también se ha probado 3.13), Node.js 22 y pnpm 10, Rust estable (Tauri 2).
- **Linux:** `libwebkit2gtk-4.1-dev libayatana-appindicator3-dev librsvg2-dev patchelf libgtk-3-dev libssl-dev file`.
- **Windows:** Visual Studio Build Tools con C++ y WebView2. WiX y NSIS los descarga Tauri.
- **Android:** JDK 17, Android SDK y NDK 27.2.12479018, el objetivo de Rust `aarch64-linux-android` (y `x86_64-linux-android` para el APK de prueba), Python con `zstandard`, `git` y `curl`.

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
sh scripts/make-run.sh "src-tauri/target/release/bundle/appimage/LangGraph Chat_1.1.0_amd64.AppImage" \
   src-tauri/icons/icon.png LangGraph-Chat_1.1.0_amd64.run
```

El `.run` es un script POSIX seguido de un `tar.gz`. Comprueba que el sistema sea x86_64, instala en `~/.local/share/langgraph-chat`, crea el enlace `~/.local/bin/langgraph-chat` y el `.desktop`, avisa si falta libfuse2 y admite `--uninstall`.

## 4.4 Android

```sh
export ANDROID_HOME=~/Android/Sdk NDK_HOME=$ANDROID_HOME/ndk/27.2.12479018
pnpm tauri android init --ci
python3 scripts/patch-android.py src-tauri/gen/android
# agente
(cd mobile-agent && npm ci && npm run bundle)
# FreeLLMAPI y Node.js de Termux
scripts/android/bundle_freellmapi.sh android-arm64 build/fl-android
pip install zstandard
J=src-tauri/gen/android/app/src/main/jniLibs/arm64-v8a
python3 scripts/android/termux_fetch.py build/termux nodejs-lts ca-certificates
python3 scripts/android/android_node.py build/termux $J
python3 scripts/android/android_node.py --pack build/fl-android/freellmapi \
        build/termux/usr/etc/tls/cert.pem mobile-agent/dist/agent.mjs $J/libfreellmapi_app.so
# firma: src-tauri/gen/android/keystore.properties con keyAlias, password y storeFile
pnpm tauri android build --apk --target aarch64
# → src-tauri/gen/android/app/build/outputs/apk/universal/release/app-universal-release.apk
```

Solo se compila para arm64, porque es la arquitectura de casi todos los móviles desde 2017. Para un emulador x86_64 se repite con `TERMUX_ARCH=x86_64` y `--target x86_64` (lo hace el CI).

| Script | Función |
|---|---|
| `scripts/android/termux_fetch.py` | Descarga del repositorio de Termux los paquetes `.deb` pedidos y sus dependencias, y los descomprime (`TERMUX_ARCH`, por defecto `aarch64`) |
| `scripts/android/android_node.py` | Pasa `node` y sus bibliotecas a `jniLibs` con nombres `lib*.so`; con `--pack` crea el zip `libfreellmapi_app.so` |
| `scripts/android/bundle_freellmapi.sh` | Clona FreeLLMAPI en la versión fijada (`FREELLMAPI_REF`, por defecto v0.16.51), lo compila e instala sus dependencias de producción para Android |
| `scripts/android/emulator_test.sh` | Prueba en emulador (sección 5) |

**Actualizar FreeLLMAPI:** cambia `FREELLMAPI_REF` en `bundle_freellmapi.sh`. Necesita Node 22.13 o posterior (`node:sqlite`); el de Termux lo cumple.

# 5. Integración continua

`build.yml` se ejecuta en cada *push* a `main`, en las etiquetas `v*` y a mano (*Run workflow*):

| Job | Runner | Pasos | Artefacto |
|---|---|---|---|
| `desktop (linux)` | ubuntu-22.04 | Dependencias → PyInstaller → prueba de humo (`/ok` y `/runs/wait` en modo demo) → `tauri build` → `.run` | AppImage, deb, run |
| `desktop (windows)` | windows-latest | PyInstaller → prueba de humo → `tauri build` | EXE (NSIS) y MSI |
| `android` | ubuntu-22.04 | NDK → `tauri android init` → parche → pruebas y paquete del agente → FreeLLMAPI → Node.js de Termux → keystore → `tauri android build` (arm64) con comprobación de permisos y archivos → APK de prueba x86_64 | APK arm64 |
| `android-emulador` | ubuntu-latest (KVM) | Emulador Android 14 x86_64: instala el APK de prueba, comprueba que arrancan FreeLLMAPI y el agente, que el agente responde a través de FreeLLMAPI y que el servicio está en primer plano. Reinicia el emulador y comprueba que todo vuelve a arrancar solo | Capturas de pantalla |
| `release` | ubuntu-latest | Solo con etiqueta `v*` o *push* a la rama `release`: junta los artefactos, crea `SHA256SUMS.txt` y publica la *Release* | — |

Se compila en ubuntu-22.04 para que el AppImage funcione en distribuciones con glibc 2.35 o anterior.

**Publicar una versión nueva:**

1. Sube la versión en `package.json`, `src-tauri/tauri.conf.json`, `src-tauri/Cargo.toml`, `server/lgchat/__init__.py` y `mobile-agent/package.json`. Los nombres de archivo de `build.yml` salen de `package.json`.
2. Publica con `git push origin main:release` (crea la etiqueta `v<versión de package.json>`), subiendo una etiqueta (`git tag v1.1.1 && git push origin v1.1.1`) o creando la *Release* `v1.1.1` desde la web de GitHub.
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

- **Nuevas herramientas:** añade una función con `@tool` en `lgchat/tools.py` y súmala a `TOOLS`. El modelo las ve automáticamente. Para Android, añádela también en `mobile-agent/src/tools.mjs`.
- **Otro grafo:** cualquier grafo compilado con clave `messages` sirve. Cambia `graphs={"agent": ...}` en `__main__.py`; se pueden registrar varios y elegirlos en la interfaz con `assistantId`.
- **Persistencia del historial:** el servidor en memoria guarda los hilos mientras corre. Para conservarlos entre reinicios habría que usar un *checkpointer* persistente, o `langgraph-api` con Postgres (`runtime_edition="postgres"`).
- **Interrupciones humanas (*human-in-the-loop*):** la interfaz ya incluye la bandeja de interrupciones (`agent-inbox`) de agent-chat-ui.

# 7. Verificación realizada

- Servidor en Python y binario PyInstaller en Linux: `GET /ok` responde `{"ok":true}`, y `POST /runs/wait` ejecuta el grafo y devuelve la respuesta.
- CORS: `OPTIONS` con origen `http://tauri.localhost` devuelve `Access-Control-Allow-Origin: *`.
- Interfaz estática servida por HTTP más el servidor congelado, en Chromium (Playwright): envío de un mensaje y respuesta del agente en pantalla. El formulario de conexión recuerda el servidor tras recargar la página.
- `scripts/make-run.sh`: probado generando un `.run`, instalándolo en un HOME temporal (binario, acceso directo e icono) y desinstalándolo.
- Windows y Android se compilan y prueban en GitHub Actions: en Windows con la misma prueba de humo del servidor; en Android con la prueba en emulador descrita en la sección 5.
- Agente de Android: pruebas de `mobile-agent` (conversación y calculadora) y cadena completa en Linux con el mismo paquete que lleva el APK (zip descomprimido, FreeLLMAPI con `node:sqlite` simulando `process.platform = "android"`, agente sin `node_modules`): el agente obtiene la clave de FreeLLMAPI y devuelve su respuesta.
- La app de Android no se ha probado en un móvil físico: el emulador es x86_64 y el APK publicado es arm64.

# 8. Licencias

| Componente | Licencia |
|---|---|
| Código de este repositorio y agent-chat-ui | MIT |
| LangGraph, langchain-core y las integraciones | MIT |
| `langgraph-api`, `langgraph-runtime-inmem` y `langgraph-api-core-bin` | Elastic License 2.0: se permite usarlos y redistribuirlos, pero no ofrecerlos a terceros como servicio gestionado |
| Tauri | MIT / Apache‑2.0 |
| LangGraph.js y `@langchain/langgraph-api` | MIT |
| FreeLLMAPI | MIT |
| Node.js y los paquetes de Termux | MIT (Node.js) y las licencias de cada biblioteca (OpenSSL: Apache‑2.0; ICU, zlib, c-ares, libuv, nghttp2…: licencias permisivas) |
