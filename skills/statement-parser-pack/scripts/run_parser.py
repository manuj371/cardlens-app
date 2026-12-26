#!/usr/bin/env python3
"""Reads statement PDFs the way CardLens does and runs a parser pack body on them. Text stays in --work; screen output is masked.

  run_parser.py setup                                     get PDFBox (from the tabula-py package on PyPI)
  run_parser.py view  a.pdf --mode positioned [--find RE] [--from N --to N]   masked, numbered lines (every digit shown as 9)
  run_parser.py test  body.json a.pdf b.pdf ... [--gaps]  parse, reconcile, and list section lines no row used

Password-protected PDF: --password-file FILE (one line). The password is never printed.
"""
import argparse, collections, datetime as dt, glob, hashlib, json, os, re, statistics, subprocess, sys, time, unicodedata, zipfile
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from cardlens_pack import Bad, check_body, compile_pattern

HERE = os.path.dirname(os.path.abspath(__file__))
CREDIT = {"REFUND", "CASHBACK", "PAYMENT", "EMI_CONVERSION_CREDIT", "OTHER_CREDIT"}
# The app's own table, used when no 'kinds' entry matches: (pattern, kind, needs a credit row?)
GENERIC = [(re.compile(p, re.I | re.A), k, c) for p, k, c in [
    (r"EMI CONVERSION|LOAN BOOKING|AGGREGATOR EMI\s*-\s*OFFUS CREDIT", "EMI_CONVERSION_CREDIT", True),
    (r"CASHBACK", "CASHBACK", True),
    (r"CC PAYMENT|PAYMENT RECEIVED|BBPS PMT|BBPS PAYMENT|BILL PAYMENT|^IFT/", "PAYMENT", True),
    (r"OFFUS EMI,\s*PRIN|-\s*PRINCIPAL AMOUNT AMORTI[SZ]ATION", "EMI_PRINCIPAL", False),
    (r"OFFUS EMI,\s*INT|-\s*INTEREST AMOUNT AMORTI[SZ]ATION|FINANCE CHARGE|\bINTEREST\b", "INTEREST", False),
    (r"OFFUS EMI,\s*PROCNG FEE|PROCESSING FEE|LATE PAYMENT|ANNUAL FEE|MEMBERSHIP FEE|MARKUP|MARK-UP|FUEL SURCHARGE", "FEE", False),
    (r"^\s*(IGST|CGST|SGST)\b", "GST", False)]]
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
FULL = "january february march april may june july august september october november december".split()


class ParseError(Exception):
    pass


# ---- PDF text, assembled like the app ---------------------------------------------------------------------------------

def private_dir(work):
    """Owner-only folder that git ignores by itself, wherever it is created."""
    os.makedirs(work, mode=0o700, exist_ok=True)
    with open(os.path.join(work, ".gitignore"), "w") as f:
        f.write("*\n")


def jar(work):
    found = glob.glob(os.path.join(work, "tabula-*-jar-with-dependencies.jar"))
    return found[0] if found else None


def setup(work):
    private_dir(work)
    if not jar(work):
        subprocess.run([sys.executable, "-m", "pip", "download", "tabula-py==2.10.0", "--no-deps", "-q", "-d", work], check=True)
        with zipfile.ZipFile(glob.glob(os.path.join(work, "tabula_py-*.whl"))[0]) as z:
            name = next(n for n in z.namelist() if n.endswith("jar-with-dependencies.jar"))
            with open(os.path.join(work, os.path.basename(name)), "wb") as f:
                f.write(z.read(name))
    if subprocess.run(["java", "-version"], capture_output=True).returncode:
        sys.exit("Java (a JDK, 11 or newer) is needed to read PDFs the way the app does")
    return jar(work)


def dump(pdf, mode, password, work):
    path = setup(work)
    key = hashlib.sha256(open(pdf, "rb").read()).hexdigest()[:16]
    cache = os.path.join(work, f"{key}.{mode}.json")
    if os.path.exists(cache):
        return json.load(open(cache, encoding="utf-8"))
    r = subprocess.run(["java", "-Dorg.apache.commons.logging.Log=org.apache.commons.logging.impl.NoOpLog", "-cp", path,
                        os.path.join(HERE, "PdfGlyphs.java"), os.path.abspath(pdf), mode],
                       input=(password or "") + "\n", capture_output=True, text=True)
    if r.returncode:
        reason = {2: "wrong or missing password", 3: "more than 30 pages (the app's limit)"}.get(r.returncode, "could not read the PDF")
        sys.exit(f"{os.path.basename(pdf)}: {reason}")
    pages = []
    for line in r.stdout.splitlines():
        if line == "P":
            pages.append([])
        elif line.startswith("G "):
            f = line.split(" ")
            pages[-1].append((float(f[1]), float(f[2]), float(f[3]), float(f[4]), bytes.fromhex(f[5]).decode()))
        elif line.startswith("T "):
            pages.append(bytes.fromhex(line[2:]).decode())
    lines = [x for p in pages for x in (positioned(p) if mode == "positioned" else p.split("\n"))]
    lines = [t for t in (clean(" ".join(re.findall(r"[^ \t\n\x0b\f\r]+", x))) for x in lines) if t]
    old = os.umask(0o077)
    with open(cache, "w", encoding="utf-8") as f:
        json.dump(lines, f, ensure_ascii=False)
    os.umask(old)
    return lines


def positioned(glyphs):
    unique, seen = [], collections.defaultdict(list)
    for x, w, y, size, t in glyphs:
        if not t or all(c == "\0" or "\ue000" <= c <= "\uf8ff" for c in t):
            continue
        if any("\ufb00" <= c <= "\ufb06" for c in t):
            t = unicodedata.normalize("NFKC", t)
        if any(abs(a - x) < 0.5 and abs(b - y) < 1 for a, b in seen[t]):
            continue  # shadow text is drawn twice
        seen[t].append((x, y))
        unique.append((x, w, y, size, t))
    clusters, cy = [], None
    for g in sorted(unique, key=lambda g: g[2]):
        if not clusters or g[2] - cy > 2:
            clusters.append([g])
            cy = g[2]
        else:
            clusters[-1].append(g)
            cy = statistics.fmean(v[2] for v in clusters[-1])
    out = []
    for c in clusters:
        words, cur, end = [], "", 0.0
        for x, w, _, size, t in sorted(c, key=lambda g: g[0]):
            if t.isspace():
                words, cur = words + ([cur] if cur else []), ""
                continue
            if cur and x - end > 0.25 * size:
                words, cur = words + [cur], ""
            cur += t
            end = x + w
        words += [cur] if cur else []
        out.append(" ".join(words))
    return out


def clean(t):
    return re.sub(r"[ \t]+", " ", re.sub(r"[\x00-\x08\x0b-\x1f]", " ", t)).strip()


# ---- the app's pack engine --------------------------------------------------------------------------------------------

slow = {}


def find(rx, text):
    t = time.perf_counter()
    m = rx.search(text)
    ms = (time.perf_counter() - t) * 1000
    if ms > 15:
        slow[rx.pattern[:60]] = max(ms, slow.get(rx.pattern[:60], 0))
    return m


def compact(s):
    return "".join(c for c in s if c.isalnum()).lower()


def group(m, name):
    return m.group(name) if name in m.re.groupindex else None


def amount(text):
    try:
        return int((Decimal(text.replace(",", "").strip()) * 100).quantize(Decimal(1), ROUND_HALF_UP))
    except (InvalidOperation, AttributeError):
        return None


def month(name):
    n = name.lower()
    return MONTHS.index(n) + 1 if n in MONTHS else FULL.index(n) + 1 if n in FULL else 9 if n == "sept" else None


def parse_date(text, fmt):
    """Java date patterns: d dd M MM MMM MMMM yy yyyy plus literals."""
    rx, i = "", 0
    while i < len(fmt):
        c = fmt[i]
        if c == "'":
            j = fmt.index("'", i + 1)
            rx, i = rx + re.escape(fmt[i + 1:j]), j + 1
            continue
        if c in "dMyu":
            n = len(fmt[i:]) - len(fmt[i:].lstrip(c))
            rx += {"d": r"(?P<d>\d{1,2})" if n == 1 else r"(?P<d>\d{2})",
                   "M": r"(?P<m>\d{1,2})" if n == 1 else r"(?P<m>\d{2})" if n == 2 else r"(?P<mon>[A-Za-z]{3})" if n == 3 else r"(?P<mon>[A-Za-z]+)",
                   "y": r"(?P<y>\d{2})" if n == 2 else r"(?P<y>\d{4})", "u": r"(?P<y>\d{4})"}[c]
            i += n
            continue
        if c.isalpha():
            raise ParseError(f"date format '{fmt}': letter '{c}' is not supported here")
        rx, i = rx + re.escape(c), i + 1
    m = re.fullmatch(rx, text, re.A)
    if not m:
        return None
    g = m.groupdict()
    mon = int(g["m"]) if g.get("m") else month(g.get("mon") or "")
    year = int(g["y"]) + (2000 if len(g["y"]) == 2 else 0)
    try:
        return dt.date(year, mon, int(g["d"]))
    except (TypeError, ValueError):
        return None


def infer_year(day, mon, start, end):
    def mk(y):
        try:
            return dt.date(y, mon, day)
        except ValueError:
            return None
    for y in range(start.year, end.year + 1):
        if mk(y) and start <= mk(y) <= end:
            return mk(y)
    c = [d for d in map(mk, range(start.year - 1, end.year + 2)) if d]
    return min(c, key=lambda d: (start - d).days if d < start else (d - end).days if d > end else 0) if c else None


class Engine:
    def __init__(self, body):
        self.b, rows = body, body["rows"]
        self.line = compile_pattern(rows["line"])
        self.start = compile_pattern(rows["section"]["start"])
        self.end = compile_pattern(rows["section"]["end"]) if rows["section"].get("end") else None
        self.skip = [compile_pattern(s) for s in rows.get("skip") or []]
        self.kinds = [(compile_pattern(k["re"]), k["kind"]) for k in body["kinds"]]
        self.gaps = []

    def score(self, lines):
        fp, text = self.b["fingerprint"], compact("\n".join(lines))
        has = lambda p: bool(compact(p)) and compact(p) in text
        missing = [p for p in fp["all"] if not has(p)]
        if missing:
            return 0, [f"phrase {fp['all'].index(p) + 1} of 'all' not found" for p in missing]
        s = 40 + (40 if any(map(has, fp["any"])) else 0) - (100 if any(map(has, fp["none"])) else 0)
        return max(0, min(100, s + (20 if any(find(self.line, x) for x in lines) else 0))), []

    def value(self, f, lines):
        rx, w = compile_pattern(f["re"]), f.get("window")
        found = []
        for i in range(len(lines)):
            m = find(rx, " ".join(lines[i:i + w + 1]) if w is not None else lines[i])
            if m:
                found.append(m)
                if not f.get("many"):
                    break
        return found

    def parse(self, lines):
        out = {}
        for name, f in self.b["fields"].items():
            ms = self.value(f, lines)
            if not ms:
                continue
            if f.get("many"):
                out[name] = [group(m, "v") for m in ms if group(m, "v")]
                continue
            v = group(ms[0], "v")
            if v and f.get("date"):
                v = parse_date(v, f["date"])
            elif v and f.get("amount"):
                v = amount(v)
            if v is not None:
                out[name] = v
        for k in ("periodStart", "periodEnd", "statementDate", "dueDate", "opening", "credits", "totalDue", "minDue"):
            if k not in out:
                raise ParseError(f"field {k} not found (pattern, 'window' or format)")
        rows = self.rows(lines, out["periodStart"], out["periodEnd"])
        if not rows:
            raise ParseError("no transactions found")
        rewards = {}
        for k, f in (self.b.get("rewards") or {}).items():
            ms = self.value(f, lines) if f else []
            v = group(ms[0], "v") if ms else None
            if v:
                rewards[k] = int(v.replace(",", "")) if f["unit"] == "pts" and v.replace(",", "").isdigit() else amount(v) if f["unit"] == "inr" else None
        return out, rows, rewards

    def rows(self, lines, start, end):
        rspec, segments, cur = self.b["rows"], [], 0
        while True:
            a = next((i for i in range(cur, len(lines)) if find(self.start, lines[i])), None)
            if a is None:
                break
            z = next((i for i in range(a + 1, len(lines)) if self.end and find(self.end, lines[i])), len(lines))
            segments.append([x for x in lines[a + 1:z] if not any(find(s, x) for s in self.skip)])
            cur = z + 1
            if z >= len(lines):
                break
        if not segments:
            raise ParseError("transaction section not found (rows.section.start)")
        out, credit, self.gaps = [], rspec.get("credit"), []
        for seg in segments:
            for text in self.join(seg, rspec.get("join")):
                m = find(self.line, text)
                d = m and self.row_date(group(m, "date"), rspec["date"], start, end)
                amt, desc = (amount(group(m, "amt")), group(m, "desc")) if m else (None, None)
                if not m or d is None or amt is None or desc is None:
                    self.gaps.append(text)
                    continue
                desc = re.sub(r"\s+", " ", desc, flags=re.A).strip()
                is_credit = bool(credit) and (group(m, credit["group"]) or "").strip() in credit["values"]
                kind = next((k for rx, k in self.kinds if find(rx, desc)), None) or \
                    next((k for rx, k, c in GENERIC if c == is_credit and rx.search(desc)), None) or ("REFUND" if is_credit else "PURCHASE")
                out.append(dict(date=d, kind=kind, amount=amt, desc=desc, credit=is_credit, pts=group(m, "pts")))
        return out

    @staticmethod
    def join(lines, spec):
        if not spec:
            return lines
        rx, out, used = compile_pattern(spec["continuation"]), [], 0
        for x in lines:
            if out and used < spec["max"] and find(rx, x):
                out[-1] += " " + x
                used += 1
            else:
                out.append(x)
                used = 0
        return out

    @staticmethod
    def row_date(text, fmt, start, end):
        if not text:
            return None
        if "yy" in fmt:
            return parse_date(text, fmt)
        m = re.search(r"(\d{1,2})\s*([A-Za-z]{3,9})", text, re.A)
        return infer_year(int(m[1]), month(m[2]), start, end) if m and month(m[2]) else None


# ---- commands ---------------------------------------------------------------------------------------------------------

def mask(t):
    return re.sub(r"\S+@\S+", "<email>", re.sub(r"\d", "9", t))


def test(body, pdfs, password, work, gaps):
    ok_all, tol = True, body["reconcile"]["tolerancePaise"]
    for n, pdf in enumerate(pdfs, 1):
        e = Engine(body)
        lines = dump(pdf, body["extraction"], password, work)
        score, why = e.score(lines)
        print(f"\nPDF {n}: recognised {score}/100 {'(needs 60)' if score < 60 else ''}")
        for w in why:
            print("  " + w)
        try:
            f, rows, rewards = e.parse(lines)
        except ParseError as x:
            print(f"  FAILED {x}")
            ok_all = False
            continue
        deb = sum(r["amount"] for r in rows if r["kind"] not in CREDIT)
        cre = sum(r["amount"] for r in rows if r["kind"] in CREDIT)
        debits = f["debits"] if "debits" in f else f.get("purchases", 0) + f.get("cash", 0)
        checks = {"rows vs total due": f["opening"] + deb - cre - f["totalDue"],
                  "summary vs total due": f["opening"] + debits - f["credits"] + f.get("finance", 0) - f["totalDue"],
                  "debit rows vs summary": deb - debits, "credit rows vs summary": cre - f["credits"]}
        slack = dt.timedelta(days=3)
        late = [r for r in rows if not f["periodStart"] - slack <= r["date"] <= f["periodEnd"] + slack]
        span = (f["periodEnd"] - f["periodStart"]).days
        blank = sum(not r["desc"] for r in rows)
        flipped = sum(r["credit"] != (r["kind"] in CREDIT) for r in rows)
        good = score >= 60 and all(abs(v) <= tol for v in checks.values()) and not late and 0 <= span <= 62 and not blank and not flipped
        ok_all &= good
        print(f"  {'PASS' if good else 'CHECK'} · {len(rows)} rows · {f['periodStart']} to {f['periodEnd']} · cards found {len(f.get('last4', []))}")
        print("  kinds: " + ", ".join(f"{k} {v}" for k, v in collections.Counter(r["kind"] for r in rows).most_common()))
        for k, v in checks.items():
            if abs(v) > tol:
                print(f"  off by {v / 100:.2f}: {k}")
        if late:
            print(f"  {len(late)} rows dated outside the period")
        if not 0 <= span <= 62:
            print(f"  period of {span} days: the app allows up to 62")
        if blank:
            print(f"  {blank} rows without a description")
        if flipped:
            print(f"  {flipped} rows whose kind disagrees with the credit marker")
        if any(r["pts"] for r in rows) or rewards:
            print(f"  rewards: per-row points {sum(int(r['pts'].replace(',', '')) for r in rows if r['pts'] and r['pts'].replace(',', '').isdigit())}, summary fields {sorted(rewards)}")
        print(f"  section lines not used as rows: {len(e.gaps)}")
        for g in e.gaps[:60] if gaps else []:
            print("    " + mask(g)[:140])
    for p, ms in slow.items():
        print(f"WARNING slow pattern ({ms:.0f} ms, the app stops at 50): {p}")
    print("\n" + ("ALL PASS" if ok_all else "NOT READY"))
    return ok_all


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["setup", "view", "test"])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--mode", choices=["positioned", "reading"], default="positioned")
    ap.add_argument("--find")
    ap.add_argument("--from", dest="lo", type=int, default=0)
    ap.add_argument("--to", dest="hi", type=int, default=10 ** 6)
    ap.add_argument("--password-file")
    ap.add_argument("--work", default="cardlens-work")
    ap.add_argument("--gaps", action="store_true")
    a = ap.parse_args()
    password = open(a.password_file, encoding="utf-8").readline().rstrip("\r\n") if a.password_file else None
    if a.command == "setup":
        print("Ready:", os.path.basename(setup(a.work)))
    elif a.command == "view":
        for i, t in enumerate(dump(a.files[0], a.mode, password, a.work)):
            if a.lo <= i <= a.hi and (not a.find or re.search(a.find, t, re.I)):
                print(f"{i:4} {mask(t)}")
    else:
        body, _ = check_body(open(a.files[0], encoding="utf-8").read())
        if body["type"] != "parser" or len(a.files) < 2:
            sys.exit("usage: test body.json statement.pdf ...")
        sys.exit(0 if test(body, a.files[1:], password, a.work, a.gaps) else 1)


if __name__ == "__main__":
    try:
        main()
    except (Bad, ParseError) as e:
        sys.exit(f"REJECTED {e}")
