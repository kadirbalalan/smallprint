"""Read HTML on stdin, write the text one library makes of it. Used by compare.py.

    python tools/extract.py markdownify_default < page.html

With --serve, answer one page after another: a line of JSON with the HTML in, a line of JSON with the text out.
"""
import json
import os
import sys


def trafilatura_default(html):
    import trafilatura
    return trafilatura.extract(html)


def trafilatura_recall(html):
    import trafilatura
    return trafilatura.extract(html, favor_recall=True, include_images=True, include_formatting=True)


def trafilatura_markdown(html):
    import trafilatura
    return trafilatura.extract(html, output_format="markdown")


def trafilatura_html2txt(html):
    import trafilatura
    return trafilatura.html2txt(html)


def readability_get_text(html):
    import lxml.html
    from readability import Document
    return lxml.html.fromstring(Document(html).summary()).text_content()


def readability_markdownify(html):
    from markdownify import markdownify
    from readability import Document
    return markdownify(Document(html).summary())


def html2text_default(html):
    import html2text
    return html2text.html2text(html)


def html2text_sup(html):
    import html2text
    converter = html2text.HTML2Text()
    converter.include_sup_sub = True
    return converter.handle(html)


def markdownify_default(html):
    from markdownify import markdownify
    return markdownify(html)


def markdownify_sup(html):
    from markdownify import markdownify
    return markdownify(html, sup_symbol="^", sub_symbol="~")


def markitdown_default(html):
    import io

    from markitdown import MarkItDown
    return MarkItDown().convert_stream(io.BytesIO(html.encode()), file_extension=".html").text_content


def beautifulsoup_get_text(html):
    from bs4 import BeautifulSoup
    return BeautifulSoup(html, "html.parser").get_text()


def beautifulsoup_separator(html):
    from bs4 import BeautifulSoup
    return BeautifulSoup(html, "html.parser").get_text(" ", strip=True)


def justext_default(html):
    import justext
    paragraphs = justext.justext(html.encode(), justext.get_stoplist("English"))
    return "\n".join(p.text for p in paragraphs if not p.is_boilerplate)


def selectolax_text(html):
    from selectolax.lexbor import LexborHTMLParser
    return LexborHTMLParser(html).text()


def selectolax_separator(html):
    from selectolax.lexbor import LexborHTMLParser
    tree = LexborHTMLParser(html)
    # The list is the one in its documentation.
    tree.strip_tags(["head", "style", "script", "xmp", "iframe", "noembed", "noframes"])
    return tree.text(separator=" ", strip=True)


def resiliparse_default(html):
    from resiliparse.extract.html2text import extract_plain_text
    return extract_plain_text(html)


def resiliparse_main_content(html):
    from resiliparse.extract.html2text import extract_plain_text
    return extract_plain_text(html, main_content=True)


def resiliparse_skip(html):
    from resiliparse.extract.html2text import extract_plain_text
    hidden = ["[hidden]", "dialog:not([open])", '[style*="display: none"]', '[style*="display:none"]']
    return extract_plain_text(html, skip_elements=hidden)


def _docling(html, **options):
    from docling.datamodel.backend_options import HTMLBackendOptions
    from docling.datamodel.base_models import InputFormat
    from docling.document_converter import DocumentConverter, HTMLFormatOption
    if "converter" not in _kept:
        option = HTMLFormatOption(backend_options=HTMLBackendOptions(**options))
        _kept["converter"] = DocumentConverter(format_options={InputFormat.HTML: option})
    return _kept["converter"].convert_string(html, format=InputFormat.HTML).document


def docling_markdown(html):
    return _docling(html).export_to_markdown()


def docling_text(html):
    return _docling(html).export_to_text()


def docling_all(html):
    return _docling(html, infer_furniture=False).export_to_markdown()


def _crawl4ai(html, **options):
    """crawl4ai opens a browser of its own. It is started once and used for every page."""
    import asyncio

    from crawl4ai import AsyncWebCrawler, BrowserConfig, CacheMode, CrawlerRunConfig
    if "crawler" not in _kept:
        _kept["loop"] = asyncio.new_event_loop()
        channel = os.environ.get("SMALLPRINT_CHANNEL")
        browser = BrowserConfig(verbose=False, **({"chrome_channel": channel} if channel else {}))
        _kept["crawler"] = AsyncWebCrawler(config=browser)
        _kept["loop"].run_until_complete(_kept["crawler"].start())
    config = CrawlerRunConfig(cache_mode=CacheMode.BYPASS, verbose=False, **options)
    result = _kept["loop"].run_until_complete(_kept["crawler"].arun(url=f"raw:{html}", config=config))
    if not result.success:
        raise RuntimeError(result.error_message)
    return result.markdown


def crawl4ai_raw(html):
    return _crawl4ai(html).raw_markdown


def crawl4ai_fit(html):
    from crawl4ai import DefaultMarkdownGenerator, PruningContentFilterLXML
    generator = DefaultMarkdownGenerator(content_filter=PruningContentFilterLXML())
    return _crawl4ai(html, markdown_generator=generator).fit_markdown


def crawl4ai_options(html):
    from crawl4ai import DefaultMarkdownGenerator
    return _crawl4ai(html, process_in_browser=True, flatten_shadow_dom=True, remove_overlay_elements=True,
                     markdown_generator=DefaultMarkdownGenerator(options={"include_sup_sub": True})).raw_markdown


_kept = {}  # what is expensive to start, for the pages after the first


def serve(extract):
    answers = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)  # whatever a library prints must not get between the answers
    for line in sys.stdin:
        try:
            answer = {"text": extract(json.loads(line))}
        except Exception as error:
            answer = {"error": f"{type(error).__name__}: {error}"}
        print(json.dumps(answer), file=answers, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--serve":
        serve(globals()[sys.argv[2]])
    else:
        sys.stdout.write(globals()[sys.argv[1]](sys.stdin.read()) or "")
