"""Run well-known tools over the pages and write RESULTS.md. No ranking: the tools promise different things.

    (cd tools && npm ci) && uv run --group compare python tools/compare.py --channel chrome
"""
import argparse
import datetime
import json
import platform
import subprocess
from importlib.metadata import version
from pathlib import Path

import extract
from playwright.sync_api import sync_playwright

from smallprint import check
from smallprint.check import check_pages
from smallprint.command import Command
from smallprint.pages import DEBATABLE, HIDDEN, MUST, all_pages

HERE = Path(__file__).parent
JS = "js"

# name of the wrapper in extract.py or extract.mjs, package, how it is called
SETUPS = [
    ("beautifulsoup_get_text", "beautifulsoup4", "`soup.get_text()`"),
    ("beautifulsoup_separator", "beautifulsoup4", '`soup.get_text(" ", strip=True)`'),
    ("html2text_default", "html2text", "`html2text(html)`"),
    ("html_to_text_default", "html-to-text", "`convert(html)`"),
    ("html_to_text_selectors", "html-to-text", "`convert(html, …)`, `table` as `dataTable`, `dt` and `dd` as `block`"),
    ("justext_default", "justext", "`justext(html, stoplist)`, good paragraphs"),
    ("markdownify_default", "markdownify", "`markdownify(html)`"),
    ("markdownify_sup", "markdownify", '`markdownify(html, sup_symbol="^")`'),
    ("markitdown_default", "markitdown", "`MarkItDown().convert_stream(…)`"),
    ("readability_js_text", "@mozilla/readability", "`parse().textContent`"),
    ("readability_js_turndown", "@mozilla/readability", "`parse().content`, then turndown"),
    ("readability_get_text", "readability-lxml", "`summary()`, then lxml `text_content()`"),
    ("readability_markdownify", "readability-lxml", "`summary()`, then markdownify"),
    ("trafilatura_default", "trafilatura", "`extract(html)`"),
    ("trafilatura_markdown", "trafilatura", '`extract(html, output_format="markdown")`'),
    ("trafilatura_recall", "trafilatura", "`extract(html, favor_recall, images, formatting)`"),
    ("turndown_default", "turndown", "`turndown(html)`"),
    ("turndown_gfm", "turndown", "`turndown(html)` with the GFM plugin"),
]


def is_js(package):
    return (HERE / "node_modules" / package).is_dir()


def package_version(package):
    if is_js(package):
        return json.loads((HERE / "node_modules" / package / "package.json").read_text())["version"]
    return version(package)


def run(name, package):
    if not is_js(package):
        return check(getattr(extract, name))
    with Command(["node", str(HERE / "extract.mjs"), name]) as command:
        return check_pages(command, all_pages(), jobs=6)


def run_browser(channel):
    """The text a browser itself gives for the page. No package, but the first thing people reach for."""
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=channel)
        tab = browser.new_page()

        def inner_text(html):
            tab.set_content(html)
            return tab.inner_text("body")
        report = check(inner_text)
        name = f"Chromium {browser.version}"
        browser.close()
    return name, report


def names(results):
    return ", ".join(f"{r.page.id}" + ("" if r.outcome in ("lost", "leaked") else f" ({r.outcome})")
                     for r in results if not r.good) or "nothing"


def markdown(rows):
    node = subprocess.run(["node", "--version"], capture_output=True, text=True, check=True).stdout.strip()
    head = ["Package", "Called as", "Visible text that went wrong", "Debatable text that is missing or altered",
            "Hidden text kept out"]
    out = [
        f"# What {len(rows)} setups do with the pages", "",
        f"Written by `tools/compare.py` on {datetime.date.today()}, Python {platform.python_version()}, Node {node}.",
        "",
        "This is not a ranking. A converter that keeps everything and an extractor that looks for the article are "
        "different tools, and a converter never promised to leave hidden text out. Setups with options use documented "
        "ones that helped here. If there is a better way to call a tool, please open an issue.", "",
        f"| {' | '.join(head)} |", "|---|---|---|---|---|"]
    for package, call, report in rows:
        hidden = report.of(HIDDEN)
        kept_out = [r.page.id for r in hidden if r.good]
        out.append(f"| {package} | {call} | {names(report.of(MUST))} "
                   f"| {names(report.of(DEBATABLE))} "
                   f"| {len(kept_out)} of {len(hidden)}: {', '.join(kept_out) or '-'} |")
    out += ["", "## What the output says", "",
            "Only where the words are still there in another shape.", "",
            "| Page | On the page | In the output | Setups |", "|---|---|---|---|"]
    said = {}
    for package, call, report in rows:
        for r in report.results:
            if r.said and r.page.group != HIDDEN:
                said.setdefault((r.page.id, r.page.phrase, r.said), []).append(f"{package.rsplit(' ', 1)[0]} {call}")
    for (page, phrase, text), setups in sorted(said.items()):
        out.append(f"| {page} | {phrase} | {text} | {'<br>'.join(setups)} |")
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE.parent / "RESULTS.md")
    parser.add_argument("--channel", help="use an installed browser, for example chrome")
    args = parser.parse_args()
    rows = [(f"{package} {package_version(package)}", call, run(name, package)) for name, package, call in SETUPS]
    name, report = run_browser(args.channel)
    rows.append((name, "`document.body.innerText`", report))
    args.out.write_text(markdown(rows), encoding="utf-8")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
