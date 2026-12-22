"""Run an extractor over the pages and say what it lost and what it let through."""
from __future__ import annotations

from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass

from . import match
from .pages import DEBATABLE, GROUPS, HIDDEN, MUST, Page, select

LEAKED = "leaked"        # hidden text is in the output
KEPT_OUT = "kept out"    # hidden text is not in the output
NOT_READ = "not read"    # the ordinary text of the page is missing too, so this says nothing about the construct
FAILED = "failed"        # the extractor raised an error or did not finish

GOOD = (match.KEPT, KEPT_OUT)


class ExtractorError(Exception):
    """The extractor did not return a text for this page."""


@dataclass(frozen=True)
class Result:
    page: Page
    outcome: str
    said: str = ""
    note: str = ""

    @property
    def good(self) -> bool:
        return self.outcome in GOOD


@dataclass(frozen=True)
class Report:
    results: tuple[Result, ...]

    def of(self, group: str) -> list[Result]:
        return [r for r in self.results if r.page.group == group]

    def problems(self, groups: Iterable[str] = (MUST,), allow: Iterable[str] = ()) -> list[Result]:
        """The results that should fail a build. A page that could not be read always counts."""
        groups, allow = set(groups), set(allow)
        return [r for r in self.results if r.page.id not in allow and not r.good
                and (r.page.group in groups or r.outcome in (NOT_READ, FAILED))]

    @property
    def ok(self) -> bool:
        return not self.problems()

    def to_dict(self) -> dict:
        counts = {g: {"good": sum(r.good for r in self.of(g)), "pages": len(self.of(g))} for g in GROUPS if self.of(g)}
        return {"counts": counts,
                "results": [{**asdict(r.page), "outcome": r.outcome, "said": r.said, "note": r.note}
                            for r in self.results]}


def check(extract: Callable[[str], str], only: list[str] | None = None, jobs: int = 1, layout: str = "") -> Report:
    """Test a Python function that takes the HTML of a page and returns its text. It is called from this thread unless
    `jobs` is more than 1, so it may use a browser or a database connection. `layout` puts every page into the middle of
    a full page: "news", "docs" or "shop"."""
    return check_pages(lambda page, plain: extract(page.plain_html if plain else page.html), select(only, layout), jobs)


def check_pages(extract: Callable[[Page, bool], str], pages: Iterable[Page], jobs: int = 1,
                stop: Callable[[], None] = lambda: None) -> Report:
    """`extract(page, plain)` returns the tool's text for a page, or for its plain twin. `stop` is called when the run
    is interrupted, and has to end the calls that are still going on."""
    if jobs <= 1:
        return Report(tuple(_check_one(extract, page) for page in pages))
    pool = ThreadPoolExecutor(max_workers=jobs)
    try:
        return Report(tuple(pool.map(lambda page: _check_one(extract, page), pages)))
    except BaseException:
        pool.shutdown(wait=False, cancel_futures=True)
        stop()
        raise
    finally:
        pool.shutdown()


def _check_one(extract: Callable[[Page, bool], str], page: Page) -> Result:
    try:
        output = _text(extract(page, False))
    except Exception as error:  # the extractor is somebody else's code: whatever it raises is a result, not a crash
        return Result(page, FAILED, note=f"{type(error).__name__}: {error}" if not isinstance(error, ExtractorError)
                      else str(error))
    if not output.strip():
        return Result(page, NOT_READ, note="the output is empty")
    found = match.find(page.phrase, output, page.exact)

    if page.group == HIDDEN:
        if found.outcome != match.LOST:
            return Result(page, LEAKED, found.said)
        if _missing(page.control_after, output):
            return Result(page, NOT_READ, note="the output stops before the end of the page")
        return _unless_unread(page, output, Result(page, KEPT_OUT))
    if found.outcome == match.KEPT:
        return Result(page, match.KEPT)
    return _unless_unread(page, output, Result(page, found.outcome, found.said, _blame(extract, page)))


def _text(output: object) -> str:
    if output is None:
        return ""
    if not isinstance(output, str):
        raise ExtractorError(f"returned {type(output).__name__}, not text")
    return output


def _unless_unread(page: Page, output: str, result: Result) -> Result:
    if _missing(page.control, output):
        return Result(page, NOT_READ, note="the ordinary text of the page is missing as well")
    return result


def _missing(sentence: str, output: str) -> bool:
    return match.find(sentence, output).outcome in (match.LOST, match.CHANGED)


def _blame(extract: Callable[[Page, bool], str], page: Page) -> str:
    """Give the tool the same words in a plain paragraph, to see whether the awkward HTML is the reason."""
    try:
        plain = match.find(page.phrase, _text(extract(page, True)), page.exact).outcome
    except Exception:
        return "the plain version of the page could not be read, so the cause is open"
    if plain == match.KEPT:
        return ""
    return f"in a plain paragraph the same words are {plain} too, so the HTML around them is not the only cause"


__all__ = ["check", "check_pages", "Report", "Result", "ExtractorError", "MUST", "DEBATABLE", "HIDDEN"]
