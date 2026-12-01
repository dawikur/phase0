import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";
import { Element } from "./dom_helpers.mjs";

function harness() {
	const table = new Element();
	const summary = new Element();
	const columns = ["productId", "resolution", "screenShape", "screenType", "connectIqId", "watchFaceMemory", "apiVersion"];
	const buttons = [...columns, "supported"].map((sortColumn) => new Element({ sortColumn }));
	const filters = columns.map((filterColumn) => new Element({ filterColumn }));
	const supportFilter = new Element();
	supportFilter.value = "supported";
	const devices = [["Zulu", 200, true], ["Alpha", -1, true], ["Beta", 100, false]].map(([productId, memory, supported]) => ({
		productId, supported, memory: { watchFace: memory }, resolution: { width: 240, height: 240 },
		unsupportedReason: supported ? null : "phase0 has no display profile for two-color MIP screens.",
		screenShape: "Round", screenType: "MIP", connectIqId: productId.toLowerCase(), apiVersion: "3.4",
	}));
	vm.runInNewContext(readFileSync(new URL("../devices/app.js", import.meta.url), "utf8"), {
		window: { PHASE_DEVICES: devices },
		document: {
			getElementById: (id) => id === "devicesTableBody" ? table : summary,
			querySelector: (selector) => selector === "[data-support-filter]" ? supportFilter : null,
			querySelectorAll: (selector) => ({ "[data-sort-column]": buttons, "[data-filter-column]": filters })[selector],
			createElement: () => new Element(),
		},
	});
	return {
		table, summary, buttons, filters,
		filterSupport(value) {
			supportFilter.value = value;
			supportFilter.listeners.change();
		},
		names: () => Array.from(table.children, (row) => row.children[0].textContent),
	};
}

test("scope and filters change visible rows and summary", () => {
	const page = harness();
	assert.deepEqual(page.names(), ["Alpha", "Zulu"]);
	assert.deepEqual(Array.from(page.summary.children, (item) => item.textContent), ["2 supported", "3 documented"]);
	page.filters[0].value = "Zulu";
	page.filters[0].listeners.input();
	assert.deepEqual(page.names(), ["Zulu"]);
	assert.deepEqual(Array.from(page.summary.children, (item) => item.textContent), ["1 of 2 supported", "3 documented"]);
	page.filters[0].value = "";
	page.filterSupport("unsupported");
	assert.deepEqual(page.names(), ["Beta"]);
	assert.deepEqual(Array.from(page.summary.children, (item) => item.textContent), ["1 unsupported", "3 documented"]);
	page.filterSupport("all");
	assert.deepEqual(page.names(), ["Alpha", "Beta", "Zulu"]);
	assert.deepEqual(Array.from(page.table.children, (row) => row.children[7].children[0].checked), [true, false, true]);
	assert.equal(page.table.children[1].children[7].children[0].disabled, true);
	assert.equal(page.table.children[0].children[7].title, undefined);
	assert.equal(page.table.children[1].children[7].title, "phase0 has no display profile for two-color MIP screens.");
	assert.deepEqual(Array.from(page.summary.children, (item) => item.textContent), ["3 shown", "3 documented"]);
	page.filters[0].value = "  BeTA  ";
	page.filters[0].listeners.input();
	assert.deepEqual(page.names(), ["Beta"]);
	assert.deepEqual(Array.from(page.summary.children, (item) => item.textContent), ["1 of 3 shown", "3 documented"]);
	page.filters[0].value = "";
	page.filters[5].value = "unknown";
	page.filters[5].listeners.change();
	assert.deepEqual(page.names(), ["Alpha"]);
	assert.equal(page.table.children[0].children[5].textContent, "Unknown");
});

test("sorting by support groups devices by their status", () => {
	const page = harness();
	page.filterSupport("all");
	page.buttons[7].listeners.click();
	assert.deepEqual(page.names(), ["Beta", "Alpha", "Zulu"]);
	page.buttons[7].listeners.click();
	assert.deepEqual(page.names(), ["Alpha", "Zulu", "Beta"]);
});

test("memory sorting keeps unknown values last in both directions", () => {
	const page = harness();
	page.filterSupport("all");
	const sort = page.buttons[5];
	sort.listeners.click();
	assert.deepEqual(page.names(), ["Beta", "Zulu", "Alpha"]);
	assert.equal(sort.attributes["aria-sort"], "ascending");
	sort.listeners.click();
	assert.deepEqual(page.names(), ["Zulu", "Beta", "Alpha"]);
	assert.equal(sort.attributes["aria-sort"], "descending");
});
