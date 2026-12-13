"""Build the doc and the website from plan/plan.yaml. Run: uv run python scripts/build.py"""

import ast
import json
import os
import re
import shutil
import subprocess
import tempfile
from html import escape
from pathlib import Path

import markdown
import yaml
from highlight import plain_lines, python_lines

ROOT = Path(__file__).parent.parent
SITE = ROOT / "site"
DOC = ROOT / "docs" / "PLAN.md"
CHROME = [
    os.getenv("CHROME", ""),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "chromium",
]


def load():
    plan = yaml.safe_load((ROOT / "plan/plan.yaml").read_text(encoding="utf-8"))
    links = json.loads((ROOT / "plan/links.json").read_text(encoding="utf-8"))
    for _, day in all_days(plan):
        for item in day["resources"]:
            result = links.get(item["url"], {})
            if not result.get("verified"):
                raise SystemExit(f"Not verified, run scripts/check_links.py: {item['url']}")
            item["checked"] = result["checked"]
    return plan


def all_days(plan):
    return [(week, day) for week in plan["weeks"] for day in week["days"]]


def all_files(plan):
    return [file for _, day in all_days(plan) for file in day["files"]] + plan["shared_files"]


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def day_name(day) -> str:
    return f"Day {day['days']}"


def symbol_lines(path: Path) -> dict[str, tuple[int, int]]:
    """Map each top-level function, class and constant to its first and last line."""
    found = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            first = min([node.lineno, *(item.lineno for item in node.decorator_list)])
            found[node.name] = (first, node.end_lineno)
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            found[node.targets[0].id] = (node.lineno, node.end_lineno)
    return found


# ---------- the doc ----------


def doc_markdown(plan) -> str:
    out = [f"# {plan['title']}", f"**{plan['tagline']}.** {plan['intro']}", "## Before Day 1"]
    out.append("\n".join(f"- {item}" for item in plan["setup"]["needs"]))
    out.append(f"```bash\n{plan['setup']['commands'].strip()}\n```")
    out.append("\n".join(f"- {item}" for item in plan["setup"]["notes"]))
    for week in plan["weeks"]:
        out += [f"## Week {week['number']} — {week['name']}", week["summary"]]
        for day in week["days"]:
            out += [f"### {day_name(day)}: {day['topic']}", f"**Goal:** {day['goal']}"]
            out.append("**Learn**\n\n" + "\n".join(f"- {item}" for item in day["learn"]))
            items = []
            for item in day["resources"]:
                line = f"- [{item['kind']}] [{item['title']}]({item['url']}), {item['source']}."
                line += f" {item['why']}"
                items.append(line + (f" *{item['note']}*" if item.get("note") else ""))
            out.append("**Resources**\n\n" + "\n".join(items))
            paths = ", ".join(f"`{file['path']}`" for file in day["files"])
            out.append(f"**Build:** {day['build']}\n\nCode: {paths}")
            out.append(f"```bash\n{day['run'].strip()}\n```")
            if day.get("note"):
                out.append(f"> {day['note']}")
            out.append(f"**Done when:** ☐ {day['done_when']}")
    out += [
        "## Old names to avoid",
        "| Old tutorials use | Use this now | Why |\n|---|---|---|",
    ]
    out[-1] += "".join(f"\n| {r['old']} | {r['new']} | {r['why']} |" for r in plan["avoid"])
    out += ["## Every link, checked", "| Day | Type | Link | Status |\n|---|---|---|---|"]
    for _, day in all_days(plan):
        for item in day["resources"]:
            out[-1] += (
                f"\n| {day['days']} | {item['kind']} | [{item['title']}]({item['url']})"
                f" | verified {item['checked']} |"
            )
    return "\n\n".join(out) + "\n"


PRINT_STYLE = """
@page { size: A4; margin: 17mm 16mm }
body { font: 10.5pt/1.5 Inter, 'Helvetica Neue', Arial, sans-serif; color: #1c1e2b }
h1 { font-size: 25pt; letter-spacing: -.02em; line-height: 1.15; margin: 0 0 12px }
h2 { font-size: 16pt; margin: 26px 0 8px; padding-top: 12px; border-top: 3px solid #7c5cf0 }
h3 { font-size: 12.5pt; line-height: 1.35; margin: 22px 0 6px }
h2, h3, p:has(+ ul), p:has(+ pre) { break-after: avoid }
li, pre, tr, blockquote { break-inside: avoid }
ul { margin: 4px 0 10px; padding-left: 18px }
a { color: #4a35c4; text-decoration: none }
code { font: 9pt Menlo, Consolas, monospace }
pre { background: #f3f2fa; padding: 10px 12px; border-radius: 6px; white-space: pre-wrap }
blockquote { margin: 10px 0; padding: 2px 12px; border-left: 3px solid #c9bff5; color: #444 }
table { border-collapse: collapse; width: 100%; font-size: 9pt }
th, td { text-align: left; padding: 5px 8px; border-bottom: 1px solid #ddd; vertical-align: top }
td:first-child, td:last-child { white-space: nowrap }
h2#old-names-to-avoid + table td { white-space: normal }
"""


def write_pdf(text: str, target: Path):
    chrome = next((path for path in CHROME if path and shutil.which(path)), None)
    if not chrome:
        print("Chrome not found, so the PDF was not rebuilt.")
        return
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "toc"])
    with tempfile.TemporaryDirectory() as folder:
        page = Path(folder) / "plan.html"
        page.write_text(
            f"<!doctype html><meta charset=utf-8><title>3 Weeks plan</title>"
            f"<style>{PRINT_STYLE}</style>{body}",
            encoding="utf-8",
        )
        subprocess.run(
            [
                chrome,
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--user-data-dir={folder}/profile",
                f"--print-to-pdf={target}",
                page.as_uri(),
            ],
            check=True,
            capture_output=True,
            timeout=90,
        )


# ---------- the website ----------


def text(value: str) -> str:
    return escape(value, quote=False)


def bullets(items, name="") -> str:
    return f'<ul class="{name}">' + "".join(f"<li>{text(i)}</li>" for i in items) + "</ul>"


def code_box(title: str, lines: list[str], anchor="", numbers=False) -> str:
    rows = "".join(f'<span class="line">{line}\n</span>' for line in lines)
    return (
        f'<div class="code{" numbered" if numbers else ""}"'
        + (f' id="{anchor}"' if anchor else "")
        + f'><div class="code-head"><span>{text(title)}</span>'
        f'<button type="button" class="copy">Copy</button></div>'
        f'<pre tabindex="0"><code>{rows}</code></pre></div>'
    )


def file_block(file) -> str:
    path = ROOT / file["path"]
    source = path.read_text(encoding="utf-8")
    anchor = "file-" + slug(file["path"])
    is_python = path.suffix == ".py"
    steps = ""
    if file.get("steps"):
        where = symbol_lines(path)
        for number, step in enumerate(file["steps"], 1):
            first, last = where[step["at"]]
            steps += (
                f'<li><button type="button" class="step" data-file="{anchor}"'
                f' data-first="{first}" data-last="{last}"><span class="step-num">{number}</span>'
                f"<span><code>{step['at']}</code> <em>lines {first}–{last}</em>"
                f"<span>{text(step['say'])}</span></span></button></li>"
            )
        steps = f'<ol class="code-steps">{steps}</ol>'
    lines = python_lines(source) if is_python else plain_lines(source)
    return (
        f'<div class="file"><h4>{file["path"]}</h4><p class="file-about">{text(file["about"])}</p>'
        f"{steps}{code_box(file['path'], lines, anchor, numbers=True)}</div>"
    )


def resource_card(item) -> str:
    note = f'<p class="flag">{text(item["note"])}</p>' if item.get("note") else ""
    return (
        f'<a class="card link res res-{item["kind"].lower()}" href="{escape(item["url"])}"'
        f' target="_blank" rel="noopener"><span class="res-kind">[{item["kind"]}]</span>'
        f"<b>{text(item['title'])}</b><span class='res-source'>{text(item['source'])}</span>"
        f"<p>{text(item['why'])}</p>{note}</a>"
    )


def flow(items) -> str:
    chips = '<i aria-hidden="true">→</i>'.join(f"<span>{text(item)}</span>" for item in items)
    return f'<div class="flow">{chips}</div>'


def section(anchor, number, kicker, heading, body, name="") -> str:
    return (
        f'<section id="{anchor}" class="section {name}"><header class="section-head">'
        f'<div class="section-num" aria-hidden="true">{number}</div><div>'
        f'<div class="kicker">{text(kicker)}</div><h2>{text(heading)}</h2></div></header>'
        f"{body}</section>"
    )


def day_section(week, day) -> str:
    anchor = slug(day_name(day))
    note = f'<div class="callout warn">{text(day["note"])}</div>' if day.get("note") else ""
    body = (
        f'<p class="lead">{text(day["goal"])}</p>{flow(day["flow"])}'
        f"<h3>Learn</h3>{bullets(day['learn'], 'learn')}"
        f'<h3>Resources</h3><div class="cards wide">'
        + "".join(resource_card(item) for item in day["resources"])
        + f'</div><h3>Build</h3><div class="callout"><strong>{text(day["build"])}</strong></div>{note}'
        + "".join(file_block(file) for file in day["files"])
        + f"<h3>Run it</h3>{code_box('terminal', plain_lines(day['run'].strip()))}"
        f'<label class="done-when"><input type="checkbox" data-day="{anchor}"><span>'
        f"<b>Done when</b>{text(day['done_when'])}</span></label>"
    )
    first = re.match(r"\d+", day["days"])[0].zfill(2)
    kicker = f"Week {week['number']} · {day_name(day)}"
    return section(anchor, first, kicker, day["topic"], body, "day")


def week_banner(week) -> str:
    return (
        f'<div class="week-banner" id="week-{week["number"]}"><span class="ps-kind">'
        f"Week {week['number']}</span><h2>{text(week['name'])}</h2>"
        f"<p>{text(week['summary'])}</p></div>"
    )


def start_section(plan) -> str:
    cards = ""
    for week in plan["weeks"]:
        days = "".join(
            f'<li><a href="#{slug(day_name(d))}"><b>{day_name(d)}</b> {text(d["topic"])}</a></li>'
            for d in week["days"]
        )
        cards += (
            f'<div class="card week-card"><a class="week-link" href="#week-{week["number"]}">'
            f'<span class="card-num">WEEK {week["number"]}</span><b>{text(week["name"])}</b></a>'
            f"<p>{text(week['summary'])}</p><ul>{days}</ul></div>"
        )
    body = f'<p class="lead">{text(plan["intro"])}</p><div class="cards weeks">{cards}</div>'
    return section("plan", "00", "The whole plan", plan["tagline"], body)


def setup_section(plan) -> str:
    setup = plan["setup"]
    commands = setup["commands"].strip()
    if plan["repo"]:
        folder = plan["repo"].rstrip("/").rsplit("/", 1)[-1]
        commands = f"git clone {plan['repo']}\ncd {folder}\n{commands}"
    files = "".join(
        f'<li><a href="#file-{slug(file["path"])}"><code>{file["path"]}</code></a>'
        f" {text(file['about'])}</li>"
        for file in all_files(plan)
    )
    body = (
        f'<div class="split"><div class="panel"><h3>You need</h3>{bullets(setup["needs"])}</div>'
        f'<div class="panel warn"><h3>Good to know</h3>{bullets(setup["notes"])}</div></div>'
        f"<h3>Set it up once</h3>{code_box('terminal', plain_lines(commands))}"
        f'<h3>Every file, one place</h3><ul class="file-list">{files}</ul>'
        + "".join(file_block(file) for file in plan["shared_files"])
    )
    return section("setup", "✦", "Before Day 1", "Set up the project", body)


def links_section(plan) -> str:
    rows = "".join(
        f"<tr><td>{day['days']}</td><td>{item['kind']}</td>"
        f'<td><a href="{escape(item["url"])}" target="_blank" rel="noopener">'
        f"{text(item['title'])}</a><span>{text(item['source'])}</span></td>"
        f'<td class="ok">✓ verified<span>{item["checked"]}</span></td></tr>'
        for _, day in all_days(plan)
        for item in day["resources"]
    )
    old = "".join(
        f"<tr><td>{text(r['old'])}</td><td>{text(r['new'])}</td><td>{text(r['why'])}</td></tr>"
        for r in plan["avoid"]
    )
    body = (
        '<p class="lead">Every link was opened before it was added. All of them are free.</p>'
        '<div class="table-wrap"><table><thead><tr><th>Day</th><th>Type</th><th>Link</th>'
        f"<th>Status</th></tr></thead><tbody>{rows}</tbody></table></div>"
        "<h3>Old names to avoid</h3><p>Many tutorials still use these.</p>"
        '<div class="table-wrap"><table><thead><tr><th>Old tutorials use</th>'
        f"<th>Use this now</th><th>Why</th></tr></thead><tbody>{old}</tbody></table></div>"
    )
    return section("links", "✓", "Sources", "Every link, checked", body)


def site_html(plan) -> str:
    days = all_days(plan)
    chapters = [("plan", "00", "The plan"), ("setup", "✦", "Setup")]
    chapters += [(slug(day_name(d)), d["days"], d["topic"]) for _, d in days]
    chapters.append(("links", "✓", "Every link"))
    rail = "".join(
        f'<a href="#{anchor}" class="rail-node" title="{escape(label)}"><span class="rail-label">'
        f"{text(day_label(anchor, label, number))}</span>"
        f'<span class="rail-num">{number}</span></a>'
        for anchor, number, label in chapters
    )
    menu = "".join(
        f'<a href="#{anchor}"><span class="rail-num">{number}</span>{text(label)}</a>'
        for anchor, number, label in chapters
    )
    tabs = "".join(
        f'<a href="#week-{w["number"]}" class="vt"><span class="vt-num">0{w["number"]}</span>'
        f'<span class="vt-full">{w["short"]}</span>'
        f'<span class="vt-short">Week {w["number"]}</span></a>'
        for w in plan["weeks"]
    )
    content = start_section(plan) + setup_section(plan)
    for week in plan["weeks"]:
        content += week_banner(week) + "".join(day_section(week, d) for d in week["days"])
    content += links_section(plan)
    repo = (
        f'<a class="btn ghost big" href="{escape(plan["repo"])}">Code on GitHub</a>'
        if plan["repo"]
        else ""
    )
    page = (ROOT / "scripts/page.html").read_text(encoding="utf-8")
    values = {
        "title": text(plan["title"]),
        "tagline": text(plan["tagline"]),
        "intro": text(plan["intro"]),
        "author": text(plan["author"]),
        "tabs": tabs,
        "rail": rail,
        "menu": menu,
        "repo": repo,
        "link_count": str(sum(len(d["resources"]) for _, d in days)),
        "content": content,
    }
    return re.sub(r"\{\{(\w+)\}\}", lambda match: values[match[1]], page)


def day_label(anchor, label, number) -> str:
    return f"Day {number}" if anchor.startswith("day-") else label


def main():
    plan = load()
    doc = doc_markdown(plan)
    DOC.write_text(doc, encoding="utf-8")
    (SITE / "index.html").write_text(site_html(plan), encoding="utf-8")
    write_pdf(doc, SITE / "plan.pdf")
    print("Built docs/PLAN.md, site/index.html and site/plan.pdf")


if __name__ == "__main__":
    main()
