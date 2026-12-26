# Names CardLens uses (snapshot, December 2026)

## Cards the app can add
| Bank | product | parserId | Reward and default value |
|---|---|---|---|
| HSBC | `Live+` | `hsbc.cc` | cashback |
| HDFC | `Millennia` | `hdfc.classic` | CashPoints, Rs 1 |
| HDFC | `Tata Neu Infinity` | `hdfc.classic` | NeuCoins, Rs 1 |
| HDFC | `Pixel` | `hdfc.pixel` | CashPoints, Rs 1 |
| ICICI | `Amazon Pay` | `icici.amazonpay` | Amazon Pay points, Rs 1 |
| IDFC FIRST | `Power` | `idfc.first` | Reward points, Rs 0.25 |
| Federal | `Scapia` | `federal.scapia` | Scapia Coins, Rs 0.20 |
| American Express | `SmartEarn` | `amex.cc` | Membership Rewards, Rs 0.25 |
| IndusInd | `Pinnacle Edge` | `indusind.cc` | Reward points, Rs 0.50 |
| Axis Bank | `Horizon` | null | EDGE Miles, Rs 1 |
| SBI Card | `Cashback` | `sbi.cashback` | cashback |
| SBI Card | `IRCTC Premier` | `sbi.irctcpremier` | Reward points, Rs 1 |
| Axis Bank | `Flipkart` | `axis.flipkart` | cashback |
| Axis Bank | `Ace` | `axis.ace` | cashback |
| Axis Bank | `Magnus` | `axis.magnus` | EDGE Reward points, Rs 0.20 |
| HDFC | `Swiggy` | `hdfc.swiggy` | cashback |
| HDFC | `Regalia Gold` | `hdfc.regaliagold` | Reward Points, Rs 0.15 |
| SBI Card | `SimplyCLICK` | `sbi.simplyclick` | Reward Points, Rs 0.25 |
| SBI Card | `SimplySAVE` | `sbi.simplysave` | Reward Points, Rs 0.25 |
| Axis Bank | `Airtel` | `axis.airtel` | cashback |
| Axis Bank | `Atlas` | `axis.atlas` | EDGE Miles, Rs 1 |
| HDFC | `MoneyBack+` | `hdfc.moneybackplus` | CashPoints, Rs 0.20 |
| HDFC | `Infinia Metal` | `hdfc.infinia` | Reward Points, Rs 0.30 |
| HDFC | `Diners Club Black Metal` | `hdfc.dinersblackmetal` | Reward Points, Rs 0.30 |
| HDFC | `Tata Neu Plus` | `hdfc.tataneuplus` | NeuCoins, Rs 1 |
| HDFC | `IndianOil` | `hdfc.indianoil` | Fuel Points, Rs 0.20 |
| Axis Bank | `My Zone` | `axis.myzone` | EDGE Reward points, Rs 0.20 |
| SBI Card | `Elite` | `sbi.elite` | Reward Points, Rs 0.25 |
| SBI Card | `Prime` | `sbi.prime` | Reward Points, Rs 0.25 |
| SBI Card | `BPCL Octane` | `sbi.bpcloctane` | Reward Points, Rs 0.25 |
| ICICI | `Coral` | `icici.coral` | Reward Points, Rs 0.25 |
| ICICI | `Rubyx` | `icici.rubyx` | Reward Points, Rs 0.25 |
| ICICI | `Sapphiro` | `icici.sapphiro` | Reward Points, Rs 0.25 |
| ICICI | `MakeMyTrip` | `icici.makemytrip` | myCash, Rs 1 |
| IDFC FIRST | `Millennia` | `idfc.millennia` | Reward points, Rs 0.25 |
| American Express | `Membership Rewards` | `amex.membershiprewards` | Membership Rewards, Rs 0.25 |
| American Express | `Platinum Travel` | `amex.platinumtravel` | Membership Rewards, Rs 0.25 |
| Axis Bank | `Neo` | `axis.neo` | EDGE Reward points, Rs 0.20 |
| HSBC | `TravelOne` | `hsbc.travelone` | Reward Points, Rs 0.25 |
| HSBC | `Premier` | `hsbc.premier` | Reward Points, Rs 1 |
| IDFC FIRST | `Power+` | `idfc.powerplus` | Reward points, Rs 0.25 |
| IDFC FIRST | `Ashva` | `idfc.ashva` | Reward points, Rs 0.25 |
| IDFC FIRST | `Mayura` | `idfc.mayura` | Reward points, Rs 0.25 |
| IDFC FIRST | `Wealth` | `idfc.wealth` | Reward points, Rs 0.25 |

`Tata Neu Infinity` was called `Tata Neu` until 24 December 2026; the app still accepts the old name. An older app knows only the old one.

All of these come with reward rules in the app, so a pack for one replaces them. Look-alikes are cards of their own and never share rules: Regalia, Swiggy Ornge, Swiggy BLCK, IRCTC (Platinum), Flipkart Super Elite, SimplyCLICK Advantage, SimplySAVE Advantage, SimplySAVE Pro, SimplySAVE Merchant, SimplySAVE UPI, MoneyBack, Business MoneyBack, Infinia, Diners Black, Diners Club Black, My Zone Easy, Elite Advantage, Miles Elite, Prime Advantage, Prime Pro, Miles Prime, BPCL, Coral Contactless, HPCL Coral, Emirates Rubyx, Emirates Sapphiro, Sapphiro Forex, MakeMyTrip Signature, MakeMyTrip Platinum, Platinum (not Platinum Travel). `Power` and `Power+` are two cards. HDFC `Millennia` and IDFC FIRST `Millennia` are different cards. `SBI Card ELITE` and `SBI Card PRIME` are accepted for `Elite` and `Prime`. `Power Plus` and `FIRST Power+` are accepted for `Power+`, `Travel One` for `TravelOne`, and `FIRST Ashva`, `FIRST Mayura`, `FIRST Wealth` for those three.

**Any other card** (typed in the app, or read by a parser pack): `"parserId": null` and `product` spelled exactly as in the app. The pack then keeps fitting when the card gets or changes a statement parser.

The user can change the value per point in Edit card, so ask for the one they use.

## Category ids
`food` Food & Dining, `groceries` Groceries, `shopping` Shopping, `jewellery` Jewellery, `travel` Travel, `fastag` FASTag & Tolls, `fuel` Fuel, `bills` Bills & Utilities (phone and internet too), `subs` Entertainment & Subscriptions, `health` Health, `education` Education, `rent` Rent / Wallet loads, `insurance` Insurance, `investments` Investments, `emi` EMI, `fees` Fees & Charges, `other` Other.
`jewellery` and `fastag` are new in December 2026; an older app does not know them.
A category the user made has an id like `c_1234567`, which only the app knows. Use merchant names instead.

## Merchant names built into the app, by category
- **rent**: Amazon Pay Wallet, Paytm Wallet, CRED Rent
- **bills**: Amazon Web Services, Airtel, Jio, BESCOM, ACT Fibernet, Tata Neu Telecom, Tata Neu Utility, BBPS Billers
- **shopping**: Amazon, Flipkart, Myntra, Croma, Decathlon, Nykaa, Tata Neu, Meesho
- **jewellery**: Senco Gold, Tanishq, CaratLane, Kalyan Jewellers, Malabar Gold, Joyalukkas, BlueStone, GRT Jewellers
- **food**: Swiggy, Zomato, Starbucks, Third Wave Coffee, McDonald's, Barbeque Nation, Smoor, EatGood, HungerBox, Hazelnut Factory
- **groceries**: BigBasket, Blinkit, Zepto, DMart, Cococart, Amazon Fresh
- **travel**: Uber, Ola, Rapido, IRCTC, MakeMyTrip, IndiGo, Airbnb, Travel Club Lounge, Scapia Travel, Air India, Akasa Air
- **fastag**: FASTag
- **fuel**: BPCL, HPCL, Indian Oil, HP Pay (fuel)
- **subs**: Netflix, Spotify, Disney+ Hotstar, YouTube Premium, Google One, iCloud, ChatGPT, GitHub, BookMyShow, Multiplex Cinevision, Google Play, JioHotstar, PVR INOX
- **health**: Apollo Pharmacy, PharmEasy, Cult.fit, OneScience Nutrition
- **education**: Udemy, Coursera
- **insurance**: LIC of India, Policybazaar
- **investments**: Zerodha

Names match ignoring case, spaces and punctuation, but the whole name must match: `Tata 1mg` matches `TATA1MG`, not `1mg`. For a merchant not listed, ask the user what the app calls it, or tell them to rename it in the app.

## How the app guesses online or in store
Online: Amazon, Flipkart, Myntra, Nykaa, Ajio, Swiggy, Zomato, Blinkit, Zepto, Instamart, BigBasket, Uber, Ola, MakeMyTrip, EaseMyTrip, Cleartrip, Goibibo, BookMyShow, Netflix, Spotify, Tata Neu, Tata CLiQ, PayZapp, Paytm, and the categories `shopping` and `subs`. Everything else counts as in store.

## Common merchant codes (MCC) in exclusion lists
| MCC | What | In CardLens |
|---|---|---|
| 6540 | Wallet loads | `rent` |
| 6513 | Rent | `rent` |
| 5541, 5542, 5983, 5172 | Fuel | `fuel` |
| 6300, 5960, 6381 | Insurance | `insurance` |
| 4900 | Utilities | `bills` |
| 8211, 8220, 8241, 8244, 8249, 8299 | Education | `education` |
| 9311, 9399, 9222, 9402 | Government | no category: 0 merchant rule, or a note |
| 5944, 5094, 5932, 5937 | Jewellery | `jewellery` |
| 4784 | Tolls | `fastag` |
| 4121, 4111, 4131 | Taxis, metro, buses | 0 merchant rule (Uber, Ola, Rapido...) |

`bills` also holds phone and internet, which many cards do not exclude. Say so in `notes` when it matters. The app never sees the MCC itself.
