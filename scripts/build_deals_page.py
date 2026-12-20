#!/usr/bin/env python3
"""Build unlisted per-offer pages for deals.benefiqs.com.
Reads published_log.json and the batch docx files in this (public) repo.
Writes into the PRIVATE repo benefiqs/benefiqs-deals-site (path in DEALS_SITE_REPO, default ../benefiqs-deals-site):
  public/o/<slug>/index.html   one page per live offer (Cloudflare Pages serves public/)
  public/_redirects, _headers  no listing page, noindex everywhere
  deal_slugs.json              random slug per content code, never changes
  deal_links.txt               content code -> full link, for the app posts
Text comes from the docx unchanged. Only official sources are linked.
Usage: python3 -I scripts/build_deals_page.py [YYYY-MM-DD]"""
import json, subprocess, sys, os, shutil, html, datetime, glob, re, secrets
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_offer_image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
today = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()
AGG = {'credwiser.cc','cardinsider.com','paisabazaar.com','technofino.in','qubera.club','livefromalounge.com','cardwisehq.com',
       'points.casa','cardexpert.in','rivo.pe','livemint.com','creditcraftpro.com','indiafreestuff.in','desidime.com',
       'greatindianmiles.com','reddit.com','x.com','instagram.com','facebook.com'}
OVERRIDE_SOURCES = {"AMEX-APPLE-01": [{"name": "American Express Apple offer",
    "url": "https://www.americanexpress.com/en-in/benefits/amex-offers/offers/gold-card/retail.apple0.html"}]}
log = json.load(open(os.path.join(ROOT, 'published_log.json')))
SITE_REPO = os.environ.get('DEALS_SITE_REPO') or os.path.join(os.path.dirname(ROOT), 'benefiqs-deals-site')
if not os.path.isdir(os.path.join(SITE_REPO, '.git')): sys.exit('DEALS_SITE_REPO not found: ' + SITE_REPO)
site = os.path.join(SITE_REPO, 'public'); shutil.rmtree(site, ignore_errors=True); os.makedirs(site)
shutil.copytree(os.path.join(ROOT, 'brand'), os.path.join(site, 'brand'), ignore=shutil.ignore_patterns('fonts'))
slug_path = os.path.join(SITE_REPO, 'deal_slugs.json')
slugs = json.load(open(slug_path)) if os.path.exists(slug_path) else {}
cache, items = {}, []
for e in log:
    v = e.get('validityEnd', '')
    ended = bool(e.get('expiredAt')) or bool(v and not v.lower().startswith('ongoing') and v < today)
    p = os.path.join(ROOT, 'docs', e['date'], f"Benefiqs_Deals_Hacks_{e['date']}.docx")
    if p not in cache: cache[p] = json.loads(subprocess.check_output([sys.executable, '-I', os.path.join(ROOT, 'scripts', 'docx_to_json.py'), p]))
    it = next(x for x in cache[p] if x['contentCode'] == e['contentCode'])
    srcs = OVERRIDE_SOURCES.get(e['contentCode']) or it['sources']
    it['official'] = [s for s in srcs if s.get('url') and s['url'].split('/')[2].replace('www.', '') not in AGG]
    it['imgSrc'] = 'draw'  # every page image is drawn with scripts/make_offer_image.py
    it['bankShow'] = e.get('bank') or ''
    it['ended'] = ended
    items.append(it)
def esc(s): return html.escape(s or '')
def lines(s):
    ls = [l.strip() for l in (s or '').split('\n') if l.strip()]
    if all(l.startswith('- ') for l in ls) and ls:
        return '<ul>' + ''.join(f'<li>{esc(l[2:])}</li>' for l in ls) + '</ul>'
    return ''.join(f'<p>{esc(l)}</p>' for l in ls)
def fmt(d):
    try: return datetime.date.fromisoformat(d).strftime('%d %b %Y')
    except Exception: return 'Ongoing'
items.sort(key=lambda x: (x['type'] != 'DEAL', x.get('validityEnd') or '9999', x['title']))

M = 'https://benefiqs.com'
BASE = 'https://deals.benefiqs.com'
# Where the "Get Benefiqs" buttons go. Set to the app store link when it is ready.
CTA_URL = os.environ.get('DEALS_CTA_URL') or 'https://benefiqs.com/'
CTA_TEXT = 'Get Benefiqs'
NAV = [('Home','/'),('How It Works','/#how-it-works'),('Features','/#features'),('Deals & Hacks','/#deals'),('Lounge Access','/#lounge'),('FAQs','/faqs')]
FOOT = [('Product',[('Features','/#features'),('How it works','/#how-it-works'),('Deals & Hacks','/#deals'),('Lounge Access','/#lounge')]),
        ('Company',[('About','/about'),('Contact','/contact'),('FAQs','/faqs')]),
        ('Legal',[('Privacy Policy','/privacy-terms'),('Terms of Use','/termsofuse'),('Grievance Redressal','/grievance-officer'),('Disclaimer','/disclaimer')])]
HEADER = ('<header class="hd"><div class="wrap bar"><a class="lg" href="%s/"><img src="/brand/logo-white.png" alt="Benefiqs" width="212" height="52"></a>' % M
  + '<nav class="pill">' + ''.join(f'<a href="{M}{h}"' + (' class="on"' if i == 3 else '') + f'>{esc(t)}</a>' for i,(t,h) in enumerate(NAV)) + '</nav>'
  + f'<a class="cta" href="{CTA_URL}">Get started &#8377;49/month<small>Founding member price</small></a></div></header>')
FOOTER = ('<footer class="ft"><div class="wrap fgrid"><div class="fabout"><a href="%s/"><img src="/brand/logo-white.png" alt="Benefiqs" width="180" height="44"></a>' % M
  + '<p>Benefiqs helps you make smarter credit-card decisions by understanding your spending and matching it with the cards, rewards and opportunities that matter.</p></div>'
  + ''.join(f'<div><h5>{t}</h5>' + ''.join(f'<a href="{M}{h}">{esc(x)}</a>' for x,h in ls) + '</div>' for t,ls in FOOT)
  + '</div><div class="wrap fbase"><p>&copy; 2026 Nanu Technologies Private Limited. All rights reserved. Benefiqs is a product of Nanu Technologies Private Limited. '
  + 'Registered office: Om Chambers, 648/A, 4th Floor, Binnamangala 1st Stage, Indiranagar, Bangalore - 560038</p><p>CIN: U63120KA2025PTC198569</p></div></footer>')
STYLE = """<style>
:root{--teal:#54CCCC;--blue:#005182;--bg:#041119;--panel:#0a1a24;--line:#16303f;--text:#fff;--muted:#9fb3c1;--pill:#15141B;--on:#343337}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font-family:Mitr,"Segoe UI",Arial,sans-serif;line-height:1.6}
a{color:var(--teal)}.wrap{max-width:1200px;margin:0 auto;padding:0 24px}
.hd{position:sticky;top:0;z-index:5;background:rgba(4,17,25,.85);backdrop-filter:blur(10px)}.bar{display:flex;align-items:center;justify-content:space-between;height:84px;gap:16px}
.lg img{height:40px;width:auto;display:block}.pill{display:flex;gap:2px;background:var(--pill);border-radius:999px;padding:6px}
.pill a{color:#fff;text-decoration:none;font-size:14px;padding:8px 16px;border-radius:999px}.pill a.on,.pill a:hover{background:var(--on)}
.cta{background:var(--teal);color:#fff;text-decoration:none;border-radius:999px;padding:9px 24px;font-size:14px;font-weight:500;text-align:center;line-height:1.25;box-shadow:0 0 24px rgba(84,204,204,.35)}
.cta small{display:block;font-size:11px;font-weight:400;opacity:.85}
@media(max-width:900px){.pill{display:none}.lg img{height:32px}.cta{padding:8px 16px;font-size:13px}}
.card{max-width:760px;margin:40px auto 0;background:var(--panel);border:1px solid var(--line);border-radius:20px;overflow:hidden}
.thumb img{width:100%;height:auto;display:block}.body{padding:22px 26px 26px}
.meta{display:flex;flex-wrap:wrap;gap:10px;font-size:13px;color:var(--muted);align-items:center}
.tag{font-weight:500;border-radius:999px;padding:3px 12px;font-size:12px;letter-spacing:.06em}.tag.deal{background:var(--blue);color:#fff}.tag.hack{background:var(--teal);color:#041119}
.end{margin-left:auto}h1{font-size:clamp(24px,3.6vw,34px);line-height:1.25;font-weight:600;margin:14px 0 8px}.appl{color:var(--muted);margin:0 0 6px}
h2{font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--teal);margin:22px 0 8px;font-weight:500}
.body p,.body li{font-size:15.5px;color:#e6eef3}ul,ol{padding-left:22px;margin:0}li{margin:4px 0}.src a{display:block;margin:4px 0;word-break:break-word}.muted{color:var(--muted)}
.ended{background:#2a1a1a;border:1px solid #6b2b2b;color:#ffd7d7;border-radius:12px;padding:12px 16px;margin:0 0 14px;font-size:15px}
.ended b{color:#fff}.thumb.dim img{filter:grayscale(1) brightness(.6)}
.app{margin:26px 0 0;padding:18px 20px;border-radius:14px;background:linear-gradient(135deg,#005182,#0a2a3a);display:flex;gap:14px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.app p{margin:0;color:#fff;font-size:15.5px}.app a{background:var(--teal);color:#041119;text-decoration:none;font-weight:600;border-radius:999px;padding:10px 22px;white-space:nowrap}
.note{max-width:760px;margin:22px auto 56px;color:var(--muted);font-size:13px}
.ft{background:#0B0E1A;border-top:1px solid var(--line);padding:56px 0 28px}.fgrid{display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:32px}
.fabout img{height:36px;width:auto}.fabout p{color:var(--muted);font-size:14px;max-width:360px}
.ft h5{font-size:13px;letter-spacing:.1em;color:#fff;margin:6px 0 14px;font-weight:500}.ft a{display:block;color:var(--muted);text-decoration:none;font-size:14px;margin:8px 0}.ft a:hover{color:var(--teal)}
.fbase{border-top:1px solid var(--line);margin-top:36px;padding-top:20px;color:var(--muted);font-size:12.5px}.fbase p{margin:4px 0}
@media(max-width:760px){.fgrid{grid-template-columns:1fr 1fr}.fabout{grid-column:1/-1}}
</style>"""
HEAD = ('<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
  '<meta name="robots" content="noindex,nofollow,noarchive"><meta name="referrer" content="no-referrer"><meta name="theme-color" content="#041119">'
  '<link rel="icon" type="image/png" href="/brand/favicon.png"><link rel="apple-touch-icon" href="/brand/apple-touch-icon.png">'
  '<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Mitr:wght@400;500;600&display=swap" rel="stylesheet">')
for it in items:
    code = it['contentCode']
    if code not in slugs: slugs[code] = secrets.token_urlsafe(9).replace('-', 'x').replace('_', 'z')
    d = os.path.join(site, 'o', slugs[code]); os.makedirs(d)
    img = ''
    if it.get('imgSrc'):
        make_offer_image.make(it, os.path.join(d, 'offer.png'))
        import hashlib
        h = hashlib.sha256(open(os.path.join(d, 'offer.png'), 'rb').read()).hexdigest()[:10]
        it['imgName'] = f'offer-{h}.png'
        os.replace(os.path.join(d, 'offer.png'), os.path.join(d, it['imgName']))
        img = '<div class="thumb' + (' dim' if it['ended'] else '') + '"><img src="' + it['imgName'] + '" alt="" width="1200" height="628"></div>'
    end = 'Ended' if it['ended'] else ('Ongoing' if it['ongoing'] else 'Valid till ' + fmt(it.get('validityEnd')))
    url = f"{BASE}/o/{slugs[code]}/"
    plain = re.sub(r'\s+', ' ', (it.get('summary') or it.get('applicability') or '')).strip()
    desc = (plain[:157] + '...') if len(plain) > 160 else plain
    ogt = ('Offer ended: ' if it['ended'] else '') + it['title']
    og = (f'<meta name="description" content="{esc(desc)}"><meta property="og:type" content="article"><meta property="og:site_name" content="Benefiqs">'
          f'<meta property="og:title" content="{esc(ogt)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}">'
          + (f'<meta property="og:image" content="{url}{it["imgName"]}"><meta property="og:image:secure_url" content="{url}{it["imgName"]}"><meta property="og:image:type" content="image/png">'
             f'<meta property="og:image:width" content="1200"><meta property="og:image:height" content="628"><meta property="og:image:alt" content="{esc(it["title"])}">'
             if it.get('imgSrc') else '')
          + f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{esc(ogt)}"><meta name="twitter:description" content="{esc(desc)}">'
          + (f'<meta name="twitter:image" content="{url}{it["imgName"]}">' if it.get('imgSrc') else ''))
    banner = ('<div class="ended"><b>This offer has ended.</b> It is no longer available. Benefiqs tracks new card offers every day.</div>' if it['ended'] else '')
    appblk = (f'<div class="app"><p>' + ('Find live offers and the best card for every spend.' if it['ended'] else 'Know which card to use before you pay.') +
              f'</p><a href="{CTA_URL}">{CTA_TEXT}</a></div>')
    src = ''.join(f'<a href="{esc(s["url"])}" target="_blank" rel="noopener nofollow">{esc(s["name"] or "Official offer page")} &#8599;</a>' for s in it['official'])
    src_block = f'<div class="src"><h2>Official source</h2>{src}</div>' if src else '<div class="src"><h2>Source</h2><p class="muted">Compiled by Benefiqs. Confirm with your bank before you pay.</p></div>'
    steps = ''.join(f'<li>{esc(s)}</li>' for s in it['steps'])
    page = (f'<!DOCTYPE html><html lang="en-IN"><head>{HEAD}<title>{esc(ogt)} | Benefiqs</title>{og}{STYLE}</head><body>{HEADER}'
      f'<main class="wrap"><article class="card">{img}<div class="body">{banner}<div class="meta"><span class="tag {it["type"].lower()}">{it["type"]}</span>'
      f'<span>{esc(it["bankShow"] or "Multiple banks")}</span><span>{esc(it.get("category"))}</span><span class="end">{end}</span></div>'
      f'<h1>{esc(it["title"])}</h1><p class="appl">{esc(it.get("applicability"))}</p>'
      f'<h2>What is this</h2>{lines(it.get("summary"))}<h2>Reward structure</h2>{lines(it.get("rewardStructure"))}'
      f'<h2>How to avail</h2><ol>{steps}</ol><h2>Pro tip</h2>{lines(it.get("proTip"))}<h2>Important notes</h2>{lines(it.get("importantNotes"))}{src_block}{appblk}</div></article>'
      f'<p class="note">Offers are set by banks, card networks and merchants, and can change or end without notice. Check the issuer\'s terms before you pay. '
      f'Benefiqs does not give financial advice and is not paid for listing these offers. Updated {fmt(today)}.</p></main>{FOOTER}</body></html>')
    open(os.path.join(d, 'index.html'), 'w').write(page)
json.dump(dict(sorted(slugs.items())), open(slug_path, 'w'), indent=1)
open(os.path.join(site, '_redirects'), 'w').write('/ https://benefiqs.com/ 302\n/deals https://benefiqs.com/ 302\n/deals/* https://benefiqs.com/ 302\n')
open(os.path.join(site, '_headers'), 'w').write('/*\n  X-Robots-Tag: noindex, nofollow, noarchive\n  Referrer-Policy: no-referrer\n')
open(os.path.join(site, '404.html'), 'w').write('<!DOCTYPE html><meta charset="utf-8"><meta name="robots" content="noindex"><title>Benefiqs</title><meta http-equiv="refresh" content="0; url=https://benefiqs.com/">')
live = {it['contentCode'] for it in items if not it['ended']}
open(os.path.join(SITE_REPO, 'deal_links.txt'), 'w').write(''.join(f"{c}\thttps://deals.benefiqs.com/o/{slugs[c]}/\n" for c in sorted(live)))
print(len(items), 'offer pages (', sum(i['ended'] for i in items), 'ended ) in', site)
