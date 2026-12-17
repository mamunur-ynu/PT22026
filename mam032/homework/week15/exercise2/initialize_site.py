"""Run the local CMS bootstrap; no credentials are printed or sent externally."""

import subprocess
from pathlib import Path

root = Path(__file__).resolve().parent
# Apply this project's theme source to the persistent WordPress files volume.
# Database pages, uploads and other themes are left untouched.
subprocess.run(
    [
        "docker",
        "compose",
        "cp",
        "theme/.",
        "wordpress:/var/www/html/wp-content/themes/learning-journal/",
    ],
    cwd=root,
    check=True,
)
subprocess.run(
    [
        "docker",
        "compose",
        "exec",
        "-T",
        "wordpress",
        "php",
        "-r",
        (root / "bootstrap.php").read_text().removeprefix("<?php"),
    ],
    cwd=root,
    check=True,
)
