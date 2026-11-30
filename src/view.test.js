import { test } from "node:test";
import assert from "node:assert/strict";
import { viewFor } from "./view.js";

const idle = { results: null, selected: null, favOnly: false };

test("nothing happening is the index", () => {
  assert.equal(viewFor(idle), "index");
});

test("a query with hits is the results grid", () => {
  assert.equal(viewFor({ ...idle, results: [{ index: 1 }] }), "results");
});

test("a query with no hits is the empty state, not the index", () => {
  assert.equal(viewFor({ ...idle, results: [] }), "empty");
});

test("a selection is the detail page", () => {
  assert.equal(viewFor({ ...idle, results: [{ index: 1 }], selected: 1 }), "detail");
});

test("favourites only when nothing else is going on", () => {
  assert.equal(viewFor({ ...idle, favOnly: true }), "favourites");
});

test("detail outranks favourites and results", () => {
  assert.equal(viewFor({ ...idle, favOnly: true, selected: 9 }), "detail");
  assert.equal(viewFor({ ...idle, results: [{ index: 2 }], selected: 2 }), "detail");
});

test("an empty result set outranks favourites, because the user just searched", () => {
  assert.equal(viewFor({ ...idle, results: [], favOnly: true }), "empty");
});
