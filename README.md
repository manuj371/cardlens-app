# CardLens

CardLens reads credit card statement PDFs on your Android phone and shows your spends, expected rewards, lounge visits, and what is left to spend for the next milestone or a free renewal. It needs Android 12 or later.

**[Download the latest release](../../releases/latest)**

## Screenshots

<table>
  <tr>
    <td width="25%" valign="top"><img src="screenshots/01-add-card.jpg" alt="Add a card: pick yours, or bring your own"></td>
    <td width="25%" valign="top"><img src="screenshots/02-import-statement.jpg" alt="Import statement: PDF preview and reconciliation"></td>
    <td width="25%" valign="top"><img src="screenshots/03-card-options.jpg" alt="Tap a card: dues, rewards, milestone, renewal fee and actions"></td>
    <td width="25%" valign="top"><img src="screenshots/04-card-fees.jpg" alt="Renewal fee: spend waivers and worth keeping"></td>
  </tr>
  <tr>
    <td width="25%" valign="top"><img src="screenshots/05-milestones.jpg" alt="Milestones: spend goals and bonus rewards"></td>
    <td width="25%" valign="top"><img src="screenshots/06-lounges.jpg" alt="Lounges: free visits left"></td>
    <td width="25%" valign="top"><img src="screenshots/07-reward-rules.jpg" alt="Rules: rates and caps from the bank's terms"></td>
    <td width="25%" valign="top"><img src="screenshots/08-rules-accuracy.jpg" alt="Accuracy: how well rules match your bank"></td>
  </tr>
  <tr>
    <td width="25%" valign="top"><img src="screenshots/09-home.jpg" alt="Home: all cards in one month view"></td>
    <td width="25%" valign="top"><img src="screenshots/10-rewards-summary.jpg" alt="Rewards: received and expected"></td>
    <td width="25%" valign="top"><img src="screenshots/11-insights.jpg" alt="Insights: reward rate of each card"></td>
    <td width="25%" valign="top"><img src="screenshots/12-tag-merchants.jpg" alt="Tag merchants: tag once, re-tag every month"></td>
  </tr>
  <tr>
    <td width="25%" valign="top"><img src="screenshots/13-which-card.jpg" alt="Which card to use before you pay"></td>
    <td width="25%" valign="top"><img src="screenshots/14-split-payment.jpg" alt="Split payment when a cap runs out"></td>
    <td width="25%" valign="top"><img src="screenshots/15-parser-packs.jpg" alt="Packs: install parser and rule packs"></td>
    <td width="25%" valign="top"><img src="screenshots/16-no-permissions.jpg" alt="App permissions: no internet, SMS or storage access"></td>
  </tr>
</table>

These are design previews with made-up data, and the app looks almost the same. Some of the cards shown have reward rules but no built-in statement reader yet; see [Statements it reads](#statements-it-reads).

## Why trust it

- **No internet permission.** The app can't connect to the internet, so it can't send your data anywhere. Files leave it only when you save one yourself, such as a backup.
- **Check that yourself.** With the Android SDK build tools, run this on the APK you downloaded. There is no `android.permission.INTERNET` in the list:

  ```bash
  aapt2 dump permissions CardLens-1.4.0.apk
  ```

- **Card details only if you want them.** Saving a card's full number, expiry, CVV and name is optional. They are encrypted with AES-256-GCM, open only with a fingerprint, never leave the phone and are not in backups.

- **Notifications only if you want them.** The app asks to send notifications only when you turn on due date reminders.

- **Encrypted on the phone.** Your cards, statements and transactions are kept in an encrypted database (SQLCipher) whose key is protected by the Android Keystore. CardLens does not keep a copy of your statement PDFs. Backups are encrypted with a passphrase you choose.
- **Checksums.** Every release page gives the SHA-256 of its APK.
- **What is open and what isn't.** The app is closed source. The card rules, statement parser packs and skills in this repository are open. The statement readers built into the app are part of the app.

## Install and update

1. Download the APK from [Releases](../../releases/latest).
2. Check its SHA-256 against the one on the release page. On a Mac:

   ```bash
   shasum -a 256 CardLens-1.4.0.apk
   ```

3. Open the APK on your phone and allow the install when Android asks.

CardLens can't check for updates itself. To hear about new versions, use **Watch → Custom → Releases** on this repository.

To update, first make a backup (**Settings → Backup**), then install the new APK over the old one. **Never uninstall to update:** uninstalling deletes your data.

## Cards

### Statements it reads

<!-- statements:start -->
| Bank | Cards |
|---|---|
| HDFC | Millennia and Tata Neu Infinity |
| HDFC | Pixel |
| HSBC | Live+ |
| ICICI | Amazon Pay |
| IDFC FIRST | Power |
| Federal | Scapia |
| American Express | SmartEarn |
| IndusInd | Pinnacle Edge |
<!-- statements:end -->

### Reward rules included

Rules are filled in from the banks' published terms. For a few cards they follow what real statements showed instead, and the card's notes say so. Check them against your own card: banks change terms, and some cards have choices the app can't know.

<!-- rules:start -->
| Bank | Card | Lounge terms included |
|---|---|---|
| American Express | Membership Rewards | — |
| American Express | Platinum Travel | Yes |
| American Express | SmartEarn | — |
| Axis Bank | Ace | Yes |
| Axis Bank | Airtel | — |
| Axis Bank | Atlas | — |
| Axis Bank | Flipkart | — |
| Axis Bank | Horizon | Yes |
| Axis Bank | Magnus | Yes |
| Axis Bank | My Zone | Yes |
| Axis Bank | Neo | — |
| Federal | Scapia | Yes |
| HDFC | Diners Club Black Metal | Yes |
| HDFC | IndianOil | — |
| HDFC | Infinia Metal | Yes |
| HDFC | Millennia | Yes |
| HDFC | MoneyBack+ | — |
| HDFC | Pixel | — |
| HDFC | Regalia Gold | Yes |
| HDFC | Swiggy | — |
| HDFC | Tata Neu Infinity | Yes |
| HDFC | Tata Neu Plus | Yes |
| HSBC | Live+ | Yes |
| HSBC | Premier | Yes |
| HSBC | TravelOne | Yes |
| ICICI | Amazon Pay | — |
| ICICI | Coral | Yes |
| ICICI | MakeMyTrip | Yes |
| ICICI | Rubyx | Yes |
| ICICI | Sapphiro | Yes |
| IDFC FIRST | Ashva | Yes |
| IDFC FIRST | Mayura | Yes |
| IDFC FIRST | Millennia | Yes |
| IDFC FIRST | Power | — |
| IDFC FIRST | Power+ | Yes |
| IDFC FIRST | Wealth | Yes |
| IndusInd | Pinnacle Edge | Yes |
| SBI Card | BPCL Octane | Yes |
| SBI Card | Cashback | — |
| SBI Card | Elite | Yes |
| SBI Card | IRCTC Premier | Yes |
| SBI Card | Prime | Yes |
| SBI Card | SimplyCLICK | — |
| SBI Card | SimplySAVE | — |
<!-- rules:end -->

## Add your card

**Import a pack from this repository.** Download a `.cardlens` file from [rules](rules), [lounges](lounges) or [parsers](parsers) to your phone. In the app, open **Settings → Packs → Install a pack**, choose the file and read the review. It says the pack is **not signed**: that is expected for these packs. The rules here are already in the app, so import them only when this repository has a newer version. A card that already has rules gets the pack's newest version from the day you install it.

**Make your own with the skills.** The [skills](skills) folder, and the `.skill` files on the release page, help an AI assistant build a pack with you:

- `reward-rules-from-terms` writes reward rules and lounge terms from the bank's published pages.
- `statement-parser-pack` teaches CardLens to read a statement it doesn't know yet. It works from your own statements on your computer, and masked lines from them reach the AI model. Don't use it if you don't want that.

Built a pack others could use? See [CONTRIBUTING.md](CONTRIBUTING.md).

## Limits

- Expected rewards are estimates. Your bank's statement is what counts.
- This is not financial advice.
- CardLens is not affiliated with, or endorsed by, any bank or card network. Bank, card and network names belong to their owners.

## Licence and security

- Card rules, parsers, skills and scripts: [MIT](LICENSE).
- The app: free for personal use, see [APP-LICENSE.txt](APP-LICENSE.txt). Libraries it uses: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
- **Security problems:** please don't open a public issue. Use **Security → Report a vulnerability** on this repository, which only the maintainers can see.
