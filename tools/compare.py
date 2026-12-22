"""Run well-known tools over the pages, alone and inside full pages, and write RESULTS.md. No ranking: the tools promise
different things.

    (cd tools && npm ci) && uv run --group compare python tools/compare.py --channel chrome

docling and crawl4ai bring many packages of their own, so uv keeps each of them in an environment of its own.
"""
import argparse
import datetime
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from importlib.metadata import version
from pathlib import Path

from make_layouts import FURNITURE
from playwright.sync_api import sync_playwright

from smallprint import ExtractorError, match
from smallprint.check import NOT_READ, check_pages
from smallprint.pages import DEBATABLE, HIDDEN, LAYOUTS, MUST, all_pages

HERE = Path(__file__).parent
PLACES = ("", *LAYOUTS)  # alone, and in each full page
SEPARATE = {"docling-slim": "docling-slim[convert-core,format-html]==2.159.1", "crawl4ai": "crawl4ai==0.9.6"}

# name of the wrapper in extract.py or extract.mjs, package, how it is called
SETUPS = [
    ("beautifulsoup_get_text", "beautifulsoup4", "`soup.get_text()`"),
    ("beautifulsoup_separator", "beautifulsoup4", '`soup.get_text(" ", strip=True)`'),
    ("crawl4ai_raw", "crawl4ai", "`raw_markdown`"),
    ("crawl4ai_options", "crawl4ai", "`raw_markdown` with `process_in_browser`, `flatten_shadow_dom`, "
                                     "`remove_overlay_elements` and `include_sup_sub`"),
    ("crawl4ai_fit", "crawl4ai", "`fit_markdown` with `PruningContentFilterLXML()`"),
    ("docling_markdown", "docling-slim", "`convert_string(html)`, then `export_to_markdown()`"),
    ("docling_all", "docling-slim", "the same with `infer_furniture=False`"),
    ("html2text_default", "html2text", "`html2text(html)`"),
    ("html2text_sup", "html2text", "`HTML2Text()` with `include_sup_sub`"),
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
    ("resiliparse_default", "resiliparse", "`extract_plain_text(html)`"),
    ("resiliparse_main_content", "resiliparse", "`extract_plain_text(html, main_content=True)`"),
    ("resiliparse_skip", "resiliparse", "`extract_plain_text(html, skip_elements=[…])`, selectors for hidden elements"),
    ("selectolax_text", "selectolax", "`LexborHTMLParser(html).text()`"),
    ("selectolax_separator", "selectolax", '`strip_tags([…])`, then `text(separator=" ", strip=True)`'),
    ("trafilatura_default", "trafilatura", "`extract(html)`"),
    ("trafilatura_markdown", "trafilatura", '`extract(html, output_format="markdown")`'),
    ("trafilatura_recall", "trafilatura", "`extract(html, favor_recall, images, formatting)`"),
    ("trafilatura_html2txt", "trafilatura", "`html2txt(html)`, everything and not only the article"),
    ("turndown_default", "turndown", "`turndown(html)`"),
    ("turndown_gfm", "turndown", "`turndown(html)` with the GFM plugin"),
]


@dataclass
class Row:
    package: str
    version: str
    call: str
    results: dict = field(default_factory=dict)  # place -> {page id: Result}
    parts: dict = field(default_factory=dict)    # (layout, part around the article) -> pages it came through on

    def of(self, group, place):
        return [r for r in self.results[place].values() if r.page.group == group]

    @property
    def left_out(self):
        """The parts around the article that are missing on most of the pages."""
        return [part for part, count in self.parts.items() if count < len(all_pages()) / 2]


def is_js(package):
    return (HERE / "node_modules" / package).is_dir()


def package_version(package):
    if package in SEPARATE:
        return SEPARATE[package].split("==")[1]
    if is_js(package):
        return json.loads((HERE / "node_modules" / package / "package.json").read_text())["version"]
    return version(package)


class Worker:
    """One process per setup that answers a page at a time, so that nothing is imported or started twice."""

    def __init__(self, name, package, channel, folder):
        if is_js(package):
            command = ["node", str(HERE / "extract.mjs")]
        elif package in SEPARATE:
            command = ["uv", "run", "--quiet", "--no-project", "--python", platform.python_version(),
                       "--with", SEPARATE[package], "python", str(HERE / "extract.py")]
        else:
            command = [sys.executable, str(HERE / "extract.py")]
        env = {**os.environ, "SMALLPRINT_CHANNEL": channel or "", "CRAWL4_AI_BASE_DIRECTORY": folder,
               "CRAWL4AI_NO_CLOUD_NOTICE": "1"}
        self.errors = open(Path(folder) / f"{name}.log", "w+", encoding="utf-8")
        self.process = subprocess.Popen([*command, "--serve", name], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=self.errors, text=True, encoding="utf-8", env=env)

    def __call__(self, html):
        print(json.dumps(html), file=self.process.stdin, flush=True)
        line = self.process.stdout.readline()
        if not line:
            self.errors.seek(0)
            raise SystemExit(f"a tool has stopped:\n{self.errors.read()[-2000:]}")
        answer = json.loads(line)
        if "error" in answer:
            raise ExtractorError(answer["error"])
        return answer["text"] or ""

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=60)
        self.errors.close()


def measure(row, extract):
    for place in PLACES:
        outputs = []

        def keep(page, plain, outputs=outputs):
            if plain:
                return extract(page.plain_html)
            outputs.append("")  # stays if the tool fails
            outputs[-1] = extract(page.html)
            return outputs[-1]
        report = check_pages(keep, all_pages(place))
        row.results[place] = {r.page.id: r for r in report.results}
        for part, sentence in FURNITURE.get(place, {}).items():
            # An empty output leaves out the menu as well, and that is nothing to be proud of.
            row.parts[place, part] = sum(not text.strip() or match.find(sentence, text).outcome != match.LOST
                                         for text in outputs)
    return row


def run_browser(channel):
    """The text a browser itself gives for the page. No package, but the first thing people reach for."""
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=channel)
        tab = browser.new_page()

        def inner_text(html):
            tab.set_content(html)
            return tab.inner_text("body")
        row = measure(Row("Chromium", browser.version, "`document.body.innerText`"), inner_text)
        browser.close()
    return row


def where(places):
    """"alone", "in news and shop", "alone and in docs"."""
    full = [p for p in places if p]
    return " and ".join((["alone"] if "" in places else []) + (["in the full pages"] if len(full) == len(LAYOUTS) else
                                                               [f"in {', '.join(full)}"] if full else []))


def went_wrong(row, group):
    out = []
    for page in all_pages():
        if page.group != group:
            continue
        faults = {}
        for place in PLACES:
            result = row.results[place][page.id]
            if not result.good:
                faults.setdefault(result.outcome, []).append(place)
        if not faults:
            continue
        everywhere = len(faults) == 1 and len(next(iter(faults.values()))) == len(PLACES)
        words = [" ".join(filter(None, ["" if outcome in ("lost", "leaked") and len(faults) == 1 else outcome,
                                        "" if everywhere else where(places)])) for outcome, places in faults.items()]
        out.append(page.id + (f" ({'; '.join(words)})" if any(words) else ""))
    return ", ".join(out) or "nothing"


def count(row, group):
    """The number of good pages: one number if it is the same everywhere, or one for each place."""
    counts = [sum(r.good for r in row.of(group, place)) for place in PLACES]
    return str(counts[0]) if len(set(counts)) == 1 else " / ".join(map(str, counts))


def the_same_everywhere(row):
    return all(len({row.results[place][page.id].outcome for place in PLACES}) == 1 for page in all_pages())


def table(head, rows):
    return [f"| {' | '.join(head)} |", f"|{'---|' * len(head)}", *(f"| {' | '.join(row)} |" for row in rows), ""]


def words_in_sight(html):
    html = re.sub(r"<(script|style|svg|noscript|template)\b.*?</\1>", " ", html, flags=re.S)
    return len(re.sub(r"<[^>]*>", " ", html).split())


def intro(rows, node):
    full = [p.html for place in LAYOUTS for p in all_pages(place)]
    sizes, words = [len(html.encode()) / 1000 for html in full], [words_in_sight(html) for html in full]
    return f"""\
# What {len(rows)} setups do with the pages

Written by `tools/compare.py` on {datetime.date.today()}, Python {platform.python_version()}, Node {node}.

Every setup reads the {len(all_pages())} cases four times: **alone**, on a page of about one kilobyte, and inside
a longer article on three full pages: a **news** site, a handbook (**docs**) and a **shop**, with menus, teasers,
forms, a cookie notice and a footer. The full pages have {min(words):,} to {max(words):,} words and {min(sizes):.0f}
to {max(sizes):.0f} kB; most of the bytes are styles, icons and data for scripts, as on real pages.

This is not a ranking. A converter that keeps everything and an extractor that looks for the article are
different tools, and a converter never promised to leave hidden text or menus out. Setups with options use
documented ones that helped here. If there is a better way to call a tool, please open an issue.

`docling-slim` is the part of `docling` that reads HTML, without the models for PDFs. Firecrawl and Jina Reader
have not been tested yet. Both can run on your own machine, but as a server, and this script calls libraries.
"""


IN_NUMBERS = """\
## In numbers

One number means the same count in all four places. Otherwise: alone / news / docs / shop. More is better in
every column, if it is what you want from the tool. The last column counts five things on each full page that
are not the article, among them the menu, the footer and the cookie notice. One counts as left out if it is
missing on most of the pages.
"""

HOW_OFTEN = """\
## How often each page goes wrong

The number of setups, of {}, that lose or alter the text, or let the hidden text through.
"""

WHICH_ONES = f"""\
## Which ones

Without a note, the text is lost (or the hidden text comes through) alone and in all three full pages. "{NOT_READ}"
means that the ordinary text around it is missing as well.
"""


def markdown(rows):
    node = subprocess.run(["node", "--version"], capture_output=True, text=True, check=True).stdout.strip()
    pages = {group: sum(p.group == group for p in all_pages()) for group in (MUST, DEBATABLE, HIDDEN)}
    parts = sum(len(f) for f in FURNITURE.values())
    out = [intro(rows, node), IN_NUMBERS]
    out += table(["Package", "Called as", f"Must be there, of {pages[MUST]}", f"Debatable, of {pages[DEBATABLE]}",
                  f"Hidden text kept out, of {pages[HIDDEN]}", f"Menus, teasers and notices left out, of {parts}"],
                 [[f"{r.package} {r.version}", r.call, count(r, MUST), count(r, DEBATABLE), count(r, HIDDEN),
                   str(len(r.left_out))] for r in rows])
    same = sum(map(the_same_everywhere, rows))
    out += [f"{same} of the {len(rows)} setups treat every case the same way in all four places.", ""]
    out.append(HOW_OFTEN.format(len(rows)))
    wrong = {(page.id, place): sum(not r.results[place][page.id].good for r in rows)
             for page in all_pages() for place in PLACES}
    out += table(["Page", "Group", "Alone", *(place.capitalize() for place in LAYOUTS)],
                 [[page.id, page.group, *(str(wrong[page.id, place]) for place in PLACES)] for page in all_pages()])
    out.append(WHICH_ONES)
    out += table(["Package", "Called as", "Visible text that went wrong", "Debatable text that is missing or altered",
                  "Hidden text that came through"],
                 [[r.package, r.call, went_wrong(r, MUST), went_wrong(r, DEBATABLE), went_wrong(r, HIDDEN)]
                  for r in rows])
    out += ["## What the output says", "", "Only where the words are still there in another shape.", ""]
    said = {}
    for row in rows:
        for place in PLACES:
            for r in row.results[place].values():
                if r.said and r.page.group != HIDDEN:
                    said.setdefault((r.page.id, r.page.phrase, r.said), {})[f"{row.package} {row.call}"] = True
    out += table(["Page", "On the page", "In the output", "Setups"],
                 [[page, phrase, text, "<br>".join(setups)] for (page, phrase, text), setups in sorted(said.items())])
    return "\n".join(out).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE.parent / "RESULTS.md")
    parser.add_argument("--json", type=Path, help="also write every single result to this file")
    parser.add_argument("--channel", help="use an installed browser, for example chrome")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="smallprint-") as folder:
        def run(setup):
            name, package, call = setup
            worker = Worker(name, package, args.channel, folder)
            row = measure(Row(package, package_version(package), call), worker)
            worker.close()
            print(f"{name}: {count(row, MUST)}", flush=True)
            return row
        with ThreadPoolExecutor(3) as pool:  # each setup has a process of its own
            rows = list(pool.map(run, SETUPS))
    rows.append(run_browser(args.channel))
    args.out.write_text(markdown(rows), encoding="utf-8")
    if args.json:
        args.json.write_text(json.dumps([{
            "package": r.package, "version": r.version, "call": r.call,
            "came_through_on_pages": {" ".join(k): v for k, v in r.parts.items()},
            "results": {place or "alone": {i: [x.outcome, x.said, x.note] for i, x in found.items()}
                        for place, found in r.results.items()}} for r in rows], indent=1, ensure_ascii=False))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
