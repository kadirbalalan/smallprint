// Read HTML on stdin, write the text one JavaScript library makes of it. Used by compare.py.
//
//     node tools/extract.mjs turndown_default < page.html
//
// With --serve, answer one page after another: a line of JSON with the HTML comes in, a line of JSON with the text goes out.
import { readFileSync } from "node:fs";
import { createInterface } from "node:readline";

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

if (process.argv[2] === "--serve") {
  for await (const line of createInterface({ input: process.stdin })) {
    let answer;
    try {
      answer = { text: (await extractors[process.argv[3]](JSON.parse(line))) ?? "" };
    } catch (error) {
      answer = { error: String(error) };
    }
    process.stdout.write(JSON.stringify(answer) + "\n");
  }
} else {
  process.stdout.write((await extractors[process.argv[2]](readFileSync(0, "utf8"))) ?? "");
}
