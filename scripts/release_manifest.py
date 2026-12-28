"""Writes SHA256SUMS.txt and the website's downloads.json from the installers that were built.

    python scripts/release_manifest.py <tag> <folder> [--channel pre-release|stable]
    python scripts/release_manifest.py --verify <downloads.json>

<folder> holds the installers. With --verify, every published file is downloaded and its size and checksum compared.
"""
import argparse
import hashlib
import json
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = "https://github.com/DivyankLosse/posture-guardian/releases"
VERSION = "0.2.0"
MAC = dict(format="DMG", minimumOS="macOS 15", architectures=["arm64"], signing="ad-hoc, not notarised",
           tested="Installed and started on an Apple silicon Mac")
WINDOWS = dict(format="EXE installer", minimumOS="Windows 10, 64-bit", architectures=["x64"], signing="unsigned",
               tested="Built and checked on a Mac; not yet run on a Windows computer")
ANDROID = dict(format="APK", minimumOS="Android 8", architectures=["any"], signing="test key",
               tested="Run on a virtual phone with Android 15; not yet on a real phone")
APPS = {
    "keel": ("Care Up", {"macos": ("macOS", "CareUp.dmg", MAC), "windows": ("Windows", "CareUp-Setup.exe", WINDOWS)}),
    "sunfold": ("Sunfold", {"macos": ("macOS", "Sunfold.dmg", MAC), "windows": ("Windows", "Sunfold-Setup.exe", WINDOWS),
                            "android": ("Android", "Sunfold.apk", ANDROID), "iphone": ("iPhone", None, {})}),
}


def digest(path):
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def write(tag, folder, channel):
    today, sums, products = datetime.now(timezone.utc).date().isoformat(), [], {}
    for key, (title, platforms) in APPS.items():
        products[key] = {"name": title, "platforms": {}}
        for system, (label, name, facts) in platforms.items():
            entry = {"label": label}
            if name is None:
                entry |= {"comingSoon": True, "file": dict.fromkeys(("name", "version", "sizeBytes", "date", "sha256", "url")) | {"architectures": []}}
            else:
                path = folder / name
                checksum = digest(path)
                sums.append(f"{checksum}  {name}")
                if facts is ANDROID:
                    entry["signing"] = "test-key"      # the website shows a badge for this
                entry["file"] = {"name": name, "version": VERSION, "sizeBytes": path.stat().st_size, "date": today, "sha256": checksum,
                                 "url": f"{REPO}/download/{tag}/{name}", **facts}
            products[key]["platforms"][system] = entry
    (folder / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n")
    manifest = {"channel": channel, "releaseUrl": f"{REPO}/tag/{tag}", "checksumsUrl": f"{REPO}/download/{tag}/SHA256SUMS.txt", "products": products}
    (folder / "downloads.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("\n".join(sums))


def verify(manifest):
    good = True
    for product in json.loads(manifest.read_text())["products"].values():
        for platform in product["platforms"].values():
            file = platform["file"]
            if not file["url"]:
                continue
            with tempfile.NamedTemporaryFile() as copy:
                urllib.request.urlretrieve(file["url"], copy.name)
                ok = Path(copy.name).stat().st_size == file["sizeBytes"] and digest(copy.name) == file["sha256"]
            good &= ok
            print("pass" if ok else "FAIL", "", file["name"])
    return good


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("tag", nargs="?")
    parser.add_argument("folder", nargs="?", type=Path)
    parser.add_argument("--channel", choices=["pre-release", "stable"], default="pre-release")
    parser.add_argument("--verify", type=Path)
    options = parser.parse_args()
    if options.verify:
        sys.exit(not verify(options.verify))
    if not options.folder:
        parser.error("a tag and a folder are needed")
    write(options.tag, options.folder, options.channel)
