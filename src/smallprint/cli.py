"""The command line."""
from __future__ import annotations

import argparse
import json
import os
import shlex
import signal
import sys
import textwrap

from . import __version__, match
from .check import FAILED, LEAKED, NOT_READ, Report, Result, check_pages
from .command import Command
from .pages import DEBATABLE, GROUPS, HIDDEN, LAYOUTS, MUST, all_pages, select

EPILOG = """\
how the command gets the page:
  smallprint -- mytool                 HTML on standard input
  smallprint -- mytool --in {file}     the path of an HTML file
  smallprint -- mytool {url}           the address of a page on a local server
  smallprint 'mytool | tidy-up'        a shell line, in one pair of quotes

exit code: 0 nothing lost, 1 something lost, 2 the command never worked
"""
_COLOURS = {match.KEPT: "32", LEAKED: "35", FAILED: "33", NOT_READ: "33"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="smallprint", formatter_class=argparse.RawDescriptionHelpFormatter,
                                     description="Find out what your page-to-text step leaves out.", epilog=EPILOG)
    parser.add_argument("command", nargs="*", help="the page-to-text command to test, after --")
    parser.add_argument("--only", metavar="IDS", help="run only these pages, separated by commas")
    parser.add_argument("--layout", choices=LAYOUTS, default="",
                        help="put each page into the middle of a full page of this kind")
    parser.add_argument("--fail-on", metavar="GROUPS", default=MUST,
                        help="groups that set exit code 1: must, debatable, hidden (default: must)")
    parser.add_argument("--allow", metavar="IDS", default="", help="pages that may go wrong without failing the run")
    parser.add_argument("--json", action="store_true", help="print the full result as JSON")
    parser.add_argument("--list", action="store_true", help="list the test pages")
    parser.add_argument("--show", metavar="ID",
                        help="explain one page and print its HTML (and the output, with a command)")
    parser.add_argument("--timeout", type=float, default=60, metavar="S", help="seconds for each page (default: 60)")
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1), metavar="N",
                        help="pages to run at the same time (default: up to 8)")
    parser.add_argument("--version", action="version", version=f"smallprint {__version__}")
    args = parser.parse_args(argv)

    fail_on = _split(args.fail_on)
    if unknown := [g for g in fail_on if g not in GROUPS]:
        parser.error(f"--fail-on: unknown group {', '.join(unknown)}")
    allow = _split(args.allow)
    try:
        select(allow)
        pages = select(_split(args.only or ""), args.layout)
        shown = select([args.show], args.layout)[0] if args.show else None
    except KeyError as error:
        parser.error(f"no such page: {error.args[0]} (see smallprint --list)")

    if args.only is not None and not _split(args.only):
        parser.error("--only: no page named")
    if args.list:
        return _list()
    if shown:
        return _show(shown, args)
    if not args.command:
        parser.error("give the command to test, for example: smallprint -- mytool")

    signal.signal(signal.SIGTERM, signal.default_int_handler)  # so that it also ends the commands that are running
    try:
        with Command(args.command, args.timeout) as command:
            report = check_pages(command, pages, args.jobs, command.stop)
    except KeyboardInterrupt:
        print("smallprint: stopped", file=sys.stderr)
        return 130
    never_worked = all(r.outcome == FAILED for r in report.results)
    if args.json:
        print(json.dumps({"smallprint": __version__, "command": args.command, **report.to_dict()}, indent=2,
                         ensure_ascii=False))
    if never_worked:
        print(f"smallprint: the command failed on every page: {report.results[0].note}", file=sys.stderr)
        return 2
    if not args.json:
        print(render(report, _title(args.command), _use_colour()))
    return 1 if report.problems(fail_on, allow) else 0


def render(report: Report, title: str, colour: bool = False) -> str:
    layout = report.results[0].page.layout
    inside = f" inside a full page ({layout})" if layout else ""
    count = f"{len(report.results)} page{'' if len(report.results) == 1 else 's'}"
    lines = [f"smallprint {__version__}  {count}{inside}  {title}", ""]
    sections = ((MUST, "A reader sees this. The output should have it."),
                (DEBATABLE, "A reader can see this. Good tools disagree about it."),
                (HIDDEN, "No reader sees this. It is in the output."))
    unjudged = [r for r in report.results if r.outcome in (NOT_READ, FAILED)]
    blocks = [(heading, [r for r in report.of(group) if not r.good and r not in unjudged])
              for group, heading in sections]
    for heading, bad in [*blocks, ("The tool did not read these pages, so they say nothing about the HTML.", unjudged)]:
        if bad:
            lines += [heading, ""]
            for result in bad:
                lines += _block(result, colour) + [""]
    lines.append("   ".join(f"{name} {sum(r.good for r in report.of(g))}/{len(report.of(g))}" for g, name in
                            ((MUST, "must"), (DEBATABLE, "debatable"), (HIDDEN, "hidden text kept out"))
                            if report.of(g)))
    return "\n".join(lines)


def _block(result: Result, colour: bool) -> list[str]:
    label = f"{result.outcome.upper():<10}"
    if colour:
        label = f"\033[{_COLOURS.get(result.outcome, '31')}m{label}\033[0m"
    lines = [f"  {label}{result.page.id:<18}{result.page.what}"]
    lines.append(f"            page    {result.page.phrase}")
    if result.said:
        lines.append(f"            output  {_short(result.said)}")
    if result.outcome == match.INVISIBLE:
        lines.append("            output  the same, with invisible characters inside the words")
    if result.note:
        lines += textwrap.wrap(result.note, 100, initial_indent=" " * 12, subsequent_indent=" " * 12)
    return lines


def _list() -> int:
    for group in GROUPS:
        print(group)
        for page in all_pages():
            if page.group == group:
                print(f"  {page.id:<18}{page.what}")
        print()
    return 0


def _show(page, args) -> int:
    print(f"{page.id} ({page.group}): {page.what}\n\n{page.why}")
    if page.keep:
        print(f"For keeping it: {page.keep}\nAgainst: {page.drop}")
    if page.needs_css:
        print("A tool has to read the page's CSS to know this.")
    place = f"\nIn line {page.line} of this page" if page.layout else ""
    print(f"Related: {page.related}\nLooks for: {page.phrase}{place}\n\n{page.html}")
    if args.command:
        with Command(args.command, args.timeout) as command:
            try:
                print(f"--- output of {_title(args.command)}\n{command(page, False)}")
            except Exception as error:
                print(f"--- {error}")
                return 2
    return 0


def _title(command: list[str]) -> str:
    return _short(command[0] if len(command) == 1 else shlex.join(command))


def _short(text: str, width: int = 100) -> str:
    return text if len(text) <= width else text[:width - 1] + "…"


def _split(text: str) -> list[str]:
    return [part.strip() for part in text.split(",") if part.strip()]


def _use_colour() -> bool:
    return sys.stdout.isatty() and "NO_COLOR" not in os.environ
