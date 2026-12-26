# Contributing

Parser packs and card rule files are welcome.

## Never upload these

In files, issues or pull requests, never include:

- a statement, or a screenshot of one;
- a password, including a statement's PDF password;
- real names, card digits or transactions.

Git keeps history, so deleting a file later does not remove it. If you upload one by mistake, say so privately through **Security → Report a vulnerability**.

## A parser pack

1. Build it with the [statement-parser-pack](skills/statement-parser-pack) skill. It tests the pack against your own statements on your computer.
2. Put only the `.cardlens` file in `parsers/`, named after the pack's id, for example `examplebank.saver.cardlens`.
3. In the pull request, say which bank and card it is for, how many statements you tested (not the statements themselves), and anything it does not read.

## A card rule or lounge file

1. Build it with the [reward-rules-from-terms](skills/reward-rules-from-terms) skill.
2. Put it in `rules/` or `lounges/`, named after the pack's id, for example `rules.examplebank-saver.cardlens`.
3. **Every rate, cap, exclusion and number of visits needs an official source link** (the bank's terms, MITC, FAQ or revision notice) in the pack's `sources`.

## Before you open the pull request

```bash
python3 scripts/check_packs.py
```

Packs here are not signed, so the app says "Not signed" when installing one. By contributing you agree to release your file under the [MIT licence](LICENSE).
