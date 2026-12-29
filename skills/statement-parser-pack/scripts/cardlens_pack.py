#!/usr/bin/env python3
"""CardLens pack checker and builder. Standard library only; no CardLens source needed.

  cardlens_pack.py check  body.json                      strict check, same shape rules as the app
  cardlens_pack.py build  body.json out.cardlens         check, then write an UNSIGNED pack
  cardlens_pack.py verify pack.cardlens                  re-open a pack and check header, size and body
  cardlens_pack.py keygen key.p8                         owner's computer only (needs openssl)
  cardlens_pack.py sign   body.json out.cardlens --key key.p8 --key-id owner-2026
"""
import argparse, base64, datetime as dt, json, os, re, subprocess, sys, tempfile

MIN_APP = 11
MAX_ENVELOPE, MAX_PAYLOAD = 256 * 1024, 192 * 1024
GROUPS = {"v", "amt", "card", "mer", "date", "pts", "pct", "holder", "rate", "desc", "cr", "fx", "fxAmt"}
CATEGORIES = {"food", "groceries", "shopping", "jewellery", "travel", "fastag", "fuel", "bills", "subs", "health",
              "education", "rent", "insurance", "investments", "emi", "fees", "other"}
TXN_KINDS = {"PURCHASE", "REFUND", "CASHBACK", "PAYMENT", "FEE", "INTEREST", "GST", "EMI_PRINCIPAL",
             "EMI_CONVERSION_CREDIT", "CASH_ADVANCE", "OTHER_DEBIT", "OTHER_CREDIT"}
SMS_KINDS = {"spend", "refund", "reversal", "payment", "reward", "cashback", "declined"}
SMS_DATES = {"sms", "dm", "ymd", "dmy2", "dmy2dash", "dmy4", "dmy4dash", "dMony2", "dMONslash4", "dMONy4", "dMONy4dash", "dMonthy4"}
BUILTIN_OTP_ONLY = {"ICICIO", "FEDOTP", "INDUSO"}


class Bad(Exception):
    pass


def fail(path, msg):
    raise Bad(f"{path or '$'}: {msg}")


# ---- patterns ---------------------------------------------------------------------------------------------------------

def to_python(pattern):
    """Java/Android pattern -> Python pattern (only the named-group syntax differs for what packs may use)."""
    return re.sub(r"\(\?<([A-Za-z][A-Za-z0-9]*)>", r"(?P<\1>", pattern)


def compile_pattern(pattern):
    return re.compile(to_python(pattern), re.ASCII)


def guard(pattern, path):
    """The app's PatternGuard, plus things that only fail on Android."""
    if len(pattern) > 500:
        fail(path, "pattern is longer than 500 characters")
    if "\\k<" in pattern or re.search(r"\\[1-9]", pattern):
        fail(path, "back-references are not allowed")
    if any(t in pattern for t in ("(?=", "(?!", "(?<=", "(?<!", "(?>")):
        fail(path, "lookahead / lookbehind / atomic groups are not allowed")
    stack, in_class, i, names = [], False, 0, []
    while i < len(pattern):
        c = pattern[i]
        if c == "\\":
            i += 2
            continue
        if in_class:
            if c == "]":
                in_class = False
            elif c == "[" or pattern.startswith("&&", i):
                fail(path, "escape '[' and '&&' inside a character class (Android reads them as set operations)")
            i += 1
            continue
        if c == "[":
            in_class = True
        elif c == "(":
            rest = pattern[i + 1:]
            if rest.startswith("?"):
                if rest.startswith("?<"):
                    name = rest[2:].split(">", 1)[0]
                    if name not in GROUPS:
                        fail(path, f"unknown named group '{name}' (allowed: {', '.join(sorted(GROUPS))})")
                    if name in names:
                        fail(path, f"named group '{name}' is used twice")
                    names.append(name)
                elif rest.startswith("?i)"):
                    if i != 0:
                        fail(path, "put (?i) at the very start of the pattern")
                elif not rest.startswith("?:"):
                    fail(path, "only (?i), (?:...) and named groups are allowed")
            elif re.search(r"\(\?<", pattern[i:]):
                fail(path, "use (?:...) for plain groups placed before a named group (the app counts groups in order)")
            stack.append(i)
        elif c == ")":
            if stack:
                start = stack.pop()
                body = re.sub(r"\\.|\[(?:\\.|[^\]\\])*\]", "x", pattern[start + 1:i])
                body = re.sub(r"\(\?(?::|<[A-Za-z0-9]+>)", "(", body)
                if pattern[i + 1:i + 2] in ("+", "*", "{"):
                    if pattern.startswith("(?", start):
                        fail(path, "the app rejects a repeated (?:...) or named group; use a character class such as [\\d,]+")
                    if re.search(r"[+*?{]", body):
                        fail(path, "nested quantifiers are not allowed, e.g. (a+)+")
        elif c == "{":
            m = re.match(r"\{\d+(,\d*)?\}", pattern[i:])
            if not m:
                fail(path, "escape a literal '{' (Android rejects it)")
            i += len(m.group(0))
            if pattern[i:i + 1] == "+":
                fail(path, "possessive quantifiers are not allowed")
            continue
        elif c == "}":
            fail(path, "escape a literal '}' (Android rejects it)")
        if c in "*+?" and pattern[i + 1:i + 2] == "+":
            fail(path, "possessive quantifiers are not allowed")
        i += 1
    try:
        compile_pattern(pattern)
    except re.error as e:
        fail(path, f"pattern does not compile: {e}")
    return names


# ---- strict JSON shape ------------------------------------------------------------------------------------------------

def keys(o, allowed, path):
    for k in o:
        if k not in allowed:
            fail(f"{path}.{k}".strip("."), "unknown field")


def req(o, key, kind, path):
    p = f"{path}.{key}".strip(".")
    if key not in o:
        fail(p, "missing required field")
    v = o[key]
    ok = {"str": isinstance(v, str), "obj": isinstance(v, dict), "arr": isinstance(v, list), "bool": isinstance(v, bool),
          "num": isinstance(v, (int, float)) and not isinstance(v, bool),
          "int": isinstance(v, int) and not isinstance(v, bool)}[kind]
    if not ok:
        fail(p, f"expected {kind}, got {type(v).__name__}")
    return v


def opt(o, key, kind, path):
    return None if o.get(key) is None else req(o, key, kind, path)


def strings(a, path):
    for i, v in enumerate(a):
        if not isinstance(v, str):
            fail(f"{path}[{i}]", "expected a string")
    return a


def enum(o, key, allowed, path, optional=False):
    if optional and o.get(key) is None:
        return None
    v = req(o, key, "str", path)
    if v not in allowed:
        fail(f"{path}.{key}".strip("."), f"unknown value '{v}' (expected {', '.join(sorted(allowed))})")
    return v


def date(o, key, path, optional=False):
    if optional and o.get(key) is None:
        return None
    v = req(o, key, "str", path)
    try:
        return dt.date.fromisoformat(v)
    except ValueError:
        fail(f"{path}.{key}", f"invalid date '{v}' (use YYYY-MM-DD)")


def not_negative(v, path):
    if v < 0:
        fail(path, "must not be negative")


# ---- rules ------------------------------------------------------------------------------------------------------------

RATE_KEYS = {"rate", "unit", "pts", "per", "capId"}


def check_rate(o, path, points, warn):
    if ("rate" in o) == ("pts" in o):
        fail(path, "needs either 'rate' (cashback) or 'pts' (points), not both")
    opt(o, "capId", "str", path)
    if "rate" in o:
        if "unit" in o or "per" in o:
            fail(path, "'unit' and 'per' belong with 'pts'")
        r = req(o, "rate", "num", path)
        not_negative(r, path + ".rate")
        if r > 1:
            fail(path + ".rate", f"{r} means {r * 100:g}%: write 5% as 0.05")
        if points:
            warn.append(f"{path}: a cashback rate on a points card")
    else:
        if req(o, "unit", "str", path) != "pts":
            fail(path + ".unit", "expected 'pts'")
        not_negative(req(o, "pts", "num", path), path + ".pts")
        if req(o, "per", "int", path) <= 0:
            fail(path + ".per", "must be positive")
        if not points:
            warn.append(f"{path}: a points rate on a cashback card")


def check_rules(b, warn):
    keys(b, {"type", "id", "version", "card", "currency", "versions", "notes", "sources"}, "")
    card = req(b, "card", "obj", "")
    keys(card, {"parserId", "product"}, "card")
    opt(card, "parserId", "str", "card")
    req(card, "product", "str", "card")
    cur = req(b, "currency", "obj", "")
    keys(cur, {"type", "unit", "rounding"}, "currency")
    points = enum(cur, "type", {"cashback", "points"}, "currency") == "points"
    opt(cur, "unit", "str", "currency")
    rounding = enum(cur, "rounding", {"floor", "round", "block"}, "currency", optional=True)
    if points and rounding is None:
        fail("currency.rounding", "missing: a points card needs floor, round or block")
    if not points and rounding is not None:
        fail("currency.rounding", "only for points cards")
    versions = req(b, "versions", "arr", "")
    if not versions:
        fail("versions", "needs at least one version")
    spans = []
    for vi, v in enumerate(versions):
        p = f"versions[{vi}]"
        if not isinstance(v, dict):
            fail(p, "expected an object")
        keys(v, {"effectiveFrom", "effectiveTo", "base", "rules", "caps", "milestones", "exclude", "minPerTxnPaise", "upiP2P", "excludeForeign", "emiConverted"}, p)
        start, end = date(v, "effectiveFrom", p), date(v, "effectiveTo", p, optional=True)
        if end and end < start:
            fail(p + ".effectiveTo", "is before effectiveFrom")
        spans.append((start, end or dt.date.max, vi))
        base = req(v, "base", "obj", p)
        keys(base, RATE_KEYS, p + ".base")
        check_rate(base, p + ".base", points, warn)
        caps = {}
        for ci, c in enumerate(req(v, "caps", "arr", p)):
            cp = f"{p}.caps[{ci}]"
            keys(c, {"id", "label", "amount", "unit", "period", "after"}, cp)
            cid = req(c, "id", "str", cp)
            if cid in caps:
                fail(cp + ".id", f"'{cid}' is used twice")
            opt(c, "label", "str", cp)
            amount = req(c, "amount", "int", cp)
            not_negative(amount, cp + ".amount")
            unit = enum(c, "unit", {"inr", "pts"}, cp)
            period = enum(c, "period", {"txn", "day", "cycle", "month", "quarter", "year"}, cp)
            enum(c, "after", {"base", "none"}, cp)
            if period in ("txn", "day"):
                warn.append(f"{cp}: the app counts a '{period}' cap per statement cycle, so it will be too strict")
            if unit == "inr" and amount < 5000:
                warn.append(f"{cp}: {amount} paise is only Rs {amount / 100:g}: amounts are in paise")
            caps[cid] = 0
        ids = set()
        for ri, r in enumerate(req(v, "rules", "arr", p)):
            rp = f"{p}.rules[{ri}]"
            keys(r, {"id", "kind", "keys", "except", "channel", "network", "minPerTxnPaise"} | RATE_KEYS, rp)
            rid = req(r, "id", "str", rp)
            if rid in ids:
                fail(rp + ".id", f"'{rid}' is used twice")
            ids.add(rid)
            kind = enum(r, "kind", {"merchant", "cat", "all"}, rp)
            ks = strings(req(r, "keys", "arr", rp), rp + ".keys")
            if kind != "all" and not ks:
                fail(rp + ".keys", "is empty, so the rule never matches")
            if kind == "cat":
                for k in ks:
                    if k not in CATEGORIES and not k.startswith("c_"):
                        fail(rp + ".keys", f"'{k}' is not a CardLens category id ({', '.join(sorted(CATEGORIES))})")
            check_rate(r, rp, points, warn)
            strings(req(r, "except", "arr", rp), rp + ".except")
            enum(r, "channel", {"online", "offline"}, rp, optional=True)
            enum(r, "network", {"VISA", "MASTERCARD", "RUPAY", "AMEX", "DISCOVER", "DINERS", "UNKNOWN"}, rp, optional=True)
            m = opt(r, "minPerTxnPaise", "int", rp)
            if m is not None:
                not_negative(m, rp + ".minPerTxnPaise")
        for where, rate in [(p + ".base", base)] + [(f"{p}.rules[{i}]", r) for i, r in enumerate(v["rules"])]:
            cid = rate.get("capId")
            if cid is not None:
                if cid not in caps:
                    fail(where + ".capId", f"no cap with id '{cid}'")
                caps[cid] += 1
        for cid, used in caps.items():
            if not used:
                warn.append(f"{p}: cap '{cid}' is not used by any rate")
        for mi, m in enumerate(req(v, "milestones", "arr", p)):
            mp = f"{p}.milestones[{mi}]"
            keys(m, {"id", "period", "spend", "bonus", "paidAs", "unit", "exclude"}, mp)
            req(m, "id", "str", mp)
            # R79: "cardYear" is for milestones only; "unit" and "exclude" are optional.
            period = enum(m, "period", {"txn", "day", "cycle", "month", "quarter", "year", "cardYear"}, mp)
            if enum(m, "unit", {"inr", "pts"}, mp, optional=True) == "pts" and not points:
                warn.append(f"{mp}: a points bonus on a cashback card")
            if m.get("exclude") is not None:
                for k in strings(req(m, "exclude", "arr", mp), mp + ".exclude"):
                    if k not in CATEGORIES and not k.startswith("c_"):
                        fail(mp + ".exclude", f"'{k}' is not a CardLens category id")
            notes = " ".join(str(n) for n in b.get("notes") or []).lower()
            if period == "year" and "calendar year" not in notes and "which year" not in notes:
                warn.append(f"{mp}: a 'year' is the calendar year: if the bank counts the card's year, use 'cardYear', otherwise say in notes which year it is")
            not_negative(req(m, "spend", "int", mp), mp + ".spend")
            not_negative(req(m, "bonus", "int", mp), mp + ".bonus")
            if enum(m, "paidAs", {"voucher", "statement"}, mp, optional=True) is None:
                warn.append(f"{mp}: no 'paidAs', so the app takes it as a gift voucher and leaves it out of expected rewards")
        for k in strings(req(v, "exclude", "arr", p), p + ".exclude"):
            if k not in CATEGORIES and not k.startswith("c_"):
                fail(p + ".exclude", f"'{k}' is not a CardLens category id")
        not_negative(req(v, "minPerTxnPaise", "int", p), p + ".minPerTxnPaise")
        req(v, "upiP2P", "bool", p)
        req(v, "excludeForeign", "bool", p)
        enum(v, "emiConverted", {"lose", "keep"}, p, optional=True)
    spans.sort()
    for (s1, e1, i1), (s2, e2, i2) in zip(spans, spans[1:]):
        if s2 <= e1:
            fail(f"versions[{i2}]", f"overlaps versions[{i1}]: end that one the day before {s2}")
    strings(req(b, "notes", "arr", ""), "notes")
    for i, s in enumerate(req(b, "sources", "arr", "")):
        if not isinstance(s, list):
            fail(f"sources[{i}]", 'expected ["title", "https://..."]')
        strings(s, f"sources[{i}]")
    if not b["sources"]:
        warn.append("sources: empty. Every rate and cap should be traceable to a page")


# ---- parser -----------------------------------------------------------------------------------------------------------

REQUIRED_FIELDS = {"periodStart": "date", "periodEnd": "date", "statementDate": "date", "dueDate": "date",
                   "opening": "amount", "credits": "amount", "totalDue": "amount", "minDue": "amount"}
OTHER_FIELDS = {"debits": "amount", "purchases": "amount", "cash": "amount", "finance": "amount",
                "creditLimit": "amount", "available": "amount", "last4": "many"}


def check_parser(b, warn):
    keys(b, {"type", "id", "version", "bank", "product", "fingerprint", "password", "extraction", "fields", "rows", "kinds", "rewards", "reconcile"}, "")
    req(b, "bank", "str", "")
    req(b, "product", "str", "")
    fp = req(b, "fingerprint", "obj", "")
    keys(fp, {"all", "any", "none"}, "fingerprint")
    for k in ("all", "any", "none"):
        strings(req(fp, k, "arr", "fingerprint"), "fingerprint." + k)
    if not fp["all"]:
        fail("fingerprint.all", "needs at least one phrase, or the pack can never reach the score of 60")
    if len(fp["all"]) + len(fp["any"]) < 2:
        warn.append("fingerprint: use two or more phrases (bank and product) so it cannot claim another card's statement")
    if b.get("password") is not None:
        pw = req(b, "password", "obj", "")
        keys(pw, {"hint"}, "password")
        req(pw, "hint", "str", "password")
    enum(b, "extraction", {"reading", "positioned"}, "")
    fields = req(b, "fields", "obj", "")
    for name, f in fields.items():
        p = "fields." + name
        if not isinstance(f, dict):
            fail(p, "expected an object")
        keys(f, {"re", "date", "amount", "window", "many"}, p)
        names = guard(req(f, "re", "str", p), p)
        if "v" not in names:
            fail(p + ".re", "needs a (?<v>...) group")
        opt(f, "date", "str", p), opt(f, "amount", "bool", p), opt(f, "window", "int", p), opt(f, "many", "bool", p)
        want = REQUIRED_FIELDS.get(name) or OTHER_FIELDS.get(name)
        if want is None:
            warn.append(f"{p}: the app does not read this field")
        elif want == "date" and not f.get("date"):
            fail(p, "needs 'date' with its format, e.g. \"dd MMM yyyy\"")
        elif want == "amount" and not f.get("amount"):
            fail(p, 'needs "amount": true')
    for name in REQUIRED_FIELDS:
        if name not in fields:
            fail("fields." + name, "missing: the app cannot import a statement without it")
    if "debits" not in fields and "purchases" not in fields:
        fail("fields.debits", "missing: add 'debits', or 'purchases' and 'cash'")
    rows = req(b, "rows", "obj", "")
    keys(rows, {"section", "skip", "line", "date", "credit", "join"}, "rows")
    sec = req(rows, "section", "obj", "rows")
    keys(sec, {"start", "end"}, "rows.section")
    guard(req(sec, "start", "str", "rows.section"), "rows.section.start")
    if opt(sec, "end", "str", "rows.section"):
        guard(sec["end"], "rows.section.end")
    for i, s in enumerate(strings(rows.get("skip") or [], "rows.skip")):
        guard(s, f"rows.skip[{i}]")
    names = guard(req(rows, "line", "str", "rows"), "rows.line")
    for g in ("date", "desc", "amt"):
        if g not in names:
            fail("rows.line", f"needs a (?<{g}>...) group")
    req(rows, "date", "str", "rows")
    if rows.get("credit") is not None:
        c = req(rows, "credit", "obj", "rows")
        keys(c, {"group", "values"}, "rows.credit")
        if req(c, "group", "str", "rows.credit") not in names:
            fail("rows.credit.group", "is not a named group of rows.line")
        strings(req(c, "values", "arr", "rows.credit"), "rows.credit.values")
    else:
        warn.append("rows.credit: missing, so payments and refunds are read as purchases unless a 'kinds' entry names them")
    if rows.get("join") is not None:
        j = req(rows, "join", "obj", "rows")
        keys(j, {"continuation", "max"}, "rows.join")
        guard(req(j, "continuation", "str", "rows.join"), "rows.join.continuation")
        not_negative(req(j, "max", "int", "rows.join"), "rows.join.max")
    for i, k in enumerate(req(b, "kinds", "arr", "")):
        keys(k, {"re", "kind"}, f"kinds[{i}]")
        guard(req(k, "re", "str", f"kinds[{i}]"), f"kinds[{i}]")
        enum(k, "kind", TXN_KINDS, f"kinds[{i}]")
    if b.get("rewards") is not None:
        r = req(b, "rewards", "obj", "")
        keys(r, {"earned", "opening", "closing", "adjusted"}, "rewards")
        for name in r:
            if r[name] is None:
                continue
            p = "rewards." + name
            keys(r[name], {"re", "unit", "window"}, p)
            if "v" not in guard(req(r[name], "re", "str", p), p):
                fail(p + ".re", "needs a (?<v>...) group")
            enum(r[name], "unit", {"pts", "inr"}, p)
            opt(r[name], "window", "int", p)
    rec = req(b, "reconcile", "obj", "")
    keys(rec, {"tolerancePaise"}, "reconcile")
    t = req(rec, "tolerancePaise", "int", "reconcile")
    not_negative(t, "reconcile.tolerancePaise")
    if t > 100:
        warn.append("reconcile.tolerancePaise: above Re 1, which can hide a missing row")


# ---- sms --------------------------------------------------------------------------------------------------------------

def check_sms(b, warn):
    keys(b, {"type", "id", "version", "otpBlock", "banks", "cards", "notices", "statementMatch", "rewardConfirmations"}, "")
    strings(b.get("otpBlock") or [], "otpBlock")
    banks = req(b, "banks", "arr", "")
    bank_ids = set()
    otp_only = set(BUILTIN_OTP_ONLY)
    for bank in banks:
        otp_only |= set(bank.get("otpOnlySenders") or [])
    for i, bank in enumerate(banks):
        p = f"banks[{i}]"
        keys(bank, {"id", "name", "senders", "otpOnlySenders", "templates", "ignore", "sharedWithAccount", "optIn", "rewardsOnly", "note"}, p)
        bank_ids.add(req(bank, "id", "str", p))
        req(bank, "name", "str", p)
        for s in strings(req(bank, "senders", "arr", p), p + ".senders") + strings(bank.get("otpOnlySenders") or [], p + ".otpOnlySenders"):
            if not re.fullmatch(r"[A-Z0-9]{3,8}", s):
                fail(p + ".senders", f"'{s}': use the bare code, e.g. HDFCBK, not AX-HDFCBK-S")
        for s in bank["senders"]:
            if s in otp_only:
                fail(p + ".senders", f"'{s}' only sends OTPs, so the app rejects it as a normal sender")
        strings(bank.get("ignore") or [], p + ".ignore")
        for k in ("sharedWithAccount", "optIn", "rewardsOnly"):
            opt(bank, k, "bool", p)
        opt(bank, "note", "str", p)
        ids = set()
        for j, t in enumerate(req(bank, "templates", "arr", p)):
            q = f"{p}.templates[{j}]"
            keys(t, {"id", "kind", "via", "product", "cardDigits", "date", "re", "example", "like", "note", "rateGroup", "onlyCardOfBank"}, q)
            tid = req(t, "id", "str", q)
            if tid in ids:
                fail(q + ".id", f"'{tid}' is used twice")
            ids.add(tid)
            kind = enum(t, "kind", SMS_KINDS, q)
            for k in ("via", "product", "note", "rateGroup"):
                opt(t, k, "str", q)
            opt(t, "cardDigits", "int", q), opt(t, "onlyCardOfBank", "bool", q)
            code = enum(t, "date", SMS_DATES, q)
            names = guard(req(t, "re", "str", q), q + ".re")
            like, example = req(t, "like", "str", q), req(t, "example", "str", q)
            if sum(c not in "%_" and not c.isspace() for c in like) < 4:
                fail(q + ".like", "needs at least 4 characters besides %, _ and spaces")
            if kind in ("spend", "refund", "reversal", "payment", "declined") and "amt" not in names:
                fail(q + ".re", f"a {kind} needs an (?<amt>...) group")
            if kind == "spend" and "mer" not in names:
                warn.append(f"{q}: no (?<mer>...) group, so the merchant stays unknown")
            if "card" not in names and not t.get("product"):
                if kind != "payment":
                    fail(q, "needs a (?<card>...) group or a 'product', or the app cannot tell which card it is")
                warn.append(f"{q}: no card digits or product, so the app cannot link this message to a card")
            if code != "sms" and "date" not in names:
                fail(q + ".date", f"'{code}' needs a (?<date>...) group; use 'sms' for the message's own date")
            if not compile_pattern(t["re"]).search(example):
                fail(q + ".example", "does not match the template's own pattern")
            if not like_match(like, example):
                fail(q + ".like", "does not match the example, so the app would never read this SMS")
    for i, c in enumerate(req(b, "cards", "arr", "")):
        p = f"cards[{i}]"
        keys(c, {"bank", "match", "parserId", "product", "rewardSenders", "rewardLag", "onlyCardOfBank", "cardDigits"}, p)
        for k in ("bank", "match", "product"):
            req(c, k, "str", p)
        if re.search(r"\d{4}", c["match"]):
            fail(p + ".match", "write 'last4' (or 'last5'), never real card digits")
        opt(c, "parserId", "str", p), opt(c, "rewardLag", "int", p), opt(c, "cardDigits", "int", p), opt(c, "onlyCardOfBank", "bool", p)
        strings(c.get("rewardSenders") or [], p + ".rewardSenders")
        if c["bank"] not in bank_ids:
            warn.append(f"{p}: bank '{c['bank']}' is not in this pack, so it must be one of the app's own")
    for i, n in enumerate(req(b, "notices", "arr", "")):
        p = f"notices[{i}]"
        keys(n, {"bank", "from", "text"}, p)
        req(n, "bank", "str", p), date(n, "from", p), req(n, "text", "str", p)
    m = req(b, "statementMatch", "obj", "")
    keys(m, {"amountTolerancePaise", "daysAfterSms", "daysBeforeSms"}, "statementMatch")
    for k in ("amountTolerancePaise", "daysAfterSms", "daysBeforeSms"):
        req(m, k, "int", "statementMatch")
    cards = req(req(b, "rewardConfirmations", "obj", ""), "cards", "obj", "rewardConfirmations")
    strings(list(cards.values()), "rewardConfirmations.cards")


def like_match(phrase, text):
    """SQLite: body LIKE '%phrase%' (ASCII case-insensitive, % = any run, _ = any one character)."""
    rx = "".join(".*" if c == "%" else "." if c == "_" else re.escape(c) for c in phrase)
    return re.search(rx, text, re.S | re.I | re.ASCII) is not None


# ---- lounges ----------------------------------------------------------------------------------------------------------

LOUNGE_PER = {"cycle", "month", "quarter", "half", "year"}


def visits_count(o, path):
    if req(o, "visits", "int", path) <= 0:
        fail(path + ".visits", "must be positive")


def check_lounges(b, warn):
    keys(b, {"type", "id", "version", "card", "versions", "notes", "sources"}, "")
    card = req(b, "card", "obj", "")
    keys(card, {"parserId", "product"}, "card")
    opt(card, "parserId", "str", "card")
    req(card, "product", "str", "card")
    versions = req(b, "versions", "arr", "")
    if not versions:
        fail("versions", "needs at least one version")
    spans = []
    for vi, v in enumerate(versions):
        p = f"versions[{vi}]"
        if not isinstance(v, dict):
            fail(p, "expected an object")
        keys(v, {"effectiveFrom", "effectiveTo", "allowances"}, p)
        start, end = date(v, "effectiveFrom", p), date(v, "effectiveTo", p, optional=True)
        if end and end < start:
            fail(p + ".effectiveTo", "is before effectiveFrom")
        spans.append((start, end or dt.date.max, vi))
        ids = set()
        for ai, a in enumerate(req(v, "allowances", "arr", p)):
            ap = f"{p}.allowances[{ai}]"
            if not isinstance(a, dict):
                fail(ap, "expected an object")
            keys(a, {"id", "where", "visits", "per", "atMost", "network", "pass", "spend", "orElse", "note"}, ap)
            aid = req(a, "id", "str", ap)
            if aid in ids:
                fail(ap + ".id", f"'{aid}' is used twice")
            ids.add(aid)
            enum(a, "where", {"domestic", "international", "both", "railway"}, ap)
            enum(a, "per", LOUNGE_PER, ap)
            if "visits" not in a:
                fail(ap + ".visits", "missing required field (null means unlimited)")
            if a["visits"] is not None:
                visits_count(a, ap)
            most = opt(a, "atMost", "obj", ap)
            if most is not None:
                keys(most, {"visits", "per"}, ap + ".atMost")
                visits_count(most, ap + ".atMost")
                enum(most, "per", LOUNGE_PER, ap + ".atMost")
            enum(a, "network", {"VISA", "MASTERCARD", "RUPAY", "AMEX", "DISCOVER", "DINERS"}, ap, optional=True)
            for k in ("pass", "orElse", "note"):
                text = opt(a, k, "str", ap)
                if text is not None and not text.strip():
                    fail(f"{ap}.{k}", "must not be blank")
            if re.search(r"\d{4,}", a.get("pass") or ""):
                fail(ap + ".pass", "only the name of the pass, never its number")
            spend = opt(a, "spend", "obj", ap)
            voucher = False
            if spend is not None:
                sp = ap + ".spend"
                keys(spend, {"amount", "over", "unlocks", "exclude"}, sp)
                amount = req(spend, "amount", "int", sp)
                if amount <= 0:
                    fail(sp + ".amount", "must be positive")
                if amount < 100000:
                    warn.append(f"{sp}: {amount} paise is only Rs {amount / 100:g}: amounts are in paise")
                over = enum(spend, "over", {"cycle", "month", "quarter", "half", "last3"}, sp)
                voucher = enum(spend, "unlocks", {"next", "voucher"}, sp) == "voucher"
                for k in strings(req(spend, "exclude", "arr", sp), sp + ".exclude"):
                    if k not in CATEGORIES and not k.startswith("c_"):
                        fail(sp + ".exclude", f"'{k}' is not a CardLens category id")
                if voucher and a["visits"] is None:
                    fail(ap + ".visits", "a voucher needs a number of visits")
                if voucher and over == "last3":
                    fail(sp + ".over", "a voucher cannot be counted over 'last3'")
            if a.get("orElse") is not None and not voucher:
                fail(ap + ".orElse", "only with a voucher")
    spans.sort()
    for (s1, e1, i1), (s2, e2, i2) in zip(spans, spans[1:]):
        if s2 <= e1:
            fail(f"versions[{i2}]", f"overlaps versions[{i1}]: end that one the day before {s2}")
    strings(req(b, "notes", "arr", ""), "notes")
    for i, s in enumerate(req(b, "sources", "arr", "")):
        if not isinstance(s, list):
            fail(f"sources[{i}]", 'expected ["title", "https://..."]')
        strings(s, f"sources[{i}]")
    if not b["sources"]:
        warn.append("sources: empty. Every number of visits and spend should be traceable to a page")


# ---- envelope ---------------------------------------------------------------------------------------------------------

def check_body(text):
    def no_dupes(pairs):
        seen = {}
        for k, v in pairs:
            if k in seen:
                fail(k, "appears twice in the same object")
            seen[k] = v
        return seen
    try:
        body = json.loads(text, object_pairs_hook=no_dupes)
    except json.JSONDecodeError as e:
        fail("$", f"invalid JSON: {e}")
    if not isinstance(body, dict):
        fail("$", "expected an object")
    kind = enum(body, "type", {"rules", "parser", "sms", "lounges"}, "")
    for k in ("id", "version"):
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", req(body, k, "str", "")):
            fail(k, "use letters, digits, dot, dash and underscore only")
    warn = []
    {"rules": check_rules, "parser": check_parser, "sms": check_sms, "lounges": check_lounges}[kind](body, warn)
    for n in re.findall(r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)", text):
        d = [int(c) for c in re.sub(r"\D", "", n)][::-1]
        if sum(d[::2]) + sum(sum(divmod(2 * x, 10)) for x in d[1::2]) and (sum(d[::2]) + sum(sum(divmod(2 * x, 10)) for x in d[1::2])) % 10 == 0:
            fail("$", "contains what looks like a full card number")
    if re.search(r"(?<!\d)\d{9,}(?!\d)", text):
        warn.append("contains a number of 9 or more digits: make sure it is made up, not a real reference or account number")
    return body, warn


def envelope(body, payload, sig=None):
    e = {"pack": "cardlens", "format": 1, "type": body["type"], "id": body["id"], "version": body["version"],
         "minApp": MIN_APP, "payload": base64.b64encode(payload).decode()}
    if sig:
        e["sig"] = sig
    text = json.dumps(e)
    if len(payload) > MAX_PAYLOAD or len(text.encode()) > MAX_ENVELOPE:
        fail("$", "pack is too large for the app (192 KB body)")
    return text


def verify(text):
    e = json.loads(text)
    if e.get("pack") != "cardlens" or e.get("format") != 1:
        fail("$", "not a CardLens pack")
    body, warn = check_body(base64.b64decode(e["payload"], validate=True).decode())
    for k in ("type", "id", "version"):
        if e.get(k) != body[k]:
            fail(k, "header does not match the body")
    return e, body, warn


def openssl(*args):
    return subprocess.run(["openssl", *args], check=True, capture_output=True).stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["check", "build", "verify", "keygen", "sign"])
    ap.add_argument("file")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--key")
    ap.add_argument("--key-id", default="owner-2026")
    a = ap.parse_args()
    if a.command == "keygen":
        if os.path.exists(a.file):
            sys.exit("Refusing to overwrite an existing key")
        old = os.umask(0o077)
        openssl("genpkey", "-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256", "-outform", "DER", "-out", a.file)
        os.umask(old)
        spki = base64.b64encode(openssl("pkey", "-inform", "DER", "-in", a.file, "-pubout", "-outform", "DER")).decode()
        print("Private key saved. Keep it on this computer and never upload it.\nPublic entry for the app's trusted signers:")
        print(json.dumps({"keyId": a.key_id, "spki": spki}))
        return
    raw = open(a.file, "rb").read()
    if a.command == "verify":
        e, body, warn = verify(raw.decode())
        print(f"OK {body['type']} {body['id']} {body['version']} · {'signed by ' + e['sig']['keyId'] + ' (signature not checked here)' if e.get('sig') else 'unsigned'}")
    else:
        body, warn = check_body(raw.decode())
        if a.command == "check":
            print(f"OK {body['type']} {body['id']} {body['version']}")
        else:
            if not a.out or not a.out.endswith(".cardlens"):
                sys.exit("Give an output name ending in .cardlens")
            payload = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
            sig = None
            if a.command == "sign":
                if not a.key:
                    sys.exit("sign needs --key")
                with tempfile.NamedTemporaryFile() as t:
                    t.write(payload)
                    t.flush()
                    value = openssl("dgst", "-sha256", "-sign", a.key, "-keyform", "DER", t.name)
                sig = {"alg": "ES256", "keyId": a.key_id, "value": base64.b64encode(value).decode()}
            text = envelope(body, payload, sig)
            verify(text)
            with open(a.out, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"Wrote {a.out} · {'signed' if sig else 'unsigned'} · {len(text)} bytes")
    for w in warn:
        print("WARNING " + w)


if __name__ == "__main__":
    try:
        main()
    except Bad as e:
        sys.exit(f"REJECTED {e}")
