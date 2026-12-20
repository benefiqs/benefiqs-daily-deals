#!/usr/bin/env python3
"""Read a Benefiqs Deals & Hacks docx and print a JSON list of items.
Usage: python3 -I docx_to_json.py <file.docx> > items.json
Every value comes from the docx text. Nothing is added."""
import sys, json, re
import docx

KEYS = {"content code": "contentCode", "category": "category", "status": "status",
        "applicability": "applicability", "applies to": "appliesTo", "network": "network",
        "banks": "banks", "applies cards": "appliesCards", "excluded cards": "excludedCards",
        "validity start": "validityStart", "validity end": "validityEnd", "image url": "imageUrl",
        "engine deal": "engineDeal"}
SECTIONS = {"what is this": "summary", "reward structure": "rewardStructure", "how to avail": "steps",
            "pro tip": "proTip", "important notes": "importantNotes", "sources": "sources"}

def lines_of(doc):
    out = []
    for p in doc.paragraphs:
        # a soft line break inside a paragraph is a separate line
        for ln in p.text.split("\n"):
            out.append((p.style.name if p.style is not None else "", ln.strip()))
    return out

def split_list(v):
    v = (v or "").strip()
    if not v or v.lower() in ("none", "none specified", "n/a", "-"):
        return []
    return [x.strip() for x in v.split(",") if x.strip()]

def main(path):
    items, cur, sec = [], None, None
    for style, ln in lines_of(docx.Document(path)):
        if not ln:
            continue
        m = re.match(r"^\[(DEAL|HACK)\]\s+(.*)$", ln)
        if m:
            cur = {"type": m.group(1), "title": m.group(2).strip(), "summary": "", "rewardStructure": "",
                   "steps": [], "proTip": "", "importantNotes": "", "sources": []}
            items.append(cur); sec = None; continue
        if cur is None:
            continue
        if ln.lower() in SECTIONS:
            sec = SECTIONS[ln.lower()]; continue
        if sec is None:
            k, _, v = ln.partition(":")
            if k.strip().lower() in KEYS and _:
                cur[KEYS[k.strip().lower()]] = v.strip()
            continue
        if sec == "steps":
            cur["steps"].append(re.sub(r"^(\d+[.)]|-|\u2022)\s*", "", ln))
        elif sec == "sources":
            mm = re.match(r"^\[(.+?)\]\((https?://\S+)\)$", ln) or re.match(r"^(?:(.+?):\s+)?(https?://\S+)$", ln)
            if mm:
                cur["sources"].append({"name": (mm.group(1) or "").strip(), "url": mm.group(2)})
            else:
                cur["sources"].append({"name": ln, "url": ""})
        else:
            cur[sec] = (cur[sec] + "\n" + ln) if cur[sec] else ln
    for it in items:
        it["networkList"] = split_list(it.get("network"))
        it["bankList"] = split_list(it.get("banks"))
        it["appliesCardList"] = split_list(it.get("appliesCards"))
        it["excludedCardList"] = split_list(it.get("excludedCards"))
        it["ongoing"] = (it.get("validityEnd", "").strip().lower() == "" or it.get("validityEnd", "").strip().lower().startswith("ongoing"))
    json.dump(items, sys.stdout, indent=1, ensure_ascii=False)

if __name__ == "__main__":
    main(sys.argv[1])
