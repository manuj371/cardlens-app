---
name: "cardlens-statement-parser-pack"
description: "Build an importable CardLens statement parser pack (.cardlens, data only) for a new bank or card, or for a built-in one whose statement layout changed, from its PDF statements, tested by reconciliation, without changing app code."
---

# CardLens statement parser pack

Makes one file, `<id>.cardlens`, that teaches CardLens to read a bank's credit card statement. It is data only: phrases and patterns, never code. Everything needed is in this folder. Do not look for the CardLens source or its tools.

Files: `scripts/run_parser.py` (reads PDFs like the app, tests the pack), `scripts/cardlens_pack.py` (strict check and builder), `references/app-parsers.md` (cards the app already reads).

## 1. Ask first
Ask in one go, and wait for the PDFs before writing patterns:
1. **Bank and exact card name.** If the app already reads it (first table of `references/app-parsers.md`), say so and ask what is going wrong before continuing. **If the app reads another card of the same bank**, try that parser first: in the app, Edit card, "Statement parser", **Choose** or **Change**, pick the bank's built-in one, save, import one statement. If its totals match, no pack is needed.
2. **At least two statement PDFs** of that card from different months, three or more if possible. Best mix: a refund, a fee or EMI, a foreign spend, and a month with a credit balance.
3. **Password.** Prefer an unlocked copy made on their computer: `qpdf --password=THEIRS --decrypt in.pdf out.pdf`. Not "print to PDF", which changes the text. Otherwise they can attach a one-line text file with the password. Never repeat it.
4. **Password hint** to show in the app, e.g. "First 4 letters of name + DDMM of birth".
5. **Rewards:** does the statement print points per purchase, or a total?

Say plainly that you will read the PDFs in this workspace, not on the phone, and that masked lines reach the AI model. If they do not want that, stop.

## 2. Look at the statement
The tools keep extracted text in `cardlens-work/`, which git ignores. Put unlocked PDFs and the password file there too, never elsewhere in a git repository. Run from this skill's folder:
```
python3 scripts/run_parser.py setup
python3 scripts/run_parser.py view a.pdf --mode positioned
python3 scripts/run_parser.py view a.pdf --mode reading
```
`setup` needs a JDK and downloads PDFBox from PyPI. If it cannot, say the pack cannot be tested here and stop: other PDF tools give different text, so an untested pack will probably fail.

Pick the mode where each transaction is **one line** with date, description and amount. `view` shows every digit as 9. Do not print unmasked text.

## 3. Write `body.json`
```json
{
  "type": "parser", "id": "examplebank.saver", "version": "2026-12-22",
  "bank": "Example Bank", "product": "Saver",
  "fingerprint": { "all": ["Example Bank Limited"], "any": ["Example Saver Credit Card"], "none": [] },
  "password": { "hint": "First 4 letters of name + DDMM of birth" },
  "extraction": "positioned",
  "fields": {
    "periodStart":   { "re": "^Statement Period (?<v>\\d{2} [A-Za-z]{3} \\d{4}) to", "date": "dd MMM yyyy" },
    "periodEnd":     { "re": "^Statement Period .+ to (?<v>\\d{2} [A-Za-z]{3} \\d{4})$", "date": "dd MMM yyyy" },
    "statementDate": { "re": "^Statement Date (?<v>\\d{2} [A-Za-z]{3} \\d{4})$", "date": "dd MMM yyyy" },
    "dueDate":       { "re": "^Payment Due Date (?<v>\\d{2} [A-Za-z]{3} \\d{4})$", "date": "dd MMM yyyy" },
    "opening":  { "re": "^Previous Balance (?<v>-?[\\d,]+\\.\\d{2})$", "amount": true },
    "debits":   { "re": "^Purchases and Charges (?<v>[\\d,]+\\.\\d{2})$", "amount": true },
    "credits":  { "re": "^Payments and Credits (?<v>[\\d,]+\\.\\d{2})$", "amount": true },
    "totalDue": { "re": "^Total Amount Due (?<v>-?[\\d,]+\\.\\d{2})$", "amount": true },
    "minDue":   { "re": "^Minimum Amount Due (?<v>-?[\\d,]+\\.\\d{2})$", "amount": true },
    "last4":    { "re": "XXXX XXXX XXXX (?<v>\\d{4})", "many": true }
  },
  "rows": {
    "section": { "start": "^Domestic Transactions", "end": "^Reward Summary" },
    "skip": ["^Date Description Amount$"],
    "line": "^(?<date>\\d{2} [A-Za-z]{3} \\d{4}) (?<desc>.+?) (?<amt>[\\d,]+\\.\\d{2})(?: (?<cr>Cr))?$",
    "date": "dd MMM yyyy",
    "credit": { "group": "cr", "values": ["Cr"] },
    "join": null
  },
  "kinds": [ { "re": "^PAYMENT RECEIVED", "kind": "PAYMENT" } ],
  "rewards": { "earned": { "re": "^Points Earned (?<v>[\\d,]+)$", "unit": "pts" } },
  "reconcile": { "tolerancePaise": 2 }
}
```
**version** is the day the statements were last checked, always `yyyy-MM-dd`. The app shows it as "As of …".

**Id.** Lowercase `bank.card`; for a card in the second table of `references/app-parsers.md`, the id given there. Never `manual`. A parserId from its first table only to replace that built-in parser (section 6). Keep the same id in later versions and change only `version`.

**Fields.** All eight dates and amounts except `debits` are compulsory, plus `debits`, or `purchases` with `cash`. Optional: `finance`, `creditLimit`, `available`, `last4`. The value is always in a group named `v`. When a value sits on a later line, add `"window": 2`: the pattern then sees that line joined with the next two.

**Fingerprint.** Every `all` phrase must appear (40 points); one `any` phrase adds 40, a matching row 20. The app needs 60. A `none` phrase takes 100 away. Use the bank's legal name and the product name, never the customer's.

**Rows.** `date`, `desc` and `amt` groups are compulsory; `cr` (credit marker), `pts`, `fx`, `fxAmt` are optional. `join` glues wrapped descriptions: `{ "continuation": "^[A-Z ]+$", "max": 1 }`; add it only if the wrapped text matters. PDFs sometimes split words (`S ept`) or put a label on two lines: allow for it in the pattern. A date without a year works with format `ddMMM`; the year comes from the period.

**Kinds.** First match wins: `PAYMENT`, `REFUND`, `CASHBACK`, `FEE`, `GST`, `INTEREST`, `EMI_PRINCIPAL`, `EMI_CONVERSION_CREDIT`, `CASH_ADVANCE`, `PURCHASE`, `OTHER_DEBIT`, `OTHER_CREDIT`. The app already knows common wording (CASHBACK, BILL PAYMENT, IGST, ANNUAL FEE…), so add only what it misses.
**EMI matters for rewards:** the credit that turns a purchase into EMI must be `EMI_CONVERSION_CREDIT`, never `REFUND`, `PAYMENT` or `OTHER_CREDIT`; the monthly instalment is `EMI_PRINCIPAL` and its interest `INTEREST`. The app pairs that credit with a purchase of exactly the same amount up to 60 days before it, and takes the reward back on cards whose rules say so. If a test statement has such a purchase, check that its rows get these kinds.

**Patterns.** At most 500 characters. No lookaround, back-references, `(a+)+`, repeated `(?:…)`, or unescaped `{` `}`. Plain groups are `(?:…)`. Only these names: v, amt, card, mer, date, pts, pct, holder, rate, desc, cr, fx, fxAmt.

## 4. Test until it passes
```
python3 scripts/cardlens_pack.py check body.json
python3 scripts/run_parser.py test body.json a.pdf b.pdf --gaps
```
- `off by` means a row is missing, doubled or has the wrong sign. Fix the pattern. Never raise the tolerance to hide it.
- Read every line under `section lines not used as rows`. Each must be a heading, a wrapped description or an address line, not a purchase.
- Ask the user to confirm the number of transactions on one statement.
- Keep one statement out while writing patterns and test it last.
- If a statement from another bank is available, test it too: it must score under 60.
- With a single PDF, finish only if the user accepts that other months are untested, and say so.

## 5. Build and deliver
```
python3 scripts/cardlens_pack.py build body.json examplebank.saver.cardlens
```
Send only the `.cardlens` file. Report: statements tested and months, rows, whether all reconciled, and anything not read (EMI plans, per-row rewards, foreign amounts). Then delete the work folder and any PDFs and password file here.

## 6. Import, and what the app does today
1. Settings, **Packs**, **Install a pack…**, choose the file. "Not signed" is expected.
2. **Test on a statement…**, then **Install pack** (or **Install anyway** in the review).
3. Tap **Add card**, fill in the card and save it. Then import its statement.

Or skip step 3: Import, **New card**, choose the PDF. The app finds the card from the statement and offers to create it.

**The card is already in the app:** Edit card, "Statement parser", **Choose** (or **Change**), **Import a file** or pick the pack under "Packs on this phone", then Save. The card keeps its rules, lounges and old statements. Its next statements are read with this pack.

**Another card of the same bank** can use the pack too, chosen the same way. The app warns "Not tested on this card": that is expected. Another bank's card can't.

As of December 2026. A backup keeps the pack, marked not verified. Removing the pack keeps the card and its old statements. An older app may not offer the card or may drop the pack on restore; if the user's app behaves differently, follow what they see.

**A bank the app already reads** (`references/app-parsers.md`), when the bank changed its statement layout: a pack whose `id` is that card's built-in parserId replaces the built-in parser.
- `id` is the parserId in the table and `bank` is the bank in the same row; a pack for another bank is refused. `product` is one of its cards.
- Test on at least one old and one new statement. On the old one the pack must either read it correctly or score under 60: the app uses the built-in parser when the pack doesn't recognise a statement, fails on it, or its totals don't match.
- Name what changed in the layout in your report.
- A pack reads no EMI plans and no card number per transaction. Say what is lost on the statements it reads.
- After installing, skip step 3 and import as usual. The preview says whether the pack or the built-in parser read the statement. "Test on a statement…" tries the pack alone.

Turning the pack off or removing it brings the built-in parser back. Cards, rules, tags and statements stay. If the layout has not changed, do not make such a pack. An older CardLens installs such a pack but never uses it, so ask the user to update the app first.

## Rules
- Never put real names, card numbers, amounts or merchants with dates in the pack or the chat. Examples use `1111` and `TEST USER`.
- Never ask for or handle a private signing key.
- Do not commit or push anything to git.
