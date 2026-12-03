---
title: "LangGraph Chat 1.1 — Manual de usuario"
subtitle: "Windows · Linux · Android"
date: "Diciembre de 2026"
lang: es
---

# 1. Qué es LangGraph Chat

LangGraph Chat es una aplicación para conversar con un **agente de inteligencia artificial** construido con LangGraph, la librería de LangChain para crear agentes.

El agente:

- responde usando el **modelo de lenguaje que tú elijas**: uno local con Ollama (gratis y privado) o uno en la nube compatible con la API de OpenAI;
- puede usar **herramientas**: una calculadora exacta y la fecha y hora del equipo;
- guarda tus conversaciones mientras la aplicación está abierta y las muestra en el **historial**.

Hay tres versiones:

| Versión | Qué incluye |
|---|---|
| **Windows** (EXE o MSI) | La aplicación completa: interfaz y servidor del agente |
| **Linux** (AppImage, .run o .deb) | La aplicación completa: interfaz y servidor del agente |
| **Android** (APK) | La aplicación completa y **autónoma**: interfaz, agente y FreeLLMAPI dentro del móvil, sin PC. También puede conectarse al servidor de tu PC |

En Android, el agente usa **FreeLLMAPI**, que va integrado en la app: reparte tus peticiones entre muchos proveedores de IA con plan gratuito (OpenRouter, Groq, Gemini, Mistral…). Solo tienes que añadir la clave de al menos uno. La app se queda funcionando en segundo plano y arranca sola al encender el teléfono.

# 2. Requisitos

| Plataforma | Requisitos |
|---|---|
| Windows | Windows 10 u 11 de 64 bits, 4 GB de RAM, unos 600 MB de disco |
| Linux | Distribución x86_64 con escritorio gráfico (Ubuntu 22.04 o posterior, Fedora 38 o posterior…), 4 GB de RAM |
| Android | Android 7.0 o superior, de 64 bits (ARM64: casi todos los móviles desde 2017), unos 150 MB libres y conexión a internet. Para usar el agente del PC, la misma red Wi‑Fi |
| Modelo (escritorio) | **Ollama** instalado (<https://ollama.com>) con un modelo descargado, **o** una clave de API de OpenAI o de un servicio compatible |

Para usar modelos locales con soltura conviene tener 16 GB de RAM o una tarjeta gráfica con 8 GB de VRAM. Para el agente se recomiendan modelos que sepan usar herramientas, como `llama3.1:8b`, `qwen3:8b` o `mistral-nemo`.

# 3. Instalación

## 3.1 Windows

1. Ejecuta `LangGraph Chat_1.1.0_x64-setup.exe` (instalación para tu usuario, recomendado) o `LangGraph Chat_1.1.0_x64_es-ES.msi` (instalación para todo el equipo).
2. Si aparece el aviso azul **"Windows protegió tu PC"**, pulsa **Más información** y después **Ejecutar de todas formas**. Sale porque el instalador no lleva certificado de firma de código.
3. Si falta el componente WebView2 de Microsoft, el instalador lo descarga solo.
4. Abre **LangGraph Chat** desde el menú Inicio.

Para desinstalar: Configuración → Aplicaciones → LangGraph Chat → Desinstalar.

## 3.2 Linux

**Opción A, instalador `.run`** (recomendado; no necesita `sudo`):

```sh
sh LangGraph-Chat_1.1.0_amd64.run
```

Instala la app en `~/.local/share/langgraph-chat/`, crea el comando `langgraph-chat` y un acceso en el menú de aplicaciones. Para desinstalar: `sh LangGraph-Chat_1.1.0_amd64.run --uninstall`.

**Opción B, AppImage portátil:**

```sh
chmod +x "LangGraph Chat_1.1.0_amd64.AppImage"
./"LangGraph Chat_1.1.0_amd64.AppImage"
```

**Opción C, paquete .deb** (Debian, Ubuntu, Mint): `sudo apt install ./LangGraph\ Chat_1.1.0_amd64.deb`

El AppImage y el `.run` necesitan **libfuse2**:

- Ubuntu 24.04 o posterior: `sudo apt install libfuse2t64`
- Ubuntu 22.04 y Debian: `sudo apt install libfuse2`
- Fedora: `sudo dnf install fuse-libs`

Si no puedes instalarla, arranca la app con `--appimage-extract-and-run`.

## 3.3 Android

1. Pasa `LangGraph-Chat_1.1.0_android.apk` al móvil o descárgalo directamente desde la página de *Releases*.
2. Ábrelo. Android pedirá permiso para **instalar aplicaciones de origen desconocido**: concédelo para esa app (el navegador o el gestor de archivos).
3. Si Play Protect avisa, elige **Instalar de todas formas**.
4. Si tenías instalada la versión 1.0.0, desinstálala antes: se firmó con otra clave y Android no deja instalar encima.

# 4. Configurar el modelo (escritorio)

La primera vez que arranca, la app crea el archivo de configuración `config.json`:

| Sistema | Ruta |
|---|---|
| Windows | `%LOCALAPPDATA%\LangGraphChat\config.json` (por ejemplo `C:\Users\Ana\AppData\Local\LangGraphChat\config.json`) |
| Linux | `~/.config/LangGraphChat/config.json` |

Ábrelo con cualquier editor de texto (el Bloc de notas sirve). Contenido por defecto:

```json
{
  "provider": "ollama",
  "model": "llama3.1:8b",
  "base_url": "",
  "api_key": "",
  "temperature": 0.3,
  "system_prompt": "Eres un asistente útil. Responde en el idioma del usuario. ...",
  "host": "127.0.0.1",
  "port": 2024
}
```

| Campo | Significado |
|---|---|
| `provider` | `ollama` (local), `openai` (OpenAI o cualquier API compatible) o `demo` (sin modelo: solo comprueba que la app funciona) |
| `model` | Nombre del modelo, por ejemplo `llama3.1:8b` en Ollama o `gpt-4o-mini` en OpenAI |
| `base_url` | Dirección del servicio. Vacío significa `http://127.0.0.1:11434` para Ollama y la API oficial para OpenAI |
| `api_key` | Clave de la API. No hace falta con Ollama ni con LM Studio |
| `temperature` | Creatividad, de 0 a 1 |
| `system_prompt` | Instrucciones fijas que recibe el agente |
| `host` | `127.0.0.1` solo permite este PC. `0.0.0.0` permite que el móvil se conecte (sección 7) |
| `port` | Puerto preferido del servidor (2024) |

**Después de cambiar la configuración, cierra y vuelve a abrir la app.**

## 4.1 Ejemplos

**Ollama (local, gratis):** instala Ollama y descarga un modelo con `ollama pull llama3.1:8b`. Deja la configuración por defecto.

**OpenAI:**

```json
{ "provider": "openai", "model": "gpt-4o-mini", "api_key": "sk-..." }
```

**LM Studio** (activa su servidor local en la pestaña *Developer*):

```json
{ "provider": "openai", "model": "nombre-del-modelo", "base_url": "http://127.0.0.1:1234/v1" }
```

**OpenRouter:**

```json
{ "provider": "openai", "model": "meta-llama/llama-3.1-70b-instruct",
  "base_url": "https://openrouter.ai/api/v1", "api_key": "sk-or-..." }
```

**FreeLLMAPI** (<https://github.com/tashfeenahmed/freellmapi>; enruta a muchos proveedores gratuitos desde una única API compatible con OpenAI). Arráncalo, añade tus claves de proveedores en <http://localhost:3001> y copia la clave unificada de la página **Keys**:

```json
{ "provider": "openai", "model": "auto",
  "base_url": "http://localhost:3001/v1", "api_key": "freellmapi-tu-clave-unificada" }
```

En `model` puedes poner `auto`, `auto:fast`, `auto:smart` o el identificador de un modelo concreto. Si FreeLLMAPI está en otro equipo, cambia `localhost` por su IP.

Basta con escribir los campos que cambian: los que falten toman su valor por defecto.

# 5. Uso

1. Abre la app. Verás **"Arrancando el agente…"** durante unos segundos; la primera vez puede tardar hasta un minuto.
2. Escribe tu mensaje abajo y pulsa **Intro** o **Enviar**.
3. Cuando el agente usa una herramienta, se muestra la llamada y su resultado. Puedes ocultarlo con **Ocultar herramientas**.
4. **Nueva conversación:** botón del lápiz, arriba a la derecha.
5. **Historial:** botón del panel, arriba a la izquierda.
6. **Adjuntar PDF o imagen:** solo sirve si el modelo admite imágenes o documentos.

Prueba, por ejemplo: *"¿Cuánto es la raíz cuadrada de 2 multiplicada por pi?"* o *"¿Qué día es hoy?"*.

El historial se guarda en memoria y se borra al cerrar la app.

# 6. Android autónomo (FreeLLMAPI integrado)

## 6.1 Primer arranque

1. Abre **LangGraph Chat**. Verás **"Arrancando el agente…"**. La primera vez la app prepara FreeLLMAPI y tarda algo más (hasta un minuto).
2. Android te pedirá dos permisos. Acepta los dos:
   - **Notificaciones**: la app muestra una notificación fija, *"Agente y FreeLLMAPI funcionando en el móvil"*. Es obligatoria para que Android permita el funcionamiento en segundo plano.
   - **Ignorar la optimización de batería** (*"¿Permitir que la app se ejecute siempre en segundo plano?"*): pulsa **Permitir**. Así el gestor de energía no cierra el agente.
3. Añade la clave de un proveedor (siguiente apartado). Sin ninguna, el agente responde con un aviso que te lo recuerda.

## 6.2 Añadir proveedores de IA

1. En el chat, pulsa el botón de la **llave**, arriba a la derecha. Se abre el panel de FreeLLMAPI dentro de la app (entra solo, sin contraseña).
2. En la lista de proveedores del panel, añade la clave de al menos uno. Algunos con plan gratuito:
   - **OpenRouter** (<https://openrouter.ai/keys>): muchos modelos `:free`.
   - **Groq** (<https://console.groq.com/keys>): muy rápido.
   - **Google Gemini** (<https://aistudio.google.com/apikey>).
3. Vuelve al chat con el botón **atrás** de Android.

El agente usa el modelo `auto` de FreeLLMAPI: elige un modelo disponible y, si un proveedor llega a su límite, pasa a otro. Las claves se guardan cifradas dentro de la app.

## 6.3 Segundo plano y arranque al encender

- El agente y FreeLLMAPI siguen funcionando aunque cierres la app o apagues la pantalla, mientras se vea la notificación.
- Al **encender el teléfono** arrancan solos. Si actualizas la app, también.
- Si uno de los dos se cierra por un error, la app lo vuelve a arrancar en unos segundos.
- Para pararlo: en la notificación, pulsa **Detener**. Al volver a abrir la app se pone en marcha otra vez.
- Mantenerlo siempre activo gasta algo más de batería. Mientras no chateas, el gasto es pequeño.

**Móviles Xiaomi, Huawei, Oppo, Vivo, Samsung y otros** tienen gestores de energía propios que pueden cerrar la app aunque hayas dado el permiso de batería. Si el agente deja de funcionar al rato o no arranca al encender:

- **Xiaomi / Redmi / POCO:** Ajustes → Aplicaciones → LangGraph Chat → **Inicio automático** activado y **Ahorro de batería → Sin restricciones**.
- **Samsung:** Ajustes → Batería → Límites de uso en segundo plano → quita LangGraph Chat de *Aplicaciones en suspensión* y añádela a *Aplicaciones que nunca se suspenden*.
- **Huawei / Honor:** Ajustes → Batería → Inicio de aplicaciones → LangGraph Chat → **Gestionar manualmente** con las tres opciones activadas.
- **Oppo / Realme / OnePlus / Vivo:** Ajustes → Batería → LangGraph Chat → **Permitir actividad en segundo plano** y **Permitir inicio automático**.

La web <https://dontkillmyapp.com> explica los pasos para cada marca.

# 7. Usar el agente de tu PC desde el móvil (opcional)

Si prefieres que el móvil use el agente y el modelo de tu PC (por ejemplo, Ollama):

## 7.1 En el PC

1. En `config.json` pon `"host": "0.0.0.0"` y reinicia la app.
2. En Windows, el cortafuegos preguntará si permites `lgchat-server` en **redes privadas**: acepta.
3. Averigua la IP de tu PC en la red local:
   - Windows: ejecuta `ipconfig` y busca *Dirección IPv4*, por ejemplo `192.168.1.50`.
   - Linux: ejecuta `hostname -I`.

## 7.2 En el móvil

1. Conecta el móvil a la **misma red Wi‑Fi** que el PC.
2. Abre **LangGraph Chat** y, en la pantalla **"Arrancando el agente…"**, pulsa **Usar el agente de mi PC en su lugar**. Aparece el formulario de conexión.
3. En **URL del servidor** escribe `http://IP-DEL-PC:2024`, por ejemplo `http://192.168.1.50:2024`.
4. Deja **ID del agente** como `agent` y la clave LangSmith vacía.
5. Pulsa **Continuar**. La app recuerda el servidor para la próxima vez.

Para volver al agente del móvil, pulsa **Usar el agente del móvil** en el formulario de conexión. Para olvidar el servidor guardado: Ajustes de Android → Aplicaciones → LangGraph Chat → Almacenamiento → **Borrar datos** (esto también borra las claves de FreeLLMAPI).

**Seguridad:** con `host` en `0.0.0.0` cualquier dispositivo de tu red puede usar el agente. Hazlo solo en redes de confianza (tu casa), nunca en redes públicas, y vuelve a `127.0.0.1` cuando no lo necesites.

# 8. Solución de problemas

| Síntoma | Solución |
|---|---|
| Aviso azul de SmartScreen | "Más información" → "Ejecutar de todas formas" |
| Se queda en "Arrancando el agente…" | Mira `servidor.log` (sección 9). Comprueba que el puerto no esté bloqueado por un antivirus |
| "No pude contactar con el modelo" | Ollama no está abierto, el modelo no está descargado (`ollama pull <modelo>`) o la `api_key` o `base_url` no son correctas |
| "Modo demostración" | En `config.json`, `provider` vale `demo`: cámbialo a `ollama` u `openai` |
| El agente no usa la calculadora | El modelo elegido no admite herramientas: prueba con `llama3.1:8b`, `qwen3:8b` o un modelo de OpenAI |
| El AppImage no arranca (`libfuse.so.2`) | Instala libfuse2 (sección 3.2) |
| El móvil no conecta al PC | La misma Wi‑Fi en ambos, `host` en `0.0.0.0`, el cortafuegos permite el puerto 2024 y la URL empieza por `http://` |
| El puerto 2024 estaba ocupado | La app usa otro puerto libre para sí misma, pero el móvil necesita uno fijo: cierra el programa que lo ocupa |
| Android: "App no instalada" | Ya había una versión firmada con otra clave: desinstálala primero. También sale en móviles de 32 bits, que no son compatibles |
| Android: "No pude obtener respuesta de FreeLLMAPI (503 …)" | No hay ninguna clave de proveedor, o todas han llegado a su límite: añade una en el panel (botón de la llave) |
| Android: se queda en "Arrancando el agente…" | Ajustes → Aplicaciones → LangGraph Chat → **Forzar detención** y vuelve a abrirla. Comprueba que hay espacio libre |
| Android: deja de responder al rato o no arranca al encender | El gestor de energía del fabricante la cierra: sección 6.3 |

# 9. Archivos de la aplicación

| Qué | Windows | Linux |
|---|---|---|
| Configuración | `%LOCALAPPDATA%\LangGraphChat\config.json` | `~/.config/LangGraphChat/config.json` |
| Datos del servidor | `%LOCALAPPDATA%\LangGraphChat\data\` | `~/.config/LangGraphChat/data/` |
| Registro del servidor | `%LOCALAPPDATA%\com.josebamuro.langgraphchat\logs\servidor.log` | `~/.local/share/com.josebamuro.langgraphchat/logs/servidor.log` |

En Android todo se guarda dentro de la app (claves de FreeLLMAPI cifradas, base de datos y registros) y se borra al desinstalarla.

# 10. Privacidad

Con Ollama o LM Studio todo ocurre en tu equipo. Con `provider: openai`, tus mensajes se envían al servicio que hayas configurado. En Android, FreeLLMAPI envía tus mensajes al proveedor cuya clave hayas añadido, y consulta cada 12 horas el catálogo público de modelos de FreeLLMAPI. La app no envía estadísticas de uso. El rastreo de LangSmith está desactivado y el servidor en memoria no envía metadatos de uso.
