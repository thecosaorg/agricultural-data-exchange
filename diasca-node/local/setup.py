"""Generate missing Compose secrets, preserving credentials of existing volumes."""
from pathlib import Path
from secrets import token_hex

path = Path(".env")
current = path.read_text() if path.exists() else ""
keys = {line.partition("=")[0].strip() for line in current.splitlines()}
with path.open("a", encoding="utf-8") as output:
    if current and not current.endswith("\n"):
        print(file=output)
    for key in ("POSTGRES_PASSWORD", "APP_PASSWORD", "SECRET_KEY", "GEOID_PASSWORD"):
        if key not in keys:
            print(f"{key}={token_hex(32)}", file=output)
