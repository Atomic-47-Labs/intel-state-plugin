#!/usr/bin/env python3
"""
build_gtm_report.py  —  GTM Report Engine: facility -> report.json

Turns a domain's intel-state YAML into the report.json consumed by
gtm-report-engine.html.

Design (data + authored overlay):
  * The conceptual/narrative sections (meta.capline, valueChain, gtm goals/actions,
    channel interlock prose, foot) live in an *overlay* JSON you hand-author once.
  * The *actor* sections (battle cards + actor map) are refreshed from the facility
    entities every build, so when you add/score an entity in intel-state it shows up
    in the report. Hand-tuned cards in the overlay are preserved (merge by name);
    entities not yet in the overlay are appended as DRAFT cards to refine.

Usage:
  python3 build_gtm_report.py \
      --domain <slug> \
      --facility .. \
      --overlay overlays/<slug>.overlay.json \
      --out <facility>/reports/data/<slug>.report.json \
      --version 1.1 [--embed gtm-report-engine.html]

Requires PyYAML.
"""
import argparse, json, os, glob, re, datetime, sys
try:
    import yaml
except ImportError:
    sys.exit("PyYAML required:  pip install --break-system-packages pyyaml")

# ---- entity -> actor type / group ----------------------------------------
GROUP_BY_TYPE = {
    "ally":     "Power allies & channel",
    "ind":      "Power allies & channel",
    "buyer":    "Buyers",
    "inc":      "Incumbents / gatekeepers",
    "enabler":  "Amplifiers / enablers",
    "comp":     "Competitors",
}
CHIP_BY_TYPE = {"ally":"Ally · Channel","ind":"Individual","buyer":"Buyer",
                "inc":"Incumbent","enabler":"Enabler","comp":"Competitor"}

def classify(e):
    rt = (e.get("relationship_type") or "").lower()
    st = (e.get("status") or "").lower()
    et = (e.get("entity_type") or "").lower()
    band = (e.get("competitive_band") or "").lower()
    if "incumbent" in rt or "incumbent" in band:
        return "inc"
    if "channel-partner" in rt and ("ecosystem" in rt or "association" in rt or "research" in rt or "community" in rt):
        return "enabler"
    if et.startswith("academic") or et.startswith("research"):
        return "enabler"
    if "channel" in rt or st == "active_partner" or st == "prospect_partner" or "integrate" in rt:
        return "ally"
    if st == "competitor":
        return "comp"
    if st in ("prospect","watchlist") or "producer" in et or "facility" in et:
        return "buyer"
    return "enabler"

def trim(s, n=200):
    s = " ".join((s or "").split())
    return (s[:n-1] + "…") if len(s) > n else s

def card_from_entity(e):
    t = classify(e)
    name = e.get("name","(unnamed)")
    fields = []
    if e.get("overview"): fields.append(["What", trim(e["overview"])])
    ca = e.get("competitive_assessment") or {}
    why = ca.get("opportunity") or ca.get("overlap") or ""
    mf = e.get("mandate_fit") or []
    if not why and mf and isinstance(mf, list):
        why = (mf[0].get("notes") if isinstance(mf[0], dict) else "") or ""
    if why: fields.append(["Why", trim(why)])
    move = ca.get("role") or ca.get("opportunity") or ""
    if move and move != why: fields.append(["Our move", trim(move)])
    gaps = e.get("intel_gaps") or []
    if gaps: fields.append(["Watch", trim(gaps[0])])
    # links
    links = []
    for src in (e.get("sources") or []):
        if isinstance(src,str) and src.startswith("http"):
            host = re.sub(r"^https?://(www\.)?","",src).split("/")[0]
            links.append([host, src]);
        if len(links) >= 3: break
    for c in (e.get("key_contacts") or []):
        if isinstance(c,dict) and c.get("email"):
            links.append([c["email"], "mailto:"+c["email"]])
    ask = ""
    if gaps: ask = "Close: " + trim(gaps[0], 120)
    return {"name":name,"type":t,"chip":CHIP_BY_TYPE.get(t,"Actor"),
            "fields":fields,"ask":ask,"links":links,"_draft":True}

def actor_from_entity(e):
    t = classify(e)
    color = {"ally":"product","ind":"product","buyer":"buyer","inc":"building",
             "enabler":"enabler","comp":"new"}.get(t,"enabler")
    st = (e.get("status") or "").lower()
    # crude influence/alignment heuristic (nudge later in overlay)
    score = None
    for mfs in (e.get("mandate_fit_scores") or {}).values():
        if isinstance(mfs,dict) and "score" in mfs: score = max(score or 0, mfs["score"])
    inf = 60; al = 50
    if t == "ally": inf, al = 80, 80
    elif t == "ind": inf, al = 70, 82
    elif t == "buyer": inf, al = 70, 52; al = 52 + (score or 0)  # higher score => leaning
    elif t == "inc": inf, al = 75, 40
    elif t == "enabler": inf, al = 42, 70
    elif t == "comp": inf, al = 45, 26
    al = max(8, min(95, al)); inf = max(8, min(95, inf))
    tip = {"t":e.get("name",""), "r":trim(e.get("overview",""),140),
           "m":trim((e.get("competitive_assessment") or {}).get("role","") or "Engage per posture.",90),
           "i":trim((e.get("intel_gaps") or [""])[0],90)}
    return {"label":e.get("name","")[:28],"inf":inf,"al":al,"side":"left","color":color,"tip":tip,"_draft":True}

# ---- merge helpers --------------------------------------------------------
def index_cards(overlay):
    idx = {}
    for g in overlay.get("actors",{}).get("groups",[]):
        for c in g.get("cards",[]):
            idx[c["name"].lower().strip("★ ").strip()] = True
    return idx

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", required=True)
    ap.add_argument("--facility", default="..", help="path to facility root")
    ap.add_argument("--overlay", default=None)
    ap.add_argument("--skeleton", action="store_true", help="build with no overlay (actors from YAML only)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--version", default=None)
    ap.add_argument("--embed", default=None, help="also rewrite the engine's embedded JSON")
    a = ap.parse_args()

    if a.skeleton or not a.overlay:
        report = {
            "schema":"gtm-report/v1",
            "meta":{"kicker":"GTM","title":"Actor Report","subtitle":"auto-built from intel-state entities","version":"0.1","refs":""},
            "valueChain":{"title":"Map 1 · Value chain","em":"— author in the overlay","lead":"Skeleton: add value-chain nodes in the overlay.",
                "bands":[{"t":"NEW · HIGH-VALUE","s":"build it","c":"new"},{"t":"BUILDING","s":"bespoke → repeatable","c":"building"},{"t":"PROVEN PRODUCT","s":"plug in","c":"product"},{"t":"COMMODITY · UTILITY","s":"just buy it","c":"commodity"}],
                "nodes":[],"edges":[],"moves":[],"brackets":[]},
            "actorMap":{"title":"Map 2 · Actors","em":"— auto-placed from intel-state","lead":"Positions are heuristic (status/score) — nudge in the overlay.",
                "xAxis":"INFLUENCE OVER OUR SUCCESS  →","yAxis":"ALIGNMENT WITH US  →",
                "quadrants":[{"pos":"tr","label":"POWER ALLIES","c":"product"},{"pos":"tl","label":"AMPLIFIERS","c":"enabler"},{"pos":"br","label":"BUYERS & GATEKEEPERS","c":"building"},{"pos":"bl","label":"COMPETITORS","c":"new"}],"actors":[]},
            "gtm":{"goals":[],"actions":[],"guardrail":"","captureStages":[],"unlock":None},
            "actors":{"groups":[]},
            "channel":{"title":"Channel Architecture","meta":"","lead":"Skeleton: author the prongs in the overlay.","prongs":[],"interlock":None,"subChannels":[],"sequencedAsks":[],"note":""},
            "foot":"Auto-built skeleton from intel-state — author narrative & maps in an overlay."
        }
    else:
        report = json.load(open(a.overlay, encoding="utf-8"))
    report.setdefault("meta",{})["domain"] = a.domain
    if a.version: report["meta"]["version"] = a.version
    report["meta"]["generated"] = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

    dom = os.path.join(a.facility, "domains", a.domain)
    man = os.path.join(dom, "manifest.yaml")
    if os.path.exists(man):
        m = yaml.safe_load(open(man, encoding="utf-8")) or {}
        report["meta"].setdefault("kicker", (m.get("name","").split("—")[0].strip() or a.domain))

    # refresh actors from entities (append new ones as drafts)
    have = index_cards(report)
    appended = 0
    groups = {g["title"]: g for g in report.setdefault("actors",{}).setdefault("groups",[])}
    am_have = {x["label"].lower().strip("★ ").strip() for x in report.setdefault("actorMap",{}).setdefault("actors",[])}
    for fp in sorted(glob.glob(os.path.join(dom, "entities", "*.yaml"))):
        try:
            e = yaml.safe_load(open(fp, encoding="utf-8")) or {}
        except Exception as ex:
            print("skip", fp, ex); continue
        key = (e.get("name","")).lower().strip("★ ").strip()
        if not key or key in have:
            continue
        card = card_from_entity(e)
        gt = GROUP_BY_TYPE.get(card["type"], "Amplifiers / enablers")
        if gt not in groups:
            groups[gt] = {"title": gt, "cards": []}
            report["actors"]["groups"].append(groups[gt])
        groups[gt]["cards"].append(card)
        if key not in am_have:
            report["actorMap"]["actors"].append(actor_from_entity(e))
        appended += 1

    json.dump(report, open(a.out,"w",encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"wrote {a.out}  ·  v{report['meta'].get('version')}  ·  {appended} new entity card(s) appended (marked _draft)")

    if a.embed and os.path.exists(a.embed):
        html = open(a.embed, encoding="utf-8").read()
        new = '<script id="embedded" type="application/json">\n' + json.dumps(report, ensure_ascii=False, indent=2) + '\n</script>'
        html = re.sub(r'<script id="embedded" type="application/json">.*?</script>', lambda _: new, html, flags=re.S)
        open(a.embed,"w",encoding="utf-8").write(html)
        print("embedded refreshed:", a.embed)

if __name__ == "__main__":
    main()
