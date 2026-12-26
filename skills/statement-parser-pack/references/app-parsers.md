# Statements CardLens already reads (snapshot, December 2026)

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

`Tata Neu Infinity` was called `Tata Neu` until 24 December 2026; the app still accepts the old name. An older app knows only the old one.

## Cards the app knows, but can't read statements of yet
| Bank | product | Pack id to use |
|---|---|---|
| Axis Bank | `Horizon` | `axis.horizon` |
| Axis Bank | `Flipkart` | `axis.flipkart` |
| Axis Bank | `Ace` | `axis.ace` |
| Axis Bank | `Magnus` | `axis.magnus` |
| SBI Card | `Cashback` | `sbi.cashback` |
| SBI Card | `IRCTC Premier` | `sbi.irctcpremier` |
| HDFC | `Swiggy` | `hdfc.swiggy` |
| HDFC | `Regalia Gold` | `hdfc.regaliagold` |
| SBI Card | `SimplyCLICK` | `sbi.simplyclick` |
| SBI Card | `SimplySAVE` | `sbi.simplysave` |
| Axis Bank | `Airtel` | `axis.airtel` |
| Axis Bank | `Atlas` | `axis.atlas` |
| HDFC | `MoneyBack+` | `hdfc.moneybackplus` |
| HDFC | `Infinia Metal` | `hdfc.infinia` |
| HDFC | `Diners Club Black Metal` | `hdfc.dinersblackmetal` |
| HDFC | `Tata Neu Plus` | `hdfc.tataneuplus` |
| HDFC | `IndianOil` | `hdfc.indianoil` |
| Axis Bank | `My Zone` | `axis.myzone` |
| SBI Card | `Elite` | `sbi.elite` |
| SBI Card | `Prime` | `sbi.prime` |
| SBI Card | `BPCL Octane` | `sbi.bpcloctane` |
| ICICI | `Coral` | `icici.coral` |
| ICICI | `Rubyx` | `icici.rubyx` |
| ICICI | `Sapphiro` | `icici.sapphiro` |
| ICICI | `MakeMyTrip` | `icici.makemytrip` |
| IDFC FIRST | `Millennia` | `idfc.millennia` |
| American Express | `Membership Rewards` | `amex.membershiprewards` |
| American Express | `Platinum Travel` | `amex.platinumtravel` |
| Axis Bank | `Neo` | `axis.neo` |
| HSBC | `TravelOne` | `hsbc.travelone` |
| HSBC | `Premier` | `hsbc.premier` |
| IDFC FIRST | `Power+` | `idfc.powerplus` |
| IDFC FIRST | `Ashva` | `idfc.ashva` |
| IDFC FIRST | `Mayura` | `idfc.mayura` |
| IDFC FIRST | `Wealth` | `idfc.wealth` |

Cards of one bank often share a layout. Before making a pack for another HDFC card, have the user try HDFC's standard parser on it (section 1 of SKILL.md).

## Replacing a built-in parser
Use one of the parserIds in the first table as a pack id only to replace that built-in parser after the bank changed its statement layout (see section 6 of SKILL.md).
