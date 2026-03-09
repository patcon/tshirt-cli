import tomllib
import tomli_w
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "tshirt"
CONFIG_PATH = CONFIG_DIR / "config.toml"


def load() -> dict:
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(
            f"Config not found at {CONFIG_PATH}. Run `tshirt setup` first."
        )
    with open(CONFIG_PATH, "rb") as f:
        return tomllib.load(f)


def save(data: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "wb") as f:
        tomli_w.dump(data, f)
    CONFIG_PATH.chmod(0o600)


def get(key: str, default=None):
    try:
        cfg = load()
    except FileNotFoundError:
        return default
    keys = key.split(".")
    val = cfg
    for k in keys:
        if not isinstance(val, dict) or k not in val:
            return default
        val = val[k]
    return val
