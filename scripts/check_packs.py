#!/usr/bin/env python3
"""Checks every pack in this repository. Standard library only.

  python3 scripts/check_packs.py [repository folder]

- parsers/, rules/ and lounges/ hold only .cardlens files and README.md
- a pack's file is named after its id, and its type fits the folder
- every pack passes `cardlens_pack.py verify`; SMS packs are refused
- PDFs and images are refused everywhere except screenshots/
It prints each pack's body so it can be read before it is accepted.
"""
import base64, json, os, subprocess, sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), ".."))
TOOL = os.path.join(ROOT, "skills", "reward-rules-from-terms", "scripts", "cardlens_pack.py")
FOLDERS = {"parsers": "parser", "rules": "rules", "lounges": "lounges"}
REFUSED_ENDINGS = (".pdf", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".heif", ".bmp", ".tif", ".tiff", ".avif", ".svg")
REFUSED_STARTS = (b"%PDF", b"\x89PNG", b"\xff\xd8\xff", b"GIF8", b"BM6", b"II*\x00", b"MM\x00*")
MAX_PACK = 256 * 1024
problems = []


def safe(text):
    """Text from a pack or a file name must not be able to give the CI log an instruction."""
    return text.replace("::", ": :").replace("\r", " ")


def refuse(path, why):
    problems.append(f"{safe(repr(path))}: {why}")


def is_media(path, head):
    image = head.startswith(REFUSED_STARTS) or (head[:4] == b"RIFF" and head[8:12] == b"WEBP") or head[4:8] == b"ftyp"
    return path.lower().endswith(REFUSED_ENDINGS) or image


def check_pack(path, full):
    folder = os.path.dirname(path)
    if os.path.getsize(full) > MAX_PACK:
        return refuse(path, "is too large to be a pack")
    result = subprocess.run([sys.executable, "-I", TOOL, "verify", full], capture_output=True, text=True, errors="replace")
    print(f"\n=== {safe(repr(path))}")
    for line in (result.stdout + result.stderr).splitlines():
        print("  " + safe(line))
    try:
        with open(full, encoding="utf-8") as f:
            envelope = json.load(f)
        body = json.loads(base64.b64decode(envelope["payload"], validate=True).decode("utf-8"))
        kind, pack_id = body["type"], body["id"]
    except Exception:
        return refuse(path, "is not a CardLens pack")
    for line in json.dumps(body, indent=2).splitlines():  # escaped to ASCII: one JSON value per line
        print("  " + safe(line))
    if kind == "sms":
        return refuse(path, "SMS packs are not accepted")
    if result.returncode != 0:
        return refuse(path, "does not pass cardlens_pack.py verify")
    if os.path.basename(path) != f"{pack_id}.cardlens":
        refuse(path, f"must be named {safe(str(pack_id))}.cardlens, after the pack's id")
    if FOLDERS.get(folder) != kind:
        refuse(path, f"a {safe(str(kind))} pack does not belong in this folder")


for base, dirs, files in os.walk(ROOT):
    dirs[:] = sorted(d for d in dirs if d not in (".git", "__pycache__"))
    for name in sorted(files + [d for d in dirs if os.path.islink(os.path.join(base, d))]):
        full = os.path.join(base, name)
        path = os.path.relpath(full, ROOT).replace(os.sep, "/")
        if os.path.islink(full):
            refuse(path, "links are not accepted")
            continue
        top = path.split("/")[0].lower()
        with open(full, "rb") as f:
            head = f.read(16)
        if top != "screenshots" and is_media(path, head):
            refuse(path, "PDFs and images are only accepted in screenshots/")
        elif name.lower().endswith(".cardlens"):
            check_pack(path, full)
        elif top in FOLDERS and name != "README.md":
            refuse(path, "only .cardlens files and README.md belong here")

if problems:
    print("\nREFUSED")
    for p in problems:
        print("  " + p)
    sys.exit(1)
print("\nAll packs are fine.")
