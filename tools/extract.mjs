// Read HTML on stdin, write the text one JavaScript library makes of it. Used by compare.py.
//
//     node tools/extract.mjs turndown_default < page.html
import { readFileSync } from "node:fs";

const readable = async (html) => {
  const { JSDOM } = await import("jsdom");
  const { Readability } = await import("@mozilla/readability");
  return new Readability(new JSDOM(html, { url: "https://example.com/" }).window.document).parse();
};
const markdown = async (html, tables) => {
  const { default: Turndown } = await import("turndown");
  const service = new Turndown();
  if (tables) service.use((await import("turndown-plugin-gfm")).default.gfm);
  return service.turndown(html);
};

const extractors = {
  html_to_text_default: async (html) => (await import("html-to-text")).convert(html),
  html_to_text_selectors: async (html) => {
    const block = { format: "block", options: { leadingLineBreaks: 1, trailingLineBreaks: 1 } };
    const selectors = [{ selector: "table", format: "dataTable" }, { selector: "dt", ...block }, { selector: "dd", ...block }];
    return (await import("html-to-text")).convert(html, { wordwrap: false, selectors });
  },
  readability_js_text: async (html) => (await readable(html))?.textContent,
  readability_js_turndown: async (html) => markdown((await readable(html))?.content ?? "", true),
  turndown_default: (html) => markdown(html, false),
  turndown_gfm: (html) => markdown(html, true),
};

process.stdout.write((await extractors[process.argv[2]](readFileSync(0, "utf8"))) ?? "");
