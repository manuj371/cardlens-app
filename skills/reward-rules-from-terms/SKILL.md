---
name: "cardlens-reward-rules-from-terms"
description: "Read a credit card's official reward terms, MITC, FAQ and exclusion lists on the web and produce two CardLens files: reward rules (rates, caps, milestones, exclusions, dates) checked against statements, and lounge access (free visits and the spend that unlocks them)."
---

# CardLens reward rules pack

Makes up to two files: `rules.<card>.cardlens`, what a card earns, and `lounges.<card>.cardlens`, its free lounge visits. No lounge access on the card: only the first. Every rate, cap, exclusion and number of visits is traced to a page. Everything needed is in this folder. Do not look for the CardLens source or its tools.

Files: `scripts/try_rules.py` (runs purchases through the app's reward engine), `scripts/cardlens_pack.py` (strict check and builder), `references/app-names.md` (card, category and merchant names the app uses).

## 1. Ask first
Ask in one go:
1. **The card: its name, or a link to the bank's page for it.** Either is enough. From a name, find the bank's official page yourself and show the link. From a link, read the card name off the page. Confirm the exact variant, and the network if it comes in several (Visa, RuPay…). A terms PDF they attach is welcome too.
2. **The card's name in CardLens.** The product name must match: see `references/app-names.md`. A card that is not there can still be added in the app by typing its bank and name; ask how it is spelled there. It needs no statement parser for its rules, only for importing statements (the `cardlens-statement-parser-pack` skill).
3. **Value of a point**, for the way they redeem. Not needed for cashback.
4. **Choices the terms leave open:** chosen packs or merchants, Prime or other membership, which UPI app.
5. **Proof, optional but valuable:** one or two statements' purchases (date, merchant, category, amount) and what was credited. A CSV or a paste is enough; they can leave names out.

Look up the terms while waiting. If a page will not open, ask them to attach it as a PDF or paste the text; do not fill the gap from memory. Do not guess an answer to 2 or 4.

## 2. Read the terms
In order of trust:
1. The bank's product page, terms PDF, MITC, FAQ, exclusion list and **revision notices**. Always search for the newest one.
2. The co-brand partner's own pages.
3. Other sites, only to find what to look up. Mark anything that rests on them in `notes`.
4. The user's own statements, to check the terms rather than replace them. When they disagree, first rule out a purchase turned into EMI, a refund, the rounding, the minimum per transaction and a reward credited a statement later. Use a figure from statements instead of the published one only when single purchases with printed rewards show it in more than one statement. Never work out a cap or a base rate from a total alone. Say in `notes` where the file differs from the terms, and ask the user.

Collect: base rate; higher rates by merchant, category, online or in store, network; every cap with its unit, period, what shares it, and what is earned after it; milestones; exclusions; what happens to the reward when a purchase is turned into EMI later (look for "EMI conversion", "reversed", "clawback" in the terms and the EMI page); minimum spend; UPI and foreign spends; when rewards are credited; lounge access (section 4). **Check each rate for a cap separately**, including utilities, telecom, insurance, grocery and UPI. Where sources disagree, say so and ask.

## 3. Write `body.json`
```json
{
  "type": "rules", "id": "rules.examplebank-saver", "version": "2026-12-22",
  "card": { "parserId": "hsbc.cc", "product": "Live+" },
  "currency": { "type": "cashback" },
  "versions": [{
    "effectiveFrom": "2026-07-26", "effectiveTo": null,
    "base": { "rate": 0.015 },
    "rules": [
      { "id": "r0", "kind": "merchant", "keys": ["Uber", "Ola"], "rate": 0, "except": [] },
      { "id": "r1", "kind": "cat", "keys": ["food", "groceries"], "rate": 0.10, "capId": "c1", "except": [] }
    ],
    "caps": [{ "id": "c1", "label": "10% cashback cap", "amount": 120000, "unit": "inr", "period": "cycle", "after": "base" }],
    "milestones": [],
    "exclude": ["fuel", "rent", "jewellery", "fastag"],
    "minPerTxnPaise": 0, "upiP2P": false, "excludeForeign": false
  }],
  "notes": ["Cashback is credited on the next statement."],
  "sources": [["Live+ terms (hsbc.co.in)", "https://…"]]
}
```
- **version** is the day the terms were last checked, always `yyyy-MM-dd`. The app shows it as "As of …".
- **card:** copy `parserId` and `product` exactly from the reference list. For any other card, `"parserId": null` and the product name as it is in the app.
- **Points card:** `"currency": { "type": "points", "unit": "CashPoints", "rounding": "floor" }` and rates as `{ "unit": "pts", "pts": 5, "per": 100 }`. Rounding: `floor` (exact points rounded down), `round` (nearest), `block` (only full ₹100 or ₹150 blocks count).
- **Money is in paise:** ₹1,200 is `120000`. Points caps use `"unit": "pts"` and plain points. Milestone `spend` is always paise, and so is `bonus` unless the milestone says `"unit": "pts"`.
- **Milestone `"paidAs"`:** `"voucher"` (gift voucher or anything that comes outside the statement; it stays out of expected rewards) or `"statement"`. Always write it.
- **Milestones**, one entry per step:
  ```json
  "milestones": [
    { "id": "m1", "period": "cardYear", "spend": 40000000, "bonus": 10000, "unit": "pts", "paidAs": "statement", "exclude": ["fees"] },
    { "id": "m2", "period": "quarter", "spend": 15000000, "bonus": 150000, "paidAs": "voucher" }
  ]
  ```
  - **period:** `cycle`, `month`, `quarter`, `year` (calendar), or `cardYear` (12 months from the card's renewal month). **For every yearly milestone, find in the terms which year it is:** "anniversary", "membership year" or "from the card's opening date" is `cardYear`. Not said: `year`, and say so in `notes`. The renewal month is never in a pack: every owner sets their own in the app.
  - **bonus** is what this step adds. "7,500 points at ₹8 lakh, 15,000 in all at ₹15 lakh" is two steps of 7,500.
  - **unit:** `"pts"` when the bank pays the bonus in points or miles: `bonus` is then the plain number of points, worth what the owner's point is worth. Left out: paise.
  - **exclude:** the categories that don't count towards this milestone. It replaces the version's `exclude` for it; left out, the version's list is used. When the terms name their own list, write it (the example leaves out only fees). See **What a spend leaves out** below.
  - A milestone that is also a lounge offer (spend this, get a voucher or visits) has the same `exclude` in both files.
  - A milestone on one kind of spend only (travel, online) can't be written. Say so in `notes` and leave it out.
- **Which rule wins:** merchant, then category, then `"kind": "all"`; within each, the first in the list. A merchant rule with a reward beats `exclude`; a merchant rule at 0 blocks a merchant whose category earns.
- **Cap period:** `cycle`, `month`, `quarter`, `year`. The app counts `day` and `txn` caps per cycle, so leave those out and explain them in `notes`. `after`: `base` or `none`. Rates that share a cap use the same `capId`.
- **Optional on a rule:** `"channel": "online"` or `"offline"` (the app guesses it, see the reference), `"network": "RUPAY"`, `"minPerTxnPaise"`, and `except` with merchant names or `"cat:fuel"`.
- **exclude:** category ids only. Jewellery is `jewellery` and tolls are `fastag`. For something without a category (taxis, government), use a 0 merchant rule. Terms often list merchant codes (MCC): `references/app-names.md` maps the common ones.
- **emiConverted** (optional, in a version): what happens when a purchase is turned into EMI after it is made. `"lose"`: the bank takes that purchase's reward back. `"keep"`: it stays. Left out: `lose` when `emi` is in `exclude`, otherwise `keep`. Write `"keep"` when the card excludes EMI but the terms or statements show the reward of a converted purchase is not taken back. The app pairs the conversion credit with a purchase of the same amount up to 60 days before it.
- **versions:** dates must not overlap.
- **notes:** what the app cannot see (which UPI ID was used, MCC codes), assumptions, and anything from a third-party source. No personal transactions.

## 4. Write `lounges.json`
```json
{
  "type": "lounges", "id": "lounges.examplebank-saver", "version": "2026-12-23",
  "card": { "parserId": "hsbc.cc", "product": "Live+" },
  "versions": [{
    "effectiveFrom": "2026-12-01", "effectiveTo": null,
    "allowances": [
      { "id": "domestic", "where": "domestic", "visits": 2, "per": "year", "atMost": { "visits": 1, "per": "half" }, "network": null, "pass": null, "spend": null, "orElse": null, "note": null },
      { "id": "international", "where": "international", "visits": 1, "per": "quarter", "atMost": null, "network": null, "pass": "Priority Pass", "spend": null, "orElse": null, "note": "Only outside India." },
      { "id": "railway", "where": "railway", "visits": 1, "per": "quarter", "atMost": null, "network": null, "pass": null, "spend": { "amount": 5000000, "over": "quarter", "unlocks": "next", "exclude": ["fuel", "rent"] }, "orElse": null, "note": null }
    ]
  }],
  "notes": [], "sources": [["Lounge terms", "https://…"]]
}
```
`card` is the same as in the rules file.
- **where:** `domestic`, `international`, `both`, `railway`. One entry per allowance; keep its `id` for good, marked visits point to it.
- **visits:** a number, or null for unlimited. **per:** `cycle` (statement), `month`, `quarter`, `half`, `year`; all but `cycle` are calendar periods.
- **atMost:** a second limit, "at most 1 per quarter". Product pages often leave it out: **open the lounge terms PDF too**, and the terms linked from the page's footnotes.
- **spend:** what must be spent, in paise. `over`: `cycle`, `month`, `quarter`, `half`, `last3` (the 3 full months before this one). `unlocks`: `next` (spend in one period opens the next) or `voucher` (each period's spend earns the visits, usable until the end of the next period). `exclude`: categories the bank doesn't count in this spend (see **What a spend leaves out**).
- **orElse:** only with `voucher`, when the owner may take something else instead: "₹1,000 gift voucher".
- **pass:** only its name. Never ask for or write a pass number. **network:** when only one network has it.
- **The app can't express** a year or quarter counted from the card's own start date, or a quarter of three statements. Say so and leave that allowance out; don't write a calendar period instead.
- The bank doesn't say which kind of year: use the calendar one and say in `notes` that it is assumed.
- Most banks changed lounge access in 2026: look for the newest notice.

### What a spend leaves out
For milestones and lounge spends alike:
- Look it up in the clause about **that** milestone or lounge spend. Never copy it from the reward exclusions, unless the clause itself points to them.
- The clause has its own list of categories: write that list.
- It is **silent or unclear** about a category (only an EMI rule, "eligible spends" left undefined, "in addition to current exclusions"): keep the more careful list, so the app never says "Completed" too early, and say in `notes` what the bank doesn't say. With no earlier list to keep, take the version's `exclude` for a milestone; for a lounge spend, leave out only what a page names.
- The bank counts EMI principal month by month: the app can't, so put `emi` in the list and say in `notes` that the bank's count can be higher.

## 5. Check it
```
python3 scripts/cardlens_pack.py check body.json
python3 scripts/cardlens_pack.py check lounges.json
python3 scripts/try_rules.py body.json "Swiggy,food,1000" "HPCL,fuel,500" --value 1
python3 scripts/try_rules.py body.json --csv purchases.csv --value 1 --credited 308
```
Try at least one purchase per rate, one exclusion, and one large enough to pass each cap. Show the user that short table and ask if it looks right.

Keep `purchases.csv` out of any git repository and delete it afterwards.

With statement data: a points card that prints points per purchase should match row by row. For totals, within 10% is good. For a bigger gap look, in this order, for: a purchase turned into EMI (with `lose` it earns nothing: leave it out of the CSV), a refund (`try_rules.py` knows purchases only: take the refunded amount off), `block` instead of `floor` rounding, the minimum per transaction, a wrong category, a missing exclusion, the cap period, a changed pack, or rewards credited on the next statement. Do not adjust a rate just to make the total fit.

## 6. Build and deliver
```
python3 scripts/cardlens_pack.py build body.json rules.examplebank-saver.cardlens
python3 scripts/cardlens_pack.py build lounges.json lounges.examplebank-saver.cardlens
```
Send the `.cardlens` files, and a table of each rate, cap, exclusion, milestone (with how it is paid) and lounge allowance with its source. Mark each as **official and matched to statements**, **official only**, **third-party only**, or **assumed**.

## 7. Import, and what the app does today
Settings, **Packs**, **Install a pack…**, choose the file, read the review, **Install anyway** (it is not signed, which is expected). Or in **Add card** and **Edit card**: "Reward rules" and "Lounge access" each take their file, and Save installs it.

Tell the user (app as of December 2026):
- A milestone with `cardYear`, `unit` or `exclude` needs **CardLens 1.2.0** or newer: an older app refuses the pack. A card-year milestone counts only after the owner has chosen the card's renewal month in **Edit card**.
- A card with **no rules yet** gets every version in the pack, from the pack's own dates, so past months are covered.
- A card that **already has rules** gets only the **newest version**, **from the day it is installed**. Earlier statements keep the rules they had. To correct past months, edit the card's rules in the app and choose "All statements".
- If the user edited the card's rules, the app asks first: "Use the pack's rules" or "Keep mine" (nothing is installed). **Off** and **Remove** bring back the rules from before the pack, never an earlier version of it; edits made after the install stay.
- **Use CardLens rules** (Rewards, Rules tab) puts the app's own rules back on a card the user edited, for all dates. It is there only for a card that comes with rules in the app, and not while a rules pack is on for it.
- **A lounge pack** counts at once and changes no reward figure. The user's own lounge edits win unless they choose the pack's terms. Marked visits are never deleted.
- Every saved card of that name gets the pack, and so does one added later. Changing a card's statement parser changes none of this.
- "Not installed: no card matches …" means the card is not added yet, or its product name in the app is different.

Do not commit or push anything to git.
