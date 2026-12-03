"""Configuración del servidor: archivo JSON en la carpeta de usuario + variables de entorno."""
from __future__ import annotations

import json
import os
from pathlib import Path

from platformdirs import user_config_dir

APP_NAME = "LangGraphChat"

DEFAULTS: dict = {
    # demo | ollama | openai  (openai = cualquier API compatible: OpenAI, LM Studio, OpenRouter, Groq...)
    "provider": "ollama",
    "model": "llama3.1:8b",
    "base_url": "",          # vacío = valor por defecto del proveedor
    "api_key": "",
    "temperature": 0.3,
    "system_prompt": "Eres un asistente útil. Responde en el idioma del usuario. "
                     "Usa las herramientas cuando te ayuden a dar una respuesta exacta.",
    "host": "127.0.0.1",     # 0.0.0.0 para que la app de Android pueda conectarse por Wi-Fi
    "port": 2024,
}

ENV_MAP = {
    "provider": "LGCHAT_PROVIDER",
    "model": "LGCHAT_MODEL",
    "base_url": "LGCHAT_BASE_URL",
    "api_key": "LGCHAT_API_KEY",
    "temperature": "LGCHAT_TEMPERATURE",
    "system_prompt": "LGCHAT_SYSTEM_PROMPT",
    "host": "LGCHAT_HOST",
    "port": "LGCHAT_PORT",
}


def config_dir() -> Path:
    return Path(os.environ.get("LGCHAT_CONFIG_DIR") or user_config_dir(APP_NAME, appauthor=False))


def config_path() -> Path:
    return config_dir() / "config.json"


def load() -> dict:
    """Lee config.json (lo crea con valores por defecto si no existe) y aplica el entorno."""
    cfg = dict(DEFAULTS)
    path = config_path()
    try:
        if path.exists():
            cfg.update(json.loads(path.read_text(encoding="utf-8")))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(DEFAULTS, indent=2, ensure_ascii=False), encoding="utf-8")
    except (OSError, json.JSONDecodeError) as exc:  # config corrupta: seguimos con valores por defecto
        print(f"[lgchat] No se pudo leer {path}: {exc}")
    for key, env in ENV_MAP.items():
        if os.environ.get(env):
            cfg[key] = os.environ[env]
    cfg["port"] = int(cfg["port"])
    cfg["temperature"] = float(cfg["temperature"])
    return cfg
