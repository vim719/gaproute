# GapRoute

A phone-friendly dispatch tool for sending pallets of rescued food to New York City pantries by neighborhood need, opening hours and reported cold storage.

**Live page:** https://vim719.github.io/gaproute/

## What it does

- **Plan a run:** routes a truck from the Long Island City depot to pantries that are open on arrival, favouring the highest-need neighborhoods. Cold pallets only go to sites that reported cold space, or are flagged to confirm.
- **Storage card:** dry, fridge and freezer space per site, plus planned additions, shareable on WhatsApp.
- **WhatsApp check-in:** paste a pantry's message ("fridge full, dry 3/4") and it updates the site's storage.
- **Delivery ledger:** compares what a site said it could take with what was loaded and accepted, and sorts each loss by cause (missed warning, real capacity limit, and so on).
- **Need and blind spots:** borough need from the city's Emergency Food Supply Gap data, pantry opening-hour gaps, and health-inspection citations for cold storage.

## Data

| Source | Use | Refresh |
|---|---|---|
| NYC Open Data `4kc9-zrs2` Emergency Food Supply Gap | Need score, rank, food insecurity, unmet pounds by neighborhood | Live in the browser, and daily build |
| NYC Open Data `43nn-pn8j` DOHMH Restaurant Inspections (05F, 02G) | Cold-storage citations | Live in the browser, and daily build |
| NYC Open Data `9nt8-h7nd` 2020 NTAs | Neighborhood boundaries | Stored in `data/` |
| NYC Council `food_insecurity` repo, EFAP site list (Nov 4, 2024) | Pantry sites and hours | Stored in `data/` |
| Public listings | Louise's Pantry (Nazareth Housing), not on the city list | Stored in `build.py` |

Louise's Pantry storage numbers and the delivery ledger records are **illustrative samples**, not data from Nazareth Housing or City Harvest. Storage profiles, check-ins and imported records are saved only in the viewer's browser.

## Build

```bash
bash refresh.sh
```

Downloads the latest NYC Open Data, rebuilds `out/index.html` and runs sanity checks. A GitHub Action runs this on every push and daily, then deploys `out/` to GitHub Pages.
