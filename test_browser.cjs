// Run with node test_browser.cjs. No package install required.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const { test } = require("node:test");

const page = fs.readFileSync("index.html", "utf8");
const scripts = [...page.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(match => match[1]);
const context = { TextEncoder };
vm.runInNewContext(scripts[0], context);
const { review } = context;
const code = (source, count = null, outputs = []) => ({
  cell_type: "code", source, execution_count: count, outputs
});

test("the browser interface parses and embeds the current example", () => {
  new vm.Script(scripts[1]);
  const embedded = scripts[1].match(/const sample = ([\s\S]+?);\s*let generation/);
  assert.deepEqual(JSON.parse(embedded[1]), JSON.parse(fs.readFileSync("examples/review.ipynb")));
});

test("the two examples match the CLI's structural findings", () => {
  for (const [name, expected] of [["clean", []], ["review", [2, 3]]]) {
    const doc = JSON.parse(fs.readFileSync("examples/" + name + ".ipynb"));
    assert.deepEqual(Array.from(review(doc).findings, f => f.cell), expected);
  }
});

test("blank Markdown cells count toward the notebook's cell numbering", () => {
  const cells = [code(["a", "\n"]), {cell_type: "markdown", source: [" ", "\n"]}];
  assert.equal(review({ cells }).findings[0].cell, 2);
});

test("zero, gaps, missing counts and restarts", () => {
  const cells = [0, 0, 3, null, 2, 8].map(count => code("x", count));
  assert.deepEqual(Array.from(review({ cells }).findings, f => f.cell), [2, 5]);
});

test("compare compact UTF-8 byte length strictly above the output limit", () => {
  const cells = [49998, 49999].map(size => code("x", 1, ["é".repeat(size)]));
  cells[1].execution_count = 2;
  assert.deepEqual(Array.from(review({ cells }).findings, f => f.cell), [2]);
});

test("invalid cells and documents produce useful errors", () => {
  for (const doc of [null, {}, {cells: 2}]) assert.throws(() => review(doc), /cells array/);
  for (const cell of [null, code("x", true), code("x", -1), code([1]), code(1), code("x", 2, {})]) {
    assert.throws(() => review({cells: [cell]}), /cell 1/);
  }
});

test("reports omit notebook source and output values", () => {
  const cells = [code("private source", 2, ["private output".repeat(10000)])];
  assert.equal(review({ cells }).findings.length, 1);
  assert.doesNotMatch(JSON.stringify(review({ cells })), /private/);
});

test("unsupported formats explain how to proceed", () => {
  for (const nbformat of [1, 2, 3, 5]) {
    assert.throws(() => review({nbformat, worksheets: []}), /nbformat 4/);
  }
});

test("legacy code and text are not reported as empty cells", () => {
  for (const cell of [{cell_type: "code", code: "x = 1"}, {cell_type: "text", text: "Introduction"}]) {
    assert.throws(() => review({cells: [cell]}), /nbformat 4/);
  }
});
