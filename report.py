"""Present validated counts, UTC instants and CSV positions without aliases."""

import base64
import hashlib
from html import escape

LABEL = {
    "expired": "Expired",
    "due": "Renew now",
    "upcoming": "Next 7 days",
    "later": "Later",
}

STYLE = """
:root {color-scheme:light;background:#f6f7f4;color:#132f36;font:16px/1.5 system-ui,sans-serif}
body {max-width:980px;margin:3rem auto;padding:0 4%}
header {background:#12323c;color:white;border-radius:16px;padding:1.5rem 2rem}
header p {color:#b6e6dc;margin:0}
h1 {font-size:clamp(1.8rem,5vw,2.8rem);letter-spacing:-.045em;line-height:1.1;margin:.35rem 0 1rem}
h2 {font-size:1.35rem;letter-spacing:-.02em}
dl {display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:12px}
dl div,.list {border-radius:12px;background:white;border:1px solid #d1dfdc}
dl div {padding:1rem;border-top:4px solid currentColor}
dt {font-weight:650}
dd {margin:0;font-size:2rem;font-weight:bold}
.expired,.missing {color:#a12c27}
.due {color:#88470d}
.upcoming {color:#2b557c}
.later {color:#096252}
.list {overflow:auto}
table {border-collapse:collapse;width:100%;text-align:left;white-space:nowrap;font-variant-numeric:tabular-nums}
td,th {padding:.9rem 1rem;border-bottom:1px solid #dce4df}
thead {background:#e8efec}
td:first-child,td:last-child {font-weight:650}
details {margin:1.5rem 0}
summary {cursor:pointer;font-weight:bold}
footer {font-size:.9rem;color:#415c60}
@media print {body{margin:0}header,header p{color:#132f36}td,th{padding:.35rem;font-size:.8rem}.list{overflow:visible}}
""".strip()


def text_report(result: dict) -> str:
    lines = [
        f"Renewal plan at {result['as_of']}",
        " | ".join(f"{LABEL[k]} {n}" for k, n in result["counts"].items()),
        f"Missing owner {result['unassigned']}",
        "Record  State     Renew at UTC          Expires UTC           Owner",
    ]
    for item in result["items"]:
        owner = "assigned" if item["owner_assigned"] else "missing"
        lines.append(
            f"{item['record']:>6}  {item['state']:<8}  {item['renew_at']}  "
            f"{item['expires_at']}  {owner}"
        )
    return "\n".join(lines)


def html_report(result: dict) -> str:
    digest = base64.b64encode(hashlib.sha256(STYLE.encode()).digest()).decode("ascii")
    stats = "".join(
        f'<div class="{key}"><dt>{LABEL[key]}</dt><dd>{count}</dd></div>'
        for key, count in result["counts"].items()
    )
    rows = []
    for item in result["items"]:
        key = item["state"]
        owner = (
            "Assigned"
            if item["owner_assigned"]
            else '<span class="missing">Missing</span>'
        )
        rows.append(
            f'<tr><td class="{key}">{LABEL[key]}</td><th scope="row">{item["record"]}</th>'
            f"<td>{escape(item['renew_at'])}</td><td>{escape(item['expires_at'])}</td>"
            f"<td>{owner}</td></tr>"
        )
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'sha256-{digest}'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Certificate renewal plan</title><style>{STYLE}</style></head>
<body><header><p>INVENTORY REVIEW</p><h1>Certificate renewal plan</h1>
<p>Snapshot at {escape(result["as_of"])} &middot; All times UTC</p></header>
<main><dl>{stats}</dl>
<h2>Review by expiry date</h2>
<p><strong>Missing owner &middot; {result["unassigned"]}</strong> across all groups. Match record numbers to your local CSV. The header is record 1.</p>
<div class="list" role="region" aria-label="Renewal schedule" tabindex="0">
<table><thead><tr><th>Stage</th><th>Record</th><th>Renew from</th><th>Expires</th><th>Owner</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>
<details open><summary>How to read this plan</summary>
<p>Check expired entries first. For entries in the renewal window, confirm an owner and a replacement date.
Next 7 days means the renewal window opens within a week. Confirm actual deployment separately.</p></details>
</main><footer>Offline planning estimate based on supplied dates. No certificates were read or changed.</footer>
</body></html>"""
