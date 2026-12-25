# Data

Made by `ledger extract` from *BPI Challenge 2019* by Boudewijn van Dongen, [4TU.ResearchData](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1), CC BY 4.0. It records how a coatings and paints company with its base in the Netherlands bought things in 2018.

`items.csv.gz` has one row for each purchase order item (230,588 rows).

| Column | Meaning |
|---|---|
| `item`, `vendor`, `area` | order item number, anonymous vendor number, type of goods |
| `value` | order value on a changed scale, so shares are real but totals are not |
| `ordered`, `goods`, `invoice`, `paid` | first time each step was recorded |
| `dropped` | the item was deleted or its goods receipt cancelled |
| `price_changed` | last price change |
| `goods_n`, `invoice_n`, `paid_n` and `_cancelled` | how many times each step happened |

Changes made to the original 1,595,923 events:

- Kept only items that need a three-way match. Consignment, two-way match and service items were left out.
- Kept orders from January 2018 to January 2019. A few had impossible years, such as 1948.
- Values were rounded to whole numbers. User names were left out.