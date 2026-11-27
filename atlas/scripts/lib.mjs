// Shared helpers for the Redivis scripts: source paths, dataset reference, loading and comparing data.
import { readFileSync, existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const ATLAS = resolve(dirname(fileURLToPath(import.meta.url)), '..');
export const GENEALOGY = resolve(ATLAS, '..');

// The dataset the atlas reads from. Uploads always go to its unreleased "next" version.
export const DATASET = process.env.ATLAS_DATASET || 'ianmathews91.genealogy:9xa0';

// The data is not in the repository: it lives on Redivis, and the tools work on a local working copy of it laid
// out like the project folders, $GENEALOGY_DATA or <repo>/.data (npm run data:pull fills it).
export const DATA = resolve(process.env.GENEALOGY_DATA || resolve(GENEALOGY, '.data'));

export const SOURCES = {
	data: process.env.ATLAS_DATA_JSON || resolve(DATA, 'tree/viz/data.json'),
	scans: process.env.ATLAS_SCANS_DIR || resolve(DATA, 'skanoteka/data/id1196'),
	index: process.env.ATLAS_INDEX_CSV || resolve(DATA, 'skanoteka/transcriptions/index_all.csv'),
};

export const BUILD_DIR = resolve(ATLAS, 'build/tables');

export function loadData() {
	for (const [k, p] of Object.entries(SOURCES)) if (!existsSync(p)) throw new Error(`Missing ${k} source: ${p}`);
	return JSON.parse(readFileSync(SOURCES.data, 'utf8'));
}

/** Minimal RFC 4180 CSV parser (quoted fields, doubled quotes, newlines inside quotes). Returns {header, rows}. */
export function parseCsv(text) {
	const out = [];
	let row = [];
	let field = '';
	let q = false;
	for (let i = 0; i < text.length; i++) {
		const c = text[i];
		if (q) {
			if (c === '"' && text[i + 1] === '"') (field += '"'), i++;
			else if (c === '"') q = false;
			else field += c;
		} else if (c === '"') q = true;
		else if (c === ',') row.push(field), (field = '');
		else if (c === '\n' || c === '\r') {
			if (c === '\r' && text[i + 1] === '\n') i++;
			row.push(field), out.push(row), (row = []), (field = '');
		} else field += c;
	}
	if (field || row.length) row.push(field), out.push(row);
	const [header, ...rows] = out.filter((r) => r.length > 1 || r[0] !== '');
	return { header, rows };
}

/**
 * Compares two {people, places} objects. Children and spouses are compared as sets (their order isn't stored);
 * everything else must match exactly. Returns a list of differences (empty when equal).
 */
export function compareData(expected, actual, limit = 20) {
	const diffs = [];
	const norm = (d) => ({
		places: d.places,
		people: Object.fromEntries(
			d.people.map((p) => [p.id, { ...p, children: [...p.children].sort(), spouses: [...p.spouses].sort() }]),
		),
	});
	// "", null and a missing key all mean "empty" to the page, and Redivis stores all three as null
	const empty = (v) => v === undefined || v === null || v === '';
	const walk = (a, b, path) => {
		if (diffs.length >= limit) return;
		if (a === b || (empty(a) && empty(b))) return;
		if (typeof a !== typeof b || a === null || b === null || typeof a !== 'object' || Array.isArray(a) !== Array.isArray(b)) {
			diffs.push(`${path}: expected ${JSON.stringify(a)}, got ${JSON.stringify(b)}`);
			return;
		}
		const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
		for (const k of keys) walk(a[k], b[k], `${path}.${k}`);
	};
	walk(norm(expected), norm(actual), '$');
	return diffs;
}
