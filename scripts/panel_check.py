#!/usr/bin/env python3
"""Check parsed items against the admin panel pick-lists and the published log.
Usage: python3 -I panel_check.py items.json config/panel_lists.json published_log.json [YYYY-MM-DD]
Prints JSON: one entry per item with status READY, HOLD or SKIP and the reasons."""
import sys, json, datetime

def norm(s): return " ".join((s or "").lower().split())

NETS = ("visa", "mastercard", "rupay", "amex", "diners", "rupay upi", "visa + rupay")
def base(name):
    """Card name without a trailing network tag: 'SBI Cashback (RuPay)' -> 'sbi cashback'."""
    n = norm(name)
    for net in NETS:
        if n.endswith("(" + net + ")"): return n[: -len(net) - 2].strip()
    return n
def net_of(name):
    n = norm(name)
    for net in NETS:
        if n.endswith("(" + net + ")"): return net
    return ""

items = json.load(open(sys.argv[1])); lists = json.load(open(sys.argv[2]))
log = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else []
today = sys.argv[4] if len(sys.argv) > 4 else datetime.date.today().isoformat()
banks = {norm(b): b for b in lists["banks"]}
cards = {norm(c["name"]): c for c in lists["cards"]}
by_base = {}
for c in lists["cards"]: by_base.setdefault(base(c["name"]), []).append(c["name"])
nets = {norm(n): n for n in lists["networks"]}
done_codes = {e.get("contentCode") for e in log}
done_titles = {norm(e.get("title")) for e in log}
out = []
for it in items:
    hold, skip, notes = [], [], []
    if it.get("contentCode") in done_codes or norm(it["title"]) in done_titles:
        skip.append("already published (published_log.json)")
    if not it.get("ongoing") and it.get("validityEnd", "") < today:
        skip.append("validity ended " + it.get("validityEnd", ""))
    bad_banks = [b for b in it["bankList"] if norm(b) not in banks]
    if bad_banks: hold.append("bank not in panel list: " + ", ".join(bad_banks))
    bad_cards = [c for c in it["appliesCardList"] if norm(c) not in cards]
    if bad_cards: hold.append("card not in panel list: " + ", ".join(bad_cards))
    bad_ex = [c for c in it["excludedCardList"] if norm(c) not in cards]
    if bad_ex: hold.append("excluded card not in panel list: " + ", ".join(bad_ex))
    # v9.46 lists many cards once per network. A tagged card whose other network
    # versions are not tagged would target only part of the cardholders.
    only_net = norm(it["networkList"][0]) if len(it["networkList"]) == 1 else ""
    for field, lst in (("card", it["appliesCardList"]), ("excluded card", it["excludedCardList"])):
        tagged = {norm(c) for c in lst}
        missing_v = sorted({v for c in lst for v in by_base.get(base(c), [])
                            if norm(v) not in tagged and not (only_net and net_of(v) and net_of(v) != only_net)})
        if missing_v: hold.append("other network version of a tagged " + field + " not listed: " + ", ".join(missing_v))
    bad_net = [n for n in it["networkList"] if norm(n) not in nets]
    if bad_net: hold.append("network not in panel list: " + ", ".join(bad_net))
    panel_network = it["networkList"][0] if len(it["networkList"]) == 1 and not bad_net else ""
    if len(it["networkList"]) > 1: notes.append("more than one network, panel network left blank")
    if not any(s.get("url") for s in it["sources"]): hold.append("no source link")
    required = {"contentCode": "Content Code", "category": "Category", "appliesTo": "Applies to",
                "validityStart": "Validity Start", "summary": "What is this", "rewardStructure": "Reward structure",
                "proTip": "Pro tip", "importantNotes": "Important notes"}
    missing = [label for k, label in required.items() if not (it.get(k) or "").strip()]
    if not it["bankList"]: missing.append("Banks")
    if len(it["steps"]) < 2: missing.append("How to avail (needs 2 or more steps)")
    if not it.get("ongoing") is True and not (it.get("validityEnd") or "").strip(): missing.append("Validity End")
    if it.get("type") == "DEAL" and it.get("ongoing"): missing.append("Validity End (a DEAL must have an end date)")
    if missing: hold.append("missing sections: " + ", ".join(missing))
    if not it.get("imageUrl", "").startswith("https://"): hold.append("image URL is not a public https link")
    status = "SKIP" if skip else ("HOLD" if hold else "READY")
    out.append({"contentCode": it.get("contentCode"), "title": it["title"], "status": status,
                "reasons": skip + hold, "notes": notes, "panelNetwork": panel_network,
                "panelBanks": [banks[norm(b)] for b in it["bankList"] if norm(b) in banks],
                "panelCards": [cards[norm(c)]["name"] + " (" + cards[norm(c)]["id"] + ")" for c in it["appliesCardList"] if norm(c) in cards],
                "panelExcluded": [cards[norm(c)]["name"] + " (" + cards[norm(c)]["id"] + ")" for c in it["excludedCardList"] if norm(c) in cards]})
json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
