"""Create the local Compose and API environment once, using URL-safe passwords."""

import os
from pathlib import Path
from secrets import token_hex


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    template = (root / ".env.example").read_text(encoding="utf-8")
    try:
        fd = os.open(root / ".env", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        print("Keeping the existing root .env. Check it against .env.example before startup.")
        return

    with os.fdopen(fd, "w", encoding="utf-8") as output:
        for line in template.splitlines():
            if line in {"LOCAL_POSTGRES_PASSWORD=", "LOCAL_APP_PASSWORD="}:
                line += token_hex(24)
            print(line, file=output)
    print("Created the root .env for local development.")


if __name__ == "__main__":
    main()
