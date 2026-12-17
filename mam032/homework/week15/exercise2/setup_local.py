"""Generate local-only WordPress credentials without changing existing credentials."""

import secrets
from pathlib import Path

p = Path(__file__).resolve().parent / ".env"
if not p.exists():
    p.write_text(
        "DB_NAME=wordpress\nDB_USER=wordpress\nDB_PASSWORD="
        + secrets.token_hex(24)
        + "\nDB_ROOT_PASSWORD="
        + secrets.token_hex(24)
        + "\nWP_ADMIN_USER=student_admin\nWP_ADMIN_PASSWORD="
        + secrets.token_hex(24)
        + "\n"
    )
    p.chmod(0o600)
print("Local WordPress configuration ready. Credentials are in the private .env file.")
