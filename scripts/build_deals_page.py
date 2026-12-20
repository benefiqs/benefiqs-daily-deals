#!/usr/bin/env python3
"""Build the public benefiqs.com deals page from published_log.json and the batch docx files.
Shows only items that are published and not expired. Text comes from the docx unchanged.
Links only to official bank, network or merchant pages; aggregator links are left out.
Usage: python3 -I scripts/build_deals_page.py [YYYY-MM-DD]   -> site/deals/index.html + site/deals/img/"""
import json, subprocess, sys, os, shutil, html, datetime, glob, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
today = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()
AGG = {'credwiser.cc','cardinsider.com','paisabazaar.com','technofino.in','qubera.club','livefromalounge.com','cardwisehq.com',
       'points.casa','cardexpert.in','rivo.pe','livemint.com','creditcraftpro.com','indiafreestuff.in','desidime.com',
       'greatindianmiles.com','reddit.com','x.com','instagram.com','facebook.com'}
OVERRIDE_SOURCES = {"AMEX-APPLE-01": [{"name": "American Express Apple offer",
    "url": "https://www.americanexpress.com/en-in/benefits/amex-offers/offers/gold-card/retail.apple0.html"}]}
log = json.load(open(os.path.join(ROOT, 'published_log.json')))
out = os.path.join(ROOT, 'site', 'deals'); img_out = os.path.join(out, 'img')
shutil.rmtree(out, ignore_errors=True); os.makedirs(img_out)
cache, items = {}, []
for e in log:
    if e.get('expiredAt'): continue
    v = e.get('validityEnd', '')
    if v and not v.lower().startswith('ongoing') and v < today: continue
    p = os.path.join(ROOT, 'docs', e['date'], f"Benefiqs_Deals_Hacks_{e['date']}.docx")
    if p not in cache: cache[p] = json.loads(subprocess.check_output([sys.executable, '-I', os.path.join(ROOT, 'scripts', 'docx_to_json.py'), p]))
    it = next(x for x in cache[p] if x['contentCode'] == e['contentCode'])
    srcs = OVERRIDE_SOURCES.get(e['contentCode']) or it['sources']
    it['official'] = [s for s in srcs if s.get('url') and s['url'].split('/')[2].replace('www.', '') not in AGG]
    imgs = glob.glob(os.path.join(ROOT, 'images', e['date'], e['contentCode'] + '_*.png'))
    if imgs:
        shutil.copy(imgs[0], os.path.join(img_out, e['contentCode'] + '.png')); it['img'] = 'img/' + e['contentCode'] + '.png'
    it['bankShow'] = e.get('bank') or ''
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
banks = sorted({x['bankShow'] for x in items if x['bankShow']})
cards = []
for it in items:
    end = 'Ongoing' if it['ongoing'] else 'Valid till ' + fmt(it.get('validityEnd'))
    src = ''.join(f'<a href="{esc(s["url"])}" target="_blank" rel="noopener nofollow">{esc(s["name"] or "Official offer page")} &#8599;</a>' for s in it['official'])
    src_block = f'<div class="src"><h4>Official source</h4>{src}</div>' if src else '<div class="src"><h4>Source</h4><p class="muted">Compiled by Benefiqs. Confirm with your bank before you pay.</p></div>'
    steps = ''.join(f'<li>{esc(s)}</li>' for s in it['steps'])
    cards.append(f'''<article class="card" id="{esc(it['contentCode'])}" data-type="{it['type']}" data-bank="{esc(it['bankShow'])}">
<div class="thumb">{f'<img src="{it["img"]}" alt="" loading="lazy" width="1200" height="628">' if it.get('img') else ''}</div>
<div class="body"><div class="meta"><span class="tag {it['type'].lower()}">{it['type']}</span><span>{esc(it['bankShow'] or 'Multiple banks')}</span><span>{esc(it.get('category'))}</span><span class="end">{end}</span></div>
<h3>{esc(it['title'])}</h3><p class="appl">{esc(it.get('applicability'))}</p>
<details><summary>See details</summary>
<h4>What is this</h4>{lines(it.get('summary'))}
<h4>Reward structure</h4>{lines(it.get('rewardStructure'))}
<h4>How to avail</h4><ol>{steps}</ol>
<h4>Pro tip</h4>{lines(it.get('proTip'))}
<h4>Important notes</h4>{lines(it.get('importantNotes'))}
{src_block}</details></div></article>''')
bank_opts = ''.join(f'<option value="{esc(b)}">{esc(b)}</option>' for b in banks)
page = f'''<!DOCTYPE html><html lang="en-IN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Credit Card Deals and Hacks in India | Benefiqs</title>
<meta name="description" content="Current credit card offers and reward hacks for Indian cardholders, checked and updated by Benefiqs.">
<link rel="canonical" href="https://deals.benefiqs.com/deals/"><meta name="theme-color" content="#020609">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Mitr:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--blue:#005182;--teal:#54CCCC;--bg:#020609;--panel:#0b141b;--line:#1b2a36;--text:#e8eef3;--muted:#8fa3b3}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font-family:Mitr,"Segoe UI",Arial,sans-serif;font-weight:400;line-height:1.55}}
a{{color:var(--teal)}}header{{border-bottom:1px solid var(--line)}}.wrap{{max-width:1120px;margin:0 auto;padding:0 20px}}
.top{{display:flex;align-items:center;justify-content:space-between;height:64px}}.logo{{font-weight:500;letter-spacing:.12em;color:var(--text);text-decoration:none}}
.logo b{{color:var(--teal)}}.hero{{padding:56px 0 28px}}.hero h1{{font-size:clamp(30px,5vw,46px);line-height:1.15;margin:0 0 12px;font-weight:500}}
.hero p{{color:var(--muted);max-width:640px;margin:0}}.bar{{display:flex;gap:10px;flex-wrap:wrap;margin:28px 0 8px}}
.bar button,.bar select{{background:var(--panel);color:var(--text);border:1px solid var(--line);border-radius:999px;padding:9px 16px;font:inherit;cursor:pointer}}
.bar button[aria-pressed=true]{{background:var(--teal);color:#02131a;border-color:var(--teal)}}.count{{color:var(--muted);font-size:14px;margin:6px 0 18px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:18px;padding-bottom:40px}}
.card{{background:var(--panel);border:1px solid var(--line);border-radius:16px;overflow:hidden;display:flex;flex-direction:column}}
.card:target{{outline:2px solid var(--teal)}}.thumb img{{width:100%;height:auto;display:block;aspect-ratio:1200/628;object-fit:cover}}
.body{{padding:16px 18px 18px}}.meta{{display:flex;flex-wrap:wrap;gap:8px;font-size:12.5px;color:var(--muted);align-items:center}}
.tag{{font-weight:500;border-radius:6px;padding:2px 8px;font-size:11.5px;letter-spacing:.06em}}.tag.deal{{background:var(--blue);color:#fff}}.tag.hack{{background:var(--teal);color:#02131a}}
.end{{margin-left:auto}}h3{{font-size:18px;font-weight:500;margin:10px 0 6px;line-height:1.35}}.appl{{color:var(--muted);font-size:14px;margin:0 0 8px}}
details summary{{cursor:pointer;color:var(--teal);font-size:14px;padding:6px 0}}h4{{font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--teal);margin:16px 0 6px;font-weight:500}}
details p,details li{{font-size:14.5px}}ul,ol{{padding-left:20px;margin:0}}.src a{{display:block;font-size:14px;margin:4px 0;word-break:break-word}}.muted{{color:var(--muted)}}
.note{{border-top:1px solid var(--line);color:var(--muted);font-size:13px;padding:24px 0 40px}}
</style></head><body>
<header><div class="wrap top"><a class="logo" href="https://benefiqs.com/">BENEFIQS<b>.</b></a><a href="https://benefiqs.com/">Home</a></div></header>
<main class="wrap"><section class="hero"><h1>Credit card deals and hacks</h1>
<p>Current offers and reward strategies for Indian credit cards. Each one lists the cards it applies to, how to use it and when it ends. Updated {fmt(today)}.</p></section>
<div class="bar" role="group" aria-label="Filter"><button aria-pressed="true" data-f="ALL">All</button><button aria-pressed="false" data-f="DEAL">Deals</button><button aria-pressed="false" data-f="HACK">Hacks</button>
<select id="bank" aria-label="Bank"><option value="">All banks</option>{bank_opts}</select></div>
<p class="count" id="count"></p><div class="grid" id="grid">{''.join(cards)}</div>
<p class="note">Offers are set by banks, card networks and merchants, and can change or end without notice. Check the issuer's terms before you pay. Benefiqs does not give financial advice and is not paid for listing these offers.</p></main>
<script>
(function(){{var t='ALL',b='',btns=document.querySelectorAll('.bar button'),sel=document.getElementById('bank'),cs=document.querySelectorAll('.card'),c=document.getElementById('count');
function u(){{var n=0;cs.forEach(function(x){{var s=(t==='ALL'||x.dataset.type===t)&&(!b||x.dataset.bank===b);x.style.display=s?'':'none';if(s)n++}});c.textContent=n+(n===1?' offer':' offers')}}
btns.forEach(function(x){{x.onclick=function(){{t=x.dataset.f;btns.forEach(function(y){{y.setAttribute('aria-pressed',y===x)}});u()}}}});sel.onchange=function(){{b=sel.value;u()}};
if(location.hash){{var el=document.querySelector(location.hash+' details');if(el)el.open=true}}u()}})();
</script></body></html>'''
open(os.path.join(out, 'index.html'), 'w').write(page)
print(len(items), 'items;', len(banks), 'banks;', os.path.join(out, 'index.html'))
