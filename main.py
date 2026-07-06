from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os
import yaml

app = FastAPI()

# Allow browser-based grader
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # or restrict to grader origin if provided
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

load_dotenv()


def to_bool(value):
    return str(value).strip().lower() in (
        "true",
        "1",
        "yes",
        "on",
    )


def coerce(key, value):
    if key in ("port", "workers"):
        return int(value)
    elif key == "debug":
        return to_bool(value)
    else:
        return str(value)


@app.get("/effective-config")
def effective_config(set: list[str] = Query(default=[])):
    # Layer 1: defaults
    config = {
        "port": 8000,
        "workers": 1,
        "debug": False,
        "log_level": "info",
        "api_key": "default-secret-000",
    }

    # Layer 2: config.development.yaml
    if os.path.exists("config.development.yaml"):
        with open("config.development.yaml") as f:
            yaml_cfg = yaml.safe_load(f) or {}
            for k, v in yaml_cfg.items():
                config[k] = coerce(k, v)

    # Layer 3: .env
    env_map = {
        "NUM_WORKERS": "workers",
        "PORT": "port",
        "DEBUG": "debug",
        "LOG_LEVEL": "log_level",
        "API_KEY": "api_key",
    }

    for env_key, cfg_key in env_map.items():
        if env_key in os.environ:
            config[cfg_key] = coerce(cfg_key, os.environ[env_key])

    # Layer 4: OS env (APP_*)
    for key in ["PORT", "WORKERS", "DEBUG", "LOG_LEVEL", "API_KEY"]:
        env_key = f"APP_{key}"
        if env_key in os.environ:
            cfg_key = key.lower()
            config[cfg_key] = coerce(cfg_key, os.environ[env_key])

    # CLI overrides (?set=key=value)
    for item in set:
        if "=" not in item:
            continue
        key, value = item.split("=", 1)
        config[key] = coerce(key, value)

    # Mask secret
    config["api_key"] = "****"

    return config