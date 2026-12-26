# The Pop-Up Ledger

> **Which vendors need a reminder?** Using each vendor's own record sends 23% fewer needless reminders.

**Send 23% fewer needless invoice reminders, without sending fewer reminders.** This tool matches purchase orders, goods receipts and invoices, then uses each vendor's own billing record to pick which late invoices need a push.

**[Open the pop-up book](https://harshpaswanpro.github.io/pop-up-ledger/)**

![Tour of the pop-up book](assets/tour.gif)

## The problem

Goods arrive, but the invoice does not. Until it comes, the bill cannot be paid and the month's costs are a guess. Most teams chase everything older than 30 days. But some vendors always take 44 days and need no reminder, while others bill in 2 days, so day 20 is already a bad sign.

## What it found

I replayed 24 Mondays from July to December 2018 on 230,588 real order items. Both lists had the same length, about 4,630 reminders a week.

| | Older than 30 days | Vendor's own clock |
|---|---|---|
| Reminders that were needed | 42% | **55%** |
| Stuck deliveries found | 48% | **63%** |
| Stuck money found | 40% | **48%** |

"Stuck" means there was still no invoice 30 days later. The drop in needless reminders is 23%, with a likely range of 19% to 27%.

![Both lists compared](assets/lists.png)

![Needless reminders each week](assets/weeks.png)

It also lists papers that do not agree, for a person to check:

| Reason | Items |
|---|---|
| Price changed after the invoice came in | 2,176 |
| More invoices than deliveries | 1,377 |
| Paid with no goods on record | 674 |
| Invoice in, goods still missing | 122 |

## Use it

```
pip install -e .
ledger status 2018-09-03                      # how many items wait at each stage
ledger chase 2018-09-03 --out chase_list.csv  # who to remind, grouped by vendor
ledger report                                 # Excel workbook, charts and the page
ledger study                                  # replay the 24 weeks
```

`reports/month_end_pack.xlsx` has four sheets: where things stand, vendors to email, deliveries to chase, and papers that do not agree. For your own data, make a file with the columns in [data/README.md](data/README.md) and set its path in `config.yml`.

## How it decides

1. Take a delivery that has waited, say, 20 days without an invoice.
2. Look at the same vendor's earlier deliveries that also reached day 20. How many still had no invoice 30 days later?
3. Blend that share with 10 typical deliveries from all vendors, so a vendor with little history is not judged on one bad case.
4. Chase the highest chances first.

Only facts known on that Monday are used. A test hides everything after the date and checks that the list stays the same.

## Limits

- **It may not save the most money.** With a 60-day cut-off, the simple rule finds more stuck money (20% against 15%). If a few large bills matter most, sort by value.
- **It does not show that reminders work.** The data has no record of any being sent.
- **More invoices than deliveries is not proof of double billing.** Part-invoices look the same.
- **Vendors that almost never bill this way are left out** and need a different fix. Including them gives the same 23%.
- **One company, one year.** Amounts were rescaled by the company, so only shares are meaningful.

| Other settings | Fewer needless reminders |
|---|---|
| Overdue after 45 days | 26% |
| Overdue after 60 days | 28% |
| Looking 14 days ahead | 45% |
| Looking 45 days ahead | 10% |

## Data

Boudewijn van Dongen, *BPI Challenge 2019*, 4TU.ResearchData, [doi:10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [data/README.md](data/README.md) for what I changed.

## Project map

| Path | What is there |
|---|---|
| `src/ledger` | matching, vendor clock, study, reports and page |
| `tests` | 22 tests, run on every push |
| `config.yml` | cut-offs, test weeks and page date |
| `docs/index.html` | the 3D page, one file, no libraries |

Built with AI assistance. Code is under the MIT licence.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.
