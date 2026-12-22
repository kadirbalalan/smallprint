"""Read HTML on stdin, write the text one library makes of it. Used by compare.py.

    python tools/extract.py markdownify_default < page.html
"""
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


if __name__ == "__main__":
    sys.stdout.write(globals()[sys.argv[1]](sys.stdin.read()) or "")
