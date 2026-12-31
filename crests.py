"""How light and dark each club's crest is, so app.js can tell where it vanishes.

    python crests.py          measure any club not in the file yet
    python crests.py --all    measure every club again

A win wears the winner's real colour (his call 2026-12-30), and a crest drawn in
that same colour disappears into it: Liverpool's red bird on Liverpool red. Only
LIGHTNESS decides whether two colours read apart, so this keeps the lightness of
the crest's own pixels, at eleven even steps from darkest to lightest, and
app.js `crestOn` works out how much of it stands off whatever card it is on.

data/crests.json, one short row a club:

    "364": {"l": [...], "d": [...]}

    l  the ordinary crest
    d  ESPN's version for dark pages, where it has a different one

site.py folds the rows into docs/games.json. A club with no row, or an empty
one (ESPN has no crest for it), simply keeps its crest as it is drawn.
"""
import json
import os
import struct
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
GAMES = os.path.join(HERE, "output", "games.json")
PATH = os.path.join(HERE, "data", "crests.json")
# ESPN's own resizer: 96px is a few KB where the original can be a hundred
IMG = "https://a.espncdn.com/combiner/i?img=%s&w=96&h=96"
HOST = "https://a.espncdn.com"


def read_png(data):
    """An 8-bit PNG -> (width, height, pixels, channels), or None for a kind
    this does not read. Copied from games-history's logos.py: the two apps
    share nothing at runtime, and neither build has an image library."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos, idat, width = 8, [], None
    palette = trns = None
    while pos < len(data):
        length, tag = struct.unpack(">I", data[pos:pos + 4])[0], data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if tag == b"IHDR":
            width, height, depth, ctype = struct.unpack(">IIBB", chunk[:10])
            if depth != 8 or ctype not in (2, 3, 6):
                return None
            channels = {6: 4, 3: 1}.get(ctype, 3)
        elif tag == b"PLTE":
            palette = chunk
        elif tag == b"tRNS":
            trns = chunk
        elif tag == b"IDAT":
            idat.append(chunk)
        elif tag == b"IEND":
            break
        pos += 12 + length
    if width is None:
        return None
    raw = zlib.decompress(b"".join(idat))
    stride = width * channels
    out, prev, at = [], bytearray(stride), 0
    for _ in range(height):
        filt = raw[at]
        at += 1
        line = bytearray(raw[at:at + stride])
        at += stride
        for i in range(stride):
            a = line[i - channels] if i >= channels else 0
            b = prev[i]
            c = prev[i - channels] if i >= channels else 0
            if filt == 1:
                line[i] = (line[i] + a) & 0xFF
            elif filt == 2:
                line[i] = (line[i] + b) & 0xFF
            elif filt == 3:
                line[i] = (line[i] + (a + b) // 2) & 0xFF
            elif filt == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else
                                      b if pb <= pc else c)) & 0xFF
        out.append(bytes(line))
        prev = line
    if ctype == 3:
        if not palette:
            return None
        rgba = bytearray()
        for line in out:
            for index in line:
                rgba += palette[index * 3:index * 3 + 3]
                rgba.append(trns[index] if trns and index < len(trns) else 255)
        return width, height, bytes(rgba), 4
    return width, height, b"".join(out), channels


def lightness(c):
    v = [x / 255 for x in c]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def steps(url):
    """-> eleven lightnesses, [] when there is no such crest, or None when ESPN
    could not be reached (so the next build asks again)."""
    try:
        r = requests.get(IMG % url[len(HOST):], timeout=15)
    except requests.RequestException:
        return None
    if r.status_code >= 500:
        return None
    got = read_png(r.content) if r.status_code == 200 else None
    if not got:
        return []
    _, _, px, n = got
    seen = sorted(lightness(px[i:i + 3]) for i in range(0, len(px), n)
                  if n == 3 or px[i + 3] > 128)
    return [round(seen[(len(seen) - 1) * k // 10], 3) for k in range(11)] if seen else []


def measure(team):
    url = team.get("logo") or ""
    if not url.startswith(HOST):
        return {}
    plain, dark = steps(url), steps(url.replace("/500/", "/500-dark/"))
    if plain is None or dark is None:
        return None
    row = {"l": plain} if plain else {}
    if plain and dark and dark != plain:
        row["d"] = dark
    return row


def build(everyone=False):
    teams = json.load(open(GAMES, encoding="utf-8"))["teams"]
    have = {}
    if os.path.exists(PATH) and not everyone:
        have = json.load(open(PATH, encoding="utf-8"))
    todo = [t for t in teams if t not in have]
    with ThreadPoolExecutor(16) as pool:
        for t, row in zip(todo, pool.map(lambda t: measure(teams[t]), todo)):
            if row is not None:
                have[t] = row
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(have, f, separators=(",", ":"), sort_keys=True)
    print("%d crests measured, %d clubs on file, none for: %s" % (
        len(todo), len(have), ", ".join(
            teams[t]["name"] for t, r in have.items() if not r and t in teams)))


if __name__ == "__main__":
    build("--all" in sys.argv)
