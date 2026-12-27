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

import re, difflib
FILLER = {"credit", "card", "bank", "the", "ltd", "limited"}
def loose(name):
    """Base name with punctuation and filler words removed: 'Kotak Air Credit Card' -> 'kotak air'."""
    words = re.sub(r"[^a-z0-9+&₹ ]", " ", base(name)).split()
    return " ".join(w for w in words if w not in FILLER)
by_loose = {}
for c in lists["cards"]: by_loose.setdefault(loose(c["name"]), []).append(c["name"])
MIN_CARDS = int(lists.get("minCards", 0))

def resolve(name, only_net):
    """Every card in the list that is this card: an exact name match plus its other
    network versions, or else a loose match (filler words and network tag ignored).
    Returns (names, how) with how 'exact', 'variants', 'loose' or '' when nothing matches."""
    def keep(v): return not (only_net and net_of(v) and net_of(v) != only_net)
    if norm(name) in cards:
        names = [name] + [v for v in by_base.get(base(name), []) if norm(v) != norm(name) and keep(v)]
        return [cards[norm(n)]["name"] for n in names], ("exact" if len(names) == 1 else "variants")
    hit = [v for v in by_loose.get(loose(name), []) if keep(v)]
    return (hit, "loose") if hit else ([], "")

bank_of = {}
for c in lists["cards"]: bank_of[c["name"]] = c.get("bank", "")
def closest(name, banks_wanted):
    """Up to 3 near names from the list, from the item's own banks when the list says the bank."""
    pool = [c["name"] for c in lists["cards"] if not banks_wanted or not c.get("bank") or norm(c["bank"]) in banks_wanted]
    keys = {loose(n): n for n in pool}
    return [keys[k] for k in difflib.get_close_matches(loose(name), list(keys), n=3, cutoff=0.5)]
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
    # Every card is checked against the full card list (449 cards, template v9.46)
    # before anything is held. A card is held only when no card in the list is it.
    only_net = norm(it["networkList"][0]) if len(it["networkList"]) == 1 else ""
    if MIN_CARDS and len(lists["cards"]) < MIN_CARDS:
        hold.append("card list has %d cards, fewer than the %d of template v9.46: refresh config/panel_lists.json from the panel first" % (len(lists["cards"]), MIN_CARDS))
    resolved = {}
    for field, key in (("card", "appliesCardList"), ("excluded card", "excludedCardList")):
        out_names, bad = [], []
        tagged = {norm(x) for x in it[key]}
        for c in it[key]:
            names, how = resolve(c, only_net)
            if not names:
                near = closest(c, {norm(b) for b in it["bankList"]})
                bad.append(c + (" (closest: " + "; ".join(near) + ")" if near else ""))
                continue
            extra = [n for n in names if norm(n) not in tagged]
            if how == "variants" and extra: notes.append("%s '%s' also covers its other network versions: %s" % (field, c, ", ".join(extra)))
            if how == "loose": notes.append("%s '%s' matched to: %s" % (field, c, ", ".join(names)))
            for n in names:
                if n not in out_names: out_names.append(n)
        if bad: hold.append(field + " not in the 449-card list: " + ", ".join(bad))
        resolved[key] = out_names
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
                "panelCards": [n + " (" + cards[norm(n)]["id"] + ")" for n in resolved["appliesCardList"]],
                "panelExcluded": [n + " (" + cards[norm(n)]["id"] + ")" for n in resolved["excludedCardList"]]})
json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
