"""Create local database credentials once; never overwrite an existing .env."""

import secrets
from pathlib import Path

p = Path(__file__).resolve().parent / ".env"
if not p.exists():
    p.write_text("DB_NAME=flowdesk\nDB_USER=flowdesk\nDB_PASSWORD=" + secrets.token_hex(24) + "\n")
    p.chmod(0o600)
print("Local configuration ready. The .env file is private and must not be committed.")
