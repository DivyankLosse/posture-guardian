"""Makes activation keys. usage: make_keys.py OUTPUT_FOLDER [how many per app]
Writes the keys to OUTPUT_FOLDER/keys.csv, which must stay outside this public repository, and adds only their
SHA-256 fingerprints to apps/design/license.json. Then run apps/design/generate.py and build new versions:
an app knows only the keys that existed when it was built."""
import csv
import hashlib
import json
import secrets
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # no I, L, O or U, which are misread


def fingerprint(app, key):
    return hashlib.sha256(f"{app}:{key.replace('-', '')}".encode()).hexdigest()


def make():
    raw = "".join(secrets.choice(ALPHABET) for _ in range(25))
    return "-".join(raw[i:i + 5] for i in range(0, 25, 5))


def main():
    folder = Path(sys.argv[1]).resolve()
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    if folder == root or root in folder.parents:
        sys.exit("Choose a folder outside the repository: it is public.")
    names = json.loads((root / "apps/design/names.json").read_text())
    target = root / "apps/design/license.json"
    licence = json.loads(target.read_text()) if target.exists() else {"trialDays": 7, "keys": {}}
    folder.mkdir(parents=True, exist_ok=True)
    sheet = folder / "keys.csv"
    fresh = not sheet.exists()
    with sheet.open("a", newline="") as f:
        out = csv.writer(f)
        if fresh:
            out.writerow(["app", "key", "given to", "date"])
        for app, name in names.items():
            keys = [make() for _ in range(count)]
            out.writerows([name, key, "", ""] for key in keys)
            licence["keys"][app] = sorted(licence["keys"].get(app, []) + [fingerprint(app, k) for k in keys])
    sheet.chmod(0o600)
    target.write_text(json.dumps(licence, indent=1) + "\n")
    print(f"{count} keys for each of {len(names)} apps added to {sheet}")


if __name__ == "__main__":
    main()
