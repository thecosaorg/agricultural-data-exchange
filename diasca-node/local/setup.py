from pathlib import Path
from secrets import token_hex

with Path(".env").open("x", encoding="ascii") as output:
    for key in ("POSTGRES_PASSWORD", "APP_PASSWORD", "SECRET_KEY"):
        print(f"{key}={token_hex(32)}", file=output)
