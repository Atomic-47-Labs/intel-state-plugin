#!/usr/bin/env python3
"""
bundle_reports.py — consolidate every report JSON into one self-contained app.

Scans for report JSONs, embeds them all into _app.template.html, and writes
gtm-reports.html with a dropdown to switch between reports (plus the
Load-JSON picker / drag-drop for ad-hoc files).

Because a static file can't read a directory at runtime (browser security),
"loading from the directory" happens here, at build time.

Usage:
  python3 bundle_reports.py                 # default scan + output
  python3 bundle_reports.py --out gtm-reports.html
"""
import argparse, glob, json, os, re, sys

def dom_from_path(p):
    parts = os.path.abspath(p).split(os.sep)
    return parts[parts.index("domains")+1] if "domains" in parts else os.path.basename(p).split(".")[0]

def pretty_name(facility, dom):
    man = os.path.join(facility, "domains", dom, "manifest.yaml")
    if os.path.exists(man):
        for line in open(man, encoding="utf-8"):
            if line.startswith("name:"):
                nm = line.split(":",1)[1].strip().strip('"').strip("'")
                return nm.split("—")[0].strip() or dom
    return dom

def discover(facility):
    found = {}
    for p in sorted(glob.glob(os.path.join(facility, "domains", "*", "reports", "data", "*.report.json"))):
        if "autobuild" in os.path.basename(p):
            continue
        found[dom_from_path(p)] = p  # one report per domain
    return found  # {domain: path}

def _facility_field(manifest_path, field, fallback):
    """Pull facility.<field> from a standalone facility manifest (no yaml dep)."""
    try:
        txt = open(manifest_path, encoding="utf-8").read()
    except OSError:
        return fallback
    m = re.search(r'(?ms)^facility:\s*\n((?:[ \t]+.*\n?)+)', txt)
    block = m.group(1) if m else txt
    s = re.search(r'^[ \t]*' + field + r':[ \t]*["\']?([^"\'\n]+)', block, re.M)
    return s.group(1).strip() if s else fallback

def discover_external(portfolio_path):
    """Read portfolio.json -> {slug: {path, name}} for standalone facilities."""
    out = {}
    if not os.path.exists(portfolio_path):
        return out
    cfg = json.load(open(portfolio_path, encoding="utf-8"))
    for root in cfg.get("external_facilities", []):
        if not os.path.isdir(root):
            print("  ! external facility missing, skipped:", root); continue
        reps = [p for p in sorted(glob.glob(os.path.join(root, "reports", "data", "*.report.json")))
                if "autobuild" not in os.path.basename(p)]
        if not reps:
            print("  ! no report.json in", root); continue
        man = os.path.join(root, "manifest.yaml")
        slug = _facility_field(man, "slug", os.path.basename(os.path.dirname(root)))
        name = _facility_field(man, "name", slug)
        out[slug] = {"path": reps[0], "name": name, "root": root}
    return out

# ── portfolio aggregation ────────────────────────────────────────────────
def _signal_text(txt):
    m = re.search(r'^headline:\s*(.+)$', txt, re.M)
    if m:
        return m.group(1).strip().strip('"').strip("'")
    for key in ("summary", "detail", "description"):
        m = re.search(r'(?m)^' + key + r':\s*[>|]?[ \t]*\n((?:[ \t]+.*\n?)+)', txt)
        if m:
            body = " ".join(l.strip() for l in m.group(1).splitlines())
            return re.sub(r'\s+', ' ', body).strip()
        m2 = re.search(r'(?m)^' + key + r':[ \t]*(.+)$', txt)
        if m2 and m2.group(1).strip() not in (">", "|", ""):
            return m2.group(1).strip().strip('"').strip("'")
    return ""

def _signal_entities(txt):
    ids = set()
    for key in ("entities", "entities_referenced"):
        m = re.search(r'(?m)^' + key + r':[ \t]*\[([^\]]*)\]', txt)
        if m:
            for tok in m.group(1).split(','):
                ids.add(tok.strip().strip('"').strip("'"))
        m2 = re.search(r'(?m)^' + key + r':[ \t]*\n((?:[ \t]*-[ \t]*.+\n?)+)', txt)
        if m2:
            for line in m2.group(1).splitlines():
                mm = re.match(r'\s*-\s*(\S+)', line)
                if mm:
                    ids.add(mm.group(1).strip().strip('"').strip("'"))
    return sorted(i for i in ids if re.match(r'^[A-Z]{2,4}-[CE]-?\d', i))

def _block(txt, key, cap=600):
    m = re.search(r'(?m)^' + key + r':\s*[>|]?[ \t]*\n((?:[ \t]+.*\n?)+)', txt)
    if m:
        body = " ".join(l.strip() for l in m.group(1).splitlines())
        return re.sub(r'\s+', ' ', body).strip()[:cap]
    m2 = re.search(r'(?m)^' + key + r':[ \t]*(.+)$', txt)
    if m2:
        v = m2.group(1).strip()
        if v not in ('>', '|', ''):
            return _clean(v)[:cap]
    return ""

def _signal_weight(txt):
    iv = re.search(r'intelligence_value:\s*"?(\w+)', txt)
    if iv:
        return {"high": 3, "medium": 2, "low": 1}.get(iv.group(1).lower(), 1)
    ty = re.search(r'^type:\s*"?(\w+)', txt, re.M)
    if ty:
        return {"positive": 2, "negative": 2, "neutral": 1}.get(ty.group(1).lower(), 1)
    return 1

def parse_signals(sigdir, label, slug):
    out = []
    if not sigdir or not os.path.isdir(sigdir):
        return out
    for fp in glob.glob(os.path.join(sigdir, "**", "*.yaml"), recursive=True):
        try:
            txt = open(fp, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        text = _signal_text(txt)
        if not text:
            continue
        sid = re.search(r'^id:\s*(\S+)', txt, re.M)
        dt = re.search(r'^date:\s*([0-9]{4}-[0-9]{2}-[0-9]{2})', txt, re.M)
        ty = re.search(r'^type:\s*"?(positive|negative|neutral)', txt, re.M)
        out.append({"project": slug, "projectLabel": label,
                    "id": sid.group(1) if sid else os.path.basename(fp),
                    "date": dt.group(1) if dt else "",
                    "sentiment": ty.group(1) if ty else "",
                    "entities": _signal_entities(txt),
                    "source": _clean(_ys(txt, "source") or _ys(txt, "logged_by")),
                    "stype": _clean(_ys(txt, "subtype") or _ys(txt, "signal_type")),
                    "text": text[:220],
                    "analysis": (_block(txt, "detail") or _block(txt, "summary") or _block(txt, "description") or text)[:560],
                    "action": _block(txt, "action", 320),
                    "weight": _signal_weight(txt)})
    return out

# ── analyzed intel (markdown briefs) ─────────────────────────────────────
def _collect_para(lines, j, cap):
    para = []
    for k in range(j, len(lines)):
        t = lines[k].strip()
        if not t:
            break
        para.append(t)
    return re.sub(r'\s+', ' ', ' '.join(para)).strip()[:cap]

def _lede(body, cap=460):
    lines = body.replace('\r', '').split('\n')
    # prefer a thesis / bottom-line / executive-summary section
    for i, l in enumerate(lines):
        if re.match(r'^#{1,4}\s+', l) and re.search(r'thesis|bottom line|executive|summary|the read|tl;?dr|takeaway', l, re.I):
            for j in range(i + 1, len(lines)):
                if lines[j].strip() and not lines[j].lstrip().startswith('#'):
                    return _collect_para(lines, j, cap)
    # else first plain prose paragraph (skip heading, metadata, quote, list, table)
    META = re.compile(r'^\**\s*(domain|harvester|prepared|author|date|generated|status|longlist|mandate|owner|for|source\s+signals?|version|tags?|kicker)\b\s*[:`]', re.I)
    for j, l in enumerate(lines):
        t = l.strip()
        if not t or t[0] in '#>|-*' or t.startswith('**') or META.search(t):
            continue
        return _collect_para(lines, j, cap)
    return ""

def read_reports(repdir):
    out = []
    if not repdir or not os.path.isdir(repdir):
        return out
    for fp in sorted(glob.glob(os.path.join(repdir, "*.md"))):
        try:
            body = open(fp, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        base = os.path.basename(fp)
        dm = re.search(r'(\d{4}-\d{2}(?:-\d{2})?)', base)
        date = dm.group(1) if dm else ""
        hm = re.search(r'(?m)^#\s+(.+)$', body)
        title = hm.group(1).strip() if hm else re.sub(r'[-_]\d{4}.*$', '', re.sub(r'\.md$', '', base)).replace('-', ' ').strip()
        out.append({"title": title, "date": date, "lede": _lede(body), "body": body})
    out.sort(key=lambda r: r["date"], reverse=True)
    return out

# ── authored market-value block (from the intel-state manifest) ──────────
def read_value(manifest_path):
    if not manifest_path or not os.path.exists(manifest_path):
        return None
    t = open(manifest_path, encoding="utf-8", errors="ignore").read()
    m = re.search(r'(?ms)^value:\s*\n((?:[ \t]+.*\n?)+)', t)
    if not m:
        return None
    b = m.group(1)
    def g(k):
        mm = re.search(r'(?m)^[ \t]+' + k + r':[ \t]*(.+)$', b)
        return _clean(mm.group(1)) if mm else ""
    return {"value_score": g("value_score"), "market": g("market"),
            "revenue_target": g("revenue_target"), "revenue_target_cad": g("revenue_target_cad"),
            "unit_economics": g("unit_economics"), "horizon": g("horizon"), "notes": g("notes")}

# ── entity id -> name (for the signal network diagram) ───────────────────
def read_entity_names(edir):
    out = {}
    if not edir or not os.path.isdir(edir):
        return out
    for fp in glob.glob(os.path.join(edir, "*.yaml")):
        try:
            t = open(fp, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        i = re.search(r'(?m)^id:\s*(\S+)', t)
        n = re.search(r'(?m)^name:\s*(.+)$', t)
        if i and n:
            out[i.group(1)] = _clean(n.group(1))
    return out

# ── project-state snapshot ───────────────────────────────────────────────
def _clean(v):
    v = re.sub(r'\s+#.*$', '', v.strip())          # drop inline YAML comment
    return v.strip().strip('"').strip("'")

def _ys(txt, key):
    m = re.search(r'(?m)^' + key + r':[ \t]*(.+)$', txt)
    return _clean(m.group(1)) if m else ""

def _ynest(txt, parent, key):
    m = re.search(r'(?ms)^' + parent + r':\s*\n((?:[ \t]+.*\n?)+)', txt)
    block = m.group(1) if m else ""
    mm = re.search(r'(?m)^[ \t]+' + key + r':[ \t]*(.+)$', block)
    return _clean(mm.group(1)) if mm else ""

def read_project_state(psdir):
    if not psdir or not os.path.isdir(psdir):
        return None
    out = {"milestones": [], "risks": []}
    sj = os.path.join(psdir, "state.json")
    if os.path.exists(sj):
        try:
            st = json.load(open(sj, encoding="utf-8"))
            out["phase"] = st.get("current_phase", "")
            out["health"] = st.get("health", {})
            out["pointers"] = st.get("pointers", {})
        except Exception:
            pass
    mf = os.path.join(psdir, "manifest.yaml")
    if os.path.exists(mf):
        mt = open(mf, encoding="utf-8", errors="ignore").read()
        out["name"] = _ynest(mt, "project", "name") or _ynest(mt, "project", "title")
        out["budget"] = (_ynest(mt, "budget", "total_project_cad") or _ynest(mt, "budget", "total_cad")
                         or _ynest(mt, "budget", "total") or _ynest(mt, "budget", "amount_cad")
                         or _ynest(mt, "budget", "amount"))
    for fp in sorted(glob.glob(os.path.join(psdir, "milestones", "*.yaml"))):
        t = open(fp, encoding="utf-8", errors="ignore").read()
        out["milestones"].append({"id": _ys(t, "id"), "title": _ys(t, "title"),
                                  "pct": _ys(t, "percent_complete"), "status": _ys(t, "status"),
                                  "start": _ys(t, "planned_start"), "end": _ys(t, "planned_end"),
                                  "budget": _ys(t, "budget_allocation_cad")})
    for fp in sorted(glob.glob(os.path.join(psdir, "risks", "*.yaml"))):
        t = open(fp, encoding="utf-8", errors="ignore").read()
        out["risks"].append({"id": _ys(t, "id"), "title": _ys(t, "title"),
                             "category": _ys(t, "category"), "score": _ys(t, "score"),
                             "prob": _ys(t, "probability"), "impact": _ys(t, "impact"),
                             "status": _ys(t, "status")})
    return out

def build_portfolio(bundle, sigdirs, branding=None):
    branding = branding or {}
    projects, allsig, briefs = [], [], []
    for b in bundle:
        rep = b["report"]
        meta = rep.get("meta", {})
        dom = meta.get("domain")
        name = b["label"].split("·")[0].strip()
        goals = rep.get("gtm", {}).get("goals", [])
        groups = rep.get("actors", {}).get("groups", [])
        projects.append({
            "slug": dom, "label": b["label"], "name": name,
            "title": meta.get("title", b["label"]),
            "capline": meta.get("capline", ""), "kpis": meta.get("kpis", []),
            "topGoal": (goals[0] if goals else None), "goalsCount": len(goals),
            "actorCount": sum(len(g.get("cards", [])) for g in groups),
            "byType": [{"t": g.get("title", ""), "n": len(g.get("cards", []))} for g in groups],
            "valueChain": rep.get("valueChain", {}),
            "hasProject": bool(rep.get("project")),
            "cost": (rep.get("project") or {}).get("budget", ""),
            "value": rep.get("value"),
            "milestones": (rep.get("project") or {}).get("milestones", []),
        })
        allsig += rep.get("intel_signals", [])
        for r in rep.get("intel_reports", []):
            briefs.append({"project": dom, "projectName": name, "title": r["title"], "date": r["date"]})
    # full signal set for the timeline map (oldest→newest); dated signals only
    feed = sorted([s for s in allsig if s["date"]], key=lambda s: s["date"])
    kpis = [
        {"l": "GTM motions", "v": str(len(projects)), "s": "active project reports"},
        {"l": "Tracked actors", "v": str(sum(p["actorCount"] for p in projects)), "s": "across the portfolio"},
        {"l": "GTM goals", "v": str(sum(p["goalsCount"] for p in projects)), "s": "in play"},
        {"l": "Signals logged", "v": str(len(allsig)), "s": "across all facilities"},
    ]
    return {
        "schema": "portfolio-1", "kind": "portfolio",
        "meta": {"kicker": branding.get("portfolio_kicker", "Market Intelligence"),
                 "title": branding.get("portfolio_title", "Market Intelligence"),
                 "subtitle": branding.get("portfolio_subtitle", "Every active go-to-market motion at a glance"),
                 "kpis": kpis},
        "projects": projects, "signals": feed,
        "briefs": sorted(briefs, key=lambda x: x["date"], reverse=True),
    }

def label_for(facility, dom, rep, names):
    ver = rep.get("meta", {}).get("version")
    base = names.get(dom) or pretty_name(facility, dom)
    return f"{base}" + (f"  ·  v{ver}" if ver else "")

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--facility", default=os.path.join(here, ".."))
    ap.add_argument("--template", default=os.path.join(here, "_app.template.html"))
    ap.add_argument("--out", default=os.path.join(here, "gtm-reports.html"))
    ap.add_argument("--portfolio", default=os.path.join(here, "portfolio.json"),
                    help="JSON listing external standalone facilities + portfolio branding")
    ap.add_argument("--prefer", default="", help="domain slug to list first (optional)")
    a = ap.parse_args()

    by_dom = discover(a.facility)
    names = {}
    sigdirs, reportdirs, psdirs = {}, {}, {}
    # external standalone facilities override the in-repo domain copy of the same slug
    for slug, info in discover_external(a.portfolio).items():
        if slug in by_dom:
            print(f"  · {slug}: sourced from standalone facility (overrides in-repo domain '{slug}')")
        by_dom[slug] = info["path"]
        names[slug] = info["name"]
        sigdirs[slug] = os.path.join(info["root"], "signals")
        reportdirs[slug] = os.path.join(info["root"], "reports")
        # project-state is a sibling of the intel-state facility root
        proj_dir = os.path.dirname(info["root"])
        for cand in ("project-state", ".project-state"):
            d = os.path.join(proj_dir, cand)
            if os.path.isdir(d):
                psdirs[slug] = d
                print(f"  · {slug}: project-state found at {os.path.relpath(d, proj_dir)}/")
                break
    # dirs for any non-migrated in-repo domain
    for slug in by_dom:
        sigdirs.setdefault(slug, os.path.join(a.facility, "domains", slug, "signals"))
        reportdirs.setdefault(slug, os.path.join(a.facility, "domains", slug, "reports"))
    # explicit overrides for half-migrated facilities (signals/reports/project-state elsewhere than report.json)
    if os.path.exists(a.portfolio):
        ocfg = json.load(open(a.portfolio, encoding="utf-8"))
        for slug, sd in ocfg.get("signal_overrides", {}).items():
            sigdirs[slug] = sd
        for slug, rd in ocfg.get("report_overrides", {}).items():
            reportdirs[slug] = rd
        for slug, pd in ocfg.get("project_state_overrides", {}).items():
            if os.path.isdir(pd):
                psdirs[slug] = pd
    # entities + facility manifest live as siblings of reports in every facility
    entitydirs = {slug: os.path.join(os.path.dirname(rd), "entities") for slug, rd in reportdirs.items()}
    manifestpaths = {slug: os.path.join(os.path.dirname(rd), "manifest.yaml") for slug, rd in reportdirs.items()}
    if not by_dom:
        sys.exit("No *.report.json found under domains/*/reports/data/ or external facilities")

    bundle = []
    for dom, p in by_dom.items():
        try:
            rep = json.load(open(p, encoding="utf-8"))
        except Exception as ex:
            print("skip", p, ex); continue
        rep.setdefault("meta", {})["domain"] = dom
        lbl = label_for(a.facility, dom, rep, names)
        rep["intel_signals"] = parse_signals(sigdirs.get(dom), lbl, dom)
        rep["intel_reports"] = read_reports(reportdirs.get(dom))
        rep["entity_names"] = read_entity_names(entitydirs.get(dom))
        val = read_value(manifestpaths.get(dom))
        if val:
            rep["value"] = val
        ps = read_project_state(psdirs.get(dom))
        if ps:
            rep["project"] = ps
        bundle.append({"label": lbl, "report": rep, "_dom": dom})

    # order: preferred domain first, then alpha
    bundle.sort(key=lambda b: (b["_dom"] != a.prefer, b["label"].lower()))
    for b in bundle: b.pop("_dom", None)

    # synthesize the portfolio cover and make it the default (index 0)
    branding = json.load(open(a.portfolio, encoding="utf-8")) if os.path.exists(a.portfolio) else {}
    portfolio = {"label": "▦  Portfolio Overview", "report": build_portfolio(bundle, sigdirs, branding)}
    bundle.insert(0, portfolio)

    tpl = open(a.template, encoding="utf-8").read()
    payload = json.dumps(bundle, ensure_ascii=False)
    html = tpl.replace("__BUNDLE__", payload)
    open(a.out, "w", encoding="utf-8").write(html)
    print(f"wrote {a.out}  ·  {len(bundle)} entries bundled:")
    for b in bundle:
        rep = b["report"]
        if rep.get("kind") == "portfolio":
            print(f"   - {b['label']}  ({len(rep.get('projects',[]))} projects, {len(rep.get('signals',[]))} signals in feed)")
        else:
            n = sum(len(g.get("cards",[])) for g in rep.get("actors",{}).get("groups",[]))
            print(f"   - {b['label']}  ({n} actors)")

if __name__ == "__main__":
    main()
