"""Standalone, escaped reports with no external assets."""
from html import escape

STYLE = """
*{box-sizing:border-box}
body{margin:0;background:#f4f6f9;color:#182840;font:16px/1.6 system-ui,sans-serif}
main{max-width:940px;margin:auto;padding:44px 5%}
header{display:flex;align-items:center;gap:12px;font-weight:700}
svg{background:#154747;border-radius:10px;padding:7px}
h1{font-size:clamp(32px,5vw,48px);letter-spacing:-.045em;line-height:1.15;margin:36px 0 8px}
p,small{color:#53647a;margin:0}
aside{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:28px 0}
aside div,section{background:white;border:1px solid #dce2e9;border-radius:14px}
aside div{padding:16px 20px;font-size:14px}
strong{display:block;font-size:32px;line-height:1.25}
.ok{color:#08634c;background:#e0f6ec}.warn{color:#894100;background:#fff1d4}
.error{color:#a42132;background:#ffe7e9}
section{margin:14px 0;overflow:hidden}
h2{font-size:16px;margin:0;padding:18px 20px;display:flex;justify-content:space-between;align-items:center;gap:12px;overflow-wrap:anywhere}
span{font-size:13px;white-space:nowrap;padding:4px 12px;border-radius:20px}
article{border-top:1px solid #e6eaf0;padding:16px 20px;display:grid;grid-template-columns:82px 1fr;overflow-wrap:anywhere}
b{font-size:14px;color:#53647a}
footer{margin:28px 0}
@media(max-width:580px){aside{grid-template-columns:1fr 1fr}article{display:block}h2{align-items:start;flex-wrap:wrap}}
@media print{body{background:white}main{padding:0}article{break-inside:avoid}}
"""


def advice(message):
    for prefix, tip in (
        ("empty", "Remove this cell or add content."),
        ("execution", "Check the order in which the cells were run."),
        ("outputs", "Trim long results or clear saved output before sharing."),
        ("module", "Check the notebook kernel and the current Python environment."),
        ("possibly", "Check for indirect use before removing this import."),
        ("unexecuted", "Check whether this cell was skipped or its output cleared."),
        ("imports", "Inspect the syntax or notebook magic manually."),
    ):
        if message.startswith(prefix):
            return tip
    return ""


def render(results):
    counts = [len(results), sum(not issues and not error for _, issues, error in results),
              sum(len(issues) for _, issues, _ in results), sum(bool(e) for _, _, e in results)]
    stats = "".join(f"<div><strong>{n}</strong>{label}</div>"
                    for n, label in zip(counts, ["Inputs", "Passed", "Findings", "Errors"]))
    sections = []
    for path, issues, error in results:
        kind, label = ("error", "Error") if error else ("warn", "Review") if issues else ("ok", "Passed")
        rows = []
        if error:
            rows.append(f"<article><b>Error</b><div>{escape(error)}</div></article>")
        for issue in issues:
            cell, _, message = issue.partition(": ")
            rows.append(f"<article><b>{escape(cell.capitalize())}</b><div>{escape(message)}"
                        f"<p>{advice(message)}</p></div></article>")
        sections.append(f'<section><h2>{escape(str(path))}<span class="{kind}">{label}</span></h2>'
                        + "".join(rows) + "</section>")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Notebook Check | Review</title><style>{STYLE}</style></head>
<body><main><header><svg viewBox="0 0 24 24" width="40" height="40" aria-hidden="true">
<path d="M5 3h15v18H5zM2 8h6M2 16h6M10 12l3 3 5-6" fill="none" stroke="#9cf3cc" stroke-width="2"/>
</svg>Notebook Check</header><h1>Notebook review</h1>
<p>Static checks on saved files. No notebook code was executed.</p>
<aside>{stats}</aside>{''.join(sections)}
<footer><small>Cell numbers include Markdown. Import availability reflects the Python environment used for this scan.</small></footer>
</main></body></html>"""
