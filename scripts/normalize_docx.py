#!/usr/bin/env python3
"""Rewrite an older Benefiqs docx into the admin panel parser format. Text content is kept verbatim.
Only these mechanical changes are made:
- every line becomes its own paragraph; steps become '- ' lines; sources become [name](url)
- bank names are mapped to the panel's names when the mapping is unambiguous
- Network with more than one value is left empty (Prem's rule, 2026-12-20)
- 'All ...' card phrases and 'None ...' exclusions are left empty (bank-wide offers)
- 'Ongoing' Validity End is omitted
- Image URL becomes the raw GitHub URL of the image with the same content code prefix
Usage: normalize_docx.py <in.docx> <out.docx> <YYYY-MM-DD> <panel_lists.json> <image filenames...>"""
import sys, json, re, subprocess, docx
from docx.shared import Pt

src, dst, day, lists_path = sys.argv[1:5]
images = sys.argv[5:]
lists = json.load(open(lists_path))
panel_banks = {b.lower(): b for b in lists["banks"]}
BANK_ALIASES = {"bank of baroda (bobcard)": "Bank of Baroda", "bobcard": "Bank of Baroda", "bob": "Bank of Baroda",
                "yes bank": "Yes Bank", "kotak mahindra bank": "Kotak Mahindra", "kotak": "Kotak Mahindra",
                "indusind": "IndusInd Bank", "amex": "American Express", "hdfc": "HDFC Bank", "axis": "Axis Bank",
                "icici": "ICICI Bank", "sbi": "SBI Card", "idfc first": "IDFC First Bank", "rbl": "RBL Bank",
                "standard chartered bank": "Standard Chartered", "au small finance bank": "AU Small Finance",
                "hsbc india": "HSBC", "federal": "Federal Bank", "au bank": "AU Small Finance"}
NET_ALIASES = {"american express": "Amex", "amex": "Amex", "visa": "Visa", "mastercard": "Mastercard", "rupay": "RuPay", "diners": "Diners", "diners club": "Diners"}
items = json.loads(subprocess.check_output([sys.executable, "-I", __file__.replace("normalize_docx.py", "docx_to_json.py"), src]))
changes = []
def bank(v):
    out = []
    for b in [x.strip() for x in (v or "").split(",") if x.strip()]:
        k = b.lower()
        m = panel_banks.get(k) or BANK_ALIASES.get(k)
        if m and m != b: changes.append(f"bank '{b}' -> '{m}'")
        out.append(m or b)
    return ", ".join(out)
d = docx.Document()
d.styles["Normal"].font.size = Pt(11)
d.add_paragraph(f"Benefiqs Daily Deals & Hacks - {day}", style="Title")
for it in items:
    code = it.get("contentCode", "")
    d.add_heading(f"[{it['type']}] {it['title']}", level=1)
    nets = it["networkList"]
    net = NET_ALIASES.get(nets[0].lower(), nets[0]) if len(nets) == 1 else ""
    if len(nets) > 1: changes.append(f"{code}: network '{it.get('network')}' -> blank")
    cards = it.get("appliesCards", "")
    if re.match(r"^\s*all\b", cards, re.I): changes.append(f"{code}: applies cards '{cards}' -> blank (bank-wide)"); cards = ""
    excl = it.get("excludedCards", "")
    if re.match(r"^\s*none\b", excl, re.I): excl = ""
    img = next((f for f in images if f.split("_")[0] == code), None)
    fields = [("Content Code", code), ("Category", it.get("category", "")), ("Status", "draft"),
              ("Applicability", it.get("applicability", "")), ("Applies to", it.get("appliesTo", "")),
              ("Network", net), ("Banks", bank(it.get("banks", ""))), ("Applies Cards", cards), ("Excluded Cards", excl),
              ("Validity Start", it.get("validityStart", ""))]
    if not it["ongoing"]: fields.append(("Validity End", it.get("validityEnd", "")))
    fields += [("Image URL", f"https://raw.githubusercontent.com/benefiqs/benefiqs-daily-deals/main/images/{day}/{img}" if img else ""),
               ("Engine Deal", it.get("engineDeal", "no"))]
    for k, v in fields: d.add_paragraph(f"{k}: {v}".rstrip())
    for head, key in (("What is this", "summary"), ("Reward structure", "rewardStructure")):
        d.add_heading(head, level=2)
        for ln in it.get(key, "").split("\n"): d.add_paragraph(ln)
    d.add_heading("How to avail", level=2)
    for s in it["steps"]: d.add_paragraph("- " + s)
    for head, key in (("Pro tip", "proTip"), ("Important notes", "importantNotes")):
        d.add_heading(head, level=2)
        for ln in it.get(key, "").split("\n"): d.add_paragraph(ln)
    d.add_heading("Sources", level=2)
    for s in it["sources"]:
        if s["url"]:
            name = s["name"] or re.sub(r"^www\.", "", s["url"].split("/")[2])
            d.add_paragraph(f"[{name}]({s['url']})")
d.save(dst)
print(json.dumps(changes, indent=0))
