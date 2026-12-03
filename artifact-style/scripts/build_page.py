#!/usr/bin/env python3
"""Build a standard-format, tagged page from a JSON data file.

Usage: build_page.py data.json out.html [--template assets/template.html]

The page and its counts are generated from the data, so a statement cannot lose its tag
and a count cannot be mistyped. Text fields may contain <code>, <b> and <a> markup.
Checks (the build fails if any is broken):
  VERIFIED  needs `source` (what was read or run) and `checked_on` (a date)
  ASSUMED   needs `settle` (the check that would settle it)
  UNKNOWN   needs `settle` (what or who can answer)
  DECISION  needs `owner` and `decided_on`
"""
import argparse, html, json, pathlib, re, sys

TAGS = ("VERIFIED", "ASSUMED", "UNKNOWN", "DECISION")
CLS = {"VERIFIED": "v", "ASSUMED": "a", "UNKNOWN": "u", "DECISION": "d"}

EXTRA = """
.hero .meters{display:grid;gap:12px}
.hero .meters .m{display:grid;grid-template-columns:90px minmax(0,1fr) 28px;gap:10px;align-items:center;font-size:14px;font-weight:600}
.hero .meters .bar{height:12px;border-radius:99px;background:var(--accent-soft);overflow:hidden}
.hero .meters .bar i{display:block;height:100%;border-radius:99px}
.hero .meters .m.v i{background:var(--good)}.hero .meters .m.a i{background:var(--warn)}.hero .meters .m.u i{background:var(--bad)}
.hero .meters b{text-align:right;font-variant-numeric:tabular-nums}
.hero .decided{margin-top:10px;font-size:13.5px;color:var(--muted)}
.path.p3{grid-template-columns:repeat(3,minmax(0,1fr));row-gap:26px}
.path.p3>div:nth-child(3n)::before{display:none}
.mini{display:flex;flex-wrap:wrap;gap:4px;margin-top:8px}
.chip{font-size:11.5px;font-weight:650;padding:2px 8px;border-radius:99px;white-space:nowrap}
.chip.v{background:var(--good-soft);color:var(--good)}.chip.a{background:var(--warn-soft);color:var(--warn)}
.chip.u{background:var(--bad-soft);color:var(--bad)}.chip.d{background:var(--accent-soft);color:var(--accent)}
.tag.d{background:var(--accent-soft);color:var(--accent)}
.stmts{list-style:none;margin:18px 0 0;padding:0;display:grid;gap:12px}
.stmt{display:grid;grid-template-columns:96px minmax(0,1fr);gap:12px;align-items:start;padding-top:12px;border-top:1px solid var(--line)}
.stmt:first-child{border-top:0;padding-top:0}
.stmt p{margin:0;font-size:16px;max-width:none;color:var(--fg)}
.settle{display:block;margin-top:4px;font-size:14px;color:var(--muted)}
.quote{margin:16px 0 0;padding:14px 16px;border-radius:12px;background:var(--accent-soft);max-width:66ch}
.quote q{font-size:17px;font-weight:550}
.quote small{display:block;margin-top:6px;color:var(--muted);font-size:13.5px}
details.src ul{margin:6px 0 0;padding-left:20px;font-size:13.5px;color:var(--muted)}
.checklist{margin:8px 0 0;padding-left:22px;display:grid;gap:4px}
@media (max-width:760px){.path.p3{grid-template-columns:minmax(0,1fr)}.stmt{grid-template-columns:minmax(0,1fr);gap:6px}.hero .meters .m{grid-template-columns:80px minmax(0,1fr) 24px}}
"""


def validate(data):
    problems = []
    for st in iter_statements(data):
        where = f'{st.get("_where","?")}: "{re.sub("<[^>]+>", "", st.get("text",""))[:60]}"'
        tag = st.get("tag")
        if tag not in TAGS:
            problems.append(f"{where} has tag {tag!r}; use one of {TAGS}")
            continue
        if not st.get("text"):
            problems.append(f"{where} has no text")
        if tag == "VERIFIED" and not (st.get("source") and st.get("checked_on")):
            problems.append(f"{where} is VERIFIED but lacks source or checked_on")
        if tag in ("ASSUMED", "UNKNOWN") and not st.get("settle"):
            problems.append(f"{where} is {tag} but lacks settle")
        if tag == "DECISION" and not (st.get("owner") and st.get("decided_on")):
            problems.append(f"{where} is a DECISION but lacks owner or decided_on")
    if problems:
        sys.exit("Cannot build; fix these statements:\n  - " + "\n  - ".join(problems))


def iter_statements(data):
    for step in data.get("steps", []):
        for st in step.get("statements", []):
            st["_where"] = f'step {step.get("n")}'
            yield st


def counts_of(statements):
    c = {t: 0 for t in TAGS}
    for st in statements:
        c[st["tag"]] += 1
    return c


def chips(c):
    return "".join(
        f'<span class="chip {CLS[t]}">{c[t]} {t.lower()}</span>' for t in TAGS if c[t]
    )


def render_statement(st):
    t = st["tag"]
    if t == "VERIFIED":
        extra = ""
    elif t == "DECISION":
        extra = f'<span class="settle">Decided by {html.escape(st["owner"])}, {html.escape(st["decided_on"])}</span>'
    else:
        extra = f'<span class="settle"><b>To settle:</b> {st["settle"]}</span>'
    return (f'<li class="stmt"><span class="tag {CLS[t]}">{t}</span>'
            f'<p>{st["text"]}{extra}</p></li>')


def build(data, template_path):
    validate(data)
    tpl = pathlib.Path(template_path).read_text()
    css = re.search(r"<style>(.*?)</style>", tpl, re.S).group(1)
    fontlink = re.search(r'(<link rel="stylesheet"[^>]+>)', tpl).group(1)

    steps = data.get("steps", [])
    for s in steps:
        s["c"] = counts_of(s.get("statements", []))
    total = counts_of([st for s in steps for st in s.get("statements", [])])
    n_tagged = sum(total.values()) or 1
    pct = lambda k: round(100 * total[k] / n_tagged)

    nav = []
    out_sections = []
    open_rows = []
    for sec in data.get("sections", []):
        kind, sid = sec["type"], sec.get("id", sec["type"])
        if kind == "quote":
            nav.append((sid, sec.get("nav", sec.get("eyebrow", "Overview"))))
            link = f' &middot; <a href="{sec["link"]}" target="_blank" rel="noopener">{html.escape(sec.get("link_label","Source"))}</a>' if sec.get("link") else ""
            tiles = "".join(
                f'<div class="tile"><span class="pill {t.get("pill_class","info")}">{html.escape(t["pill"])}</span><h3>{t["title"]}</h3><p>{t["text"]}</p></div>'
                for t in sec.get("tiles", []))
            row = f'<div class="row c2">{tiles}</div>' if tiles else ""
            out_sections.append(f'''<section class="panel" id="{sid}">
    <div class="eyebrow">{html.escape(sec["eyebrow"])}</div>
    <h2>{sec["heading"]}</h2>
    <p>{sec.get("text","")}</p>
    <div class="quote"><q>{sec["quote"]}</q><small>{html.escape(sec["by"])}{link}</small></div>
    {row}
  </section>''')
        elif kind == "path":
            nav.append((sid, sec.get("nav", "The path")))
            cls = "path p3" if len(steps) > 4 else "path"
            items = "".join(
                f'<div><div class="dot">{s["n"]}</div><h3>{html.escape(s["short"])}</h3><p>{s.get("path_line", re.sub("<[^>]+>", "", s["plain"]).split(". ")[0].rstrip(".") + ".")}</p><div class="mini">{chips(s["c"])}</div></div>'
                for s in steps)
            out_sections.append(f'''<section class="panel" id="{sid}">
    <div class="eyebrow">{html.escape(sec.get("eyebrow","The path"))}</div>
    <h2>{sec["heading"]}</h2>
    <p>{sec.get("text","")}</p>
    <div class="{cls}">{items}</div>
  </section>''')
        elif kind == "steps":
            for s in steps:
                nav.append((f's{s["n"]}', f'{s["n"]} {s["short"]}'))
                rows, srcs = [], []
                for st in s.get("statements", []):
                    rows.append(render_statement(st))
                    if st["tag"] == "VERIFIED":
                        label = html.escape(st["source"])
                        if st.get("url"):
                            label = f'<a href="{st["url"]}" target="_blank" rel="noopener">{label}</a>'
                        srcs.append(f'<li>{label} &middot; checked {html.escape(st["checked_on"])}</li>')
                    elif st["tag"] in ("ASSUMED", "UNKNOWN"):
                        open_rows.append((st["tag"], s["n"], s["short"], st["text"], st["settle"]))
                note = f'<div class="callout blue"><p>{s["note"]}</p></div>' if s.get("note") else ""
                src = f'<details class="src"><summary>Source</summary><ul>{"".join(srcs)}</ul></details>' if srcs else ""
                out_sections.append(f'''<section class="panel" id="s{s["n"]}">
    <div class="eyebrow">Step {s["n"]} of {len(steps)}</div>
    <h2>{s["title"]}</h2>
    <p>{s["plain"]}</p>
    <ul class="stmts">{"".join(rows)}</ul>{note}{src}
  </section>''')
        elif kind == "open":
            nav.append((sid, "Still open"))
            order = {"UNKNOWN": 0, "ASSUMED": 1}
            open_rows.sort(key=lambda r: (order[r[0]], r[1]))
            body = "".join(
                f'<tr><td><span class="tag {CLS[t]}">{t}</span></td><td>{n} &middot; {html.escape(sh)}</td><td>{txt}</td><td>{ex}</td></tr>'
                for t, n, sh, txt, ex in open_rows)
            if open_rows:
                out_sections.append(f'''<section class="panel" id="{sid}">
    <div class="eyebrow">Still open</div>
    <h2>{len(open_rows)} {"thing is" if len(open_rows)==1 else "things are"} not settled yet</h2>
    <div class="tblwrap"><table>
      <tr><th>Tag</th><th>Step</th><th>What is open</th><th>To settle</th></tr>{body}
    </table></div>
  </section>''')
                nav[-1] = (sid, "Still open")
            else:
                nav.pop()
        elif kind == "links":
            nav.append((sid, "Links"))
            tiles = "".join(
                f'<div class="tile"><span class="pill {i.get("pill_class","info")}">{html.escape(i["pill"])}</span><h3><a href="{i["url"]}" target="_blank" rel="noopener">{html.escape(i["name"])}</a></h3><p>{i["text"]}</p></div>'
                for i in sec["items"])
            out_sections.append(f'''<section class="panel" id="{sid}">
    <div class="eyebrow">Links</div>
    <h2>{sec["heading"]}</h2>
    <p>{sec.get("text","")}</p>
    <div class="row c3">{tiles}</div>
  </section>''')
        elif kind == "next":
            tag = "ol" if sec.get("numbered") else "ul"
            cls = ' class="checklist"' if sec.get("numbered") else ""
            li = "".join(f"<li>{i}</li>" for i in sec["items"])
            out_sections.append(f'<section class="next" id="{sid}"><h3>{html.escape(sec["title"])}</h3><{tag}{cls}>{li}</{tag}></section>')
        else:
            sys.exit(f"Unknown section type: {kind}")

    navhtml = "".join(f'<a href="#{i}">{html.escape(l)}</a>' for i, l in nav)
    decided = f'<p class="decided">{total["DECISION"]} decision{"s" if total["DECISION"]!=1 else ""} recorded.</p>' if total["DECISION"] else ""
    n_all = sum(total.values())
    return f'''<title>{html.escape(data["title"])}</title>
{fontlink}
<style>{css}{EXTRA}</style>
<main>
  <header class="hero">
    <div>
      <div class="eyebrow">{html.escape(data["eyebrow"])}</div>
      <h1>{html.escape(data["title"])}</h1>
      <p>{data["subtitle"]}</p>
      <span class="scope">{html.escape(data["scope"])}</span>
    </div>
    <div class="mock" role="img" aria-label="Statements on this page: {total["VERIFIED"]} verified, {total["ASSUMED"]} assumed, {total["UNKNOWN"]} unknown">
      <h3 style="margin-bottom:12px">Where we stand</h3>
      <div class="meters">
        <div class="m v"><span>Verified</span><span class="bar"><i style="width:{pct("VERIFIED")}%"></i></span><b>{total["VERIFIED"]}</b></div>
        <div class="m a"><span>Assumed</span><span class="bar"><i style="width:{pct("ASSUMED")}%"></i></span><b>{total["ASSUMED"]}</b></div>
        <div class="m u"><span>Unknown</span><span class="bar"><i style="width:{pct("UNKNOWN")}%"></i></span><b>{total["UNKNOWN"]}</b></div>
      </div>
      {decided}
      <p class="cap" style="margin-top:12px">{n_all} statements. Verified means checked in a system, a repo, a message or the documentation; the source is named.</p>
    </div>
  </header>
  <nav class="chips" aria-label="Sections">{navhtml}</nav>
  {"".join(out_sections)}
</main>
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data")
    ap.add_argument("out")
    here = pathlib.Path(__file__).resolve().parent
    default_tpl = next((c for c in (here / "template.html", here.parent / "assets" / "template.html") if c.exists()), here / "template.html")
    ap.add_argument("--template", default=str(default_tpl))
    a = ap.parse_args()
    data = json.loads(pathlib.Path(a.data).read_text())
    page = build(data, a.template)
    pathlib.Path(a.out).write_text(page)
    c = counts_of([st for s in data.get("steps", []) for st in s.get("statements", [])])
    print(f"wrote {a.out}: {c}")


if __name__ == "__main__":
    main()
