# benefiqs-daily-deals

Public hosting for the Benefiqs daily deals pipeline. Nothing here is published to the app until Prem replies APPROVED to the day's email.

- `images/YYYY-MM-DD/` banner images (1200x628 PNG), written by the research task
- `docs/YYYY-MM-DD/Benefiqs_Deals_Hacks_YYYY-MM-DD.docx` the day's docx in admin panel parser format, written by the research task
- `config/panel_lists.json` bank, network and card names exactly as the admin panel lists them
- `published_log.json` every item the publish task has saved as Published. Used to stop repeats
- `scripts/docx_to_json.py` reads the docx into JSON
- `scripts/panel_check.py` marks each item READY, HOLD or SKIP against the panel lists and the log
- `tests/` parser test files. Not real batches
- `site/` the public deals page (`site/deals/index.html`), built by `scripts/build_deals_page.py` from `published_log.json` and the docx files. Cloudflare Pages deploys this folder. Rebuilt daily by the expiry task.

## Deal pages (deals.benefiqs.com)
`scripts/build_deals_page.py` builds one unlisted, noindexed page per live offer, using benefiqs.com header, footer and logo (`brand/`).
Output goes to the private repo `benefiqs/benefiqs-deals-site` (`public/`, plus `deal_slugs.json` and `deal_links.txt`).
Nothing that reveals page addresses is kept in this public repo.
