"""Create only this exercise's private local database configuration."""

import secrets
from pathlib import Path

p = Path(__file__).resolve().parent / ".env"
if not p.exists():
    p.write_text(
        "DB_NAME=studentdesk\nDB_USER=studentdesk\nDB_PASSWORD="
        + secrets.token_hex(24)
        + "\nDB_ROOT_PASSWORD="
        + secrets.token_hex(24)
        + "\n"
    )
    p.chmod(0o600)
print("Local StudentDesk configuration ready. No existing credentials changed.")
