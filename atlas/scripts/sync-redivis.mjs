#!/usr/bin/env node
// Uploads the atlas data to the unreleased ("next") version of the Redivis dataset. It never releases the version.
//
//   npm run data:check    build and check the tables, write them to build/tables/, upload nothing
//   npm run data:upload   the same, then upload: tables are replaced, scans that are already there are skipped
//
// The first run opens a browser to sign in to Redivis; the login is cached in ~/.redivis.
import { mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { TABLES, fromTables, toTables } from '../src/data-model.js';
import { BUILD_DIR, DATASET, SOURCES, compareData, loadData, parseCsv } from './lib.mjs';

const dryRun = process.argv.includes('--dry-run');

const INDEX_TABLE = {
	description:
		'Transcription of the alphabetical indexes to the Lipno Evangelical-Augsburg parish registers, 1808–1891 ' +
		'(births, marriages, deaths, banns), read from the Skanoteka scans (genealodzy.pl, id 1196). One row per index ' +
		'entry. Polish 1808–1867, Russian (Cyrillic) 1868 onwards.',
	variables: {
		unit: 'Skanoteka unit, e.g. 1810a, 1826',
		kt: 'Catalog number within the unit',
		catalog: 'urodzenia (births), malzenstwa (marriages), zgony (deaths) or zapowiedzi (banns)',
		image: 'Index scan, path relative to the Skanoteka unit folder (e.g. 1810a/kt1_urodzenia/SkU.jpg)',
		row: 'Running number as written in the index',
		surname_as_written: 'Surname exactly as written (groom for marriages/banns); Cyrillic from 1868',
		given_as_written: 'Given names exactly as written',
		surname_norm: 'Surname in the nominative, Polish letters; for Cyrillic, linked to the family\'s pre-1868 spelling where known (see norm_source)',
		given_norm: 'Given names in modern Polish form',
		spouse_surname_as_written: 'Marriages/banns: bride surname as written',
		spouse_given_as_written: 'Marriages/banns: bride given names as written',
		spouse_surname_norm: 'Marriages/banns: bride surname, nominative',
		spouse_given_norm: 'Marriages/banns: bride given names, nominative modern form',
		act_no: 'Act number',
		leaf_no: 'Leaf/page number, where the index has one',
		alt_readings: 'Other plausible readings, ;-separated',
		confidence: 'Transcription confidence for the row: high, medium or low',
		notes: 'Anything odd: crossed-out text, marginal notes, overwritten digits',
		norm_source: '"literal" = surname_norm is a plain transliteration; "linked:<x>" = mapped to a known pre-1868 spelling',
	},
};
const SCANS_TABLE = {
	description:
		'Scans of individual parish acts (Lipno Evangelical-Augsburg parish, from Skanoteka) linked to people in the ' +
		'atlas. File names are <unit>_kt<catalog>_<act or act range>.jpg; records.scan_file refers to them.',
};

// ---- build and check ---------------------------------------------------------------------------------------------
const data = loadData();
const tables = toTables(data);
const problems = [];

const ids = new Set(tables.people.map((p) => p.person_id));
const placeKeys = new Set(tables.places.map((p) => p.place_key));
if (ids.size !== tables.people.length) problems.push('duplicate person_id');
for (const e of tables.events) {
	if (!ids.has(e.person_id)) problems.push(`event ${e.event_id}: unknown person`);
	if (e.with_person_id && !ids.has(e.with_person_id)) problems.push(`event ${e.event_id}: unknown spouse ${e.with_person_id}`);
	if (e.place_key && !placeKeys.has(e.place_key)) problems.push(`event ${e.event_id}: unknown place ${e.place_key}`);
}
for (const r of tables.relationships) {
	if (!ids.has(r.person_id) || !ids.has(r.related_id)) problems.push(`relationship ${r.kind} ${r.person_id}→${r.related_id}: unknown person`);
}
const scanFiles = new Set(readdirSync(SOURCES.scans).filter((f) => /\.jpe?g$/i.test(f)));
const referencedScans = new Set(tables.records.map((r) => r.scan_file).filter(Boolean));
for (const f of referencedScans) if (!scanFiles.has(f)) problems.push(`records refer to missing scan ${f}`);
const unreferenced = [...scanFiles].filter((f) => !referencedScans.has(f));

const roundTrip = compareData(data, fromTables(tables));
for (const d of roundTrip) problems.push(`round trip: ${d}`);

const index = parseCsv(readFileSync(SOURCES.index, 'utf8'));
const indexCols = Object.keys(INDEX_TABLE.variables);
if (index.header.join(',') !== indexCols.join(',')) problems.push(`index columns changed: ${index.header.join(',')}`);
const jagged = index.rows.filter((r) => r.length !== index.header.length).length;
if (jagged) problems.push(`index: ${jagged} rows with the wrong number of columns`);

mkdirSync(BUILD_DIR, { recursive: true });
for (const [name, rows] of Object.entries(tables)) {
	writeFileSync(join(BUILD_DIR, `${name}.jsonl`), rows.map((r) => JSON.stringify(r)).join('\n') + '\n');
}

console.log(`Dataset: ${DATASET}:next${dryRun ? ' (dry run: nothing is uploaded)' : ''}`);
for (const [name, rows] of Object.entries(tables)) console.log(`  ${name.padEnd(14)} ${String(rows.length).padStart(6)} rows`);
console.log(`  ${'lipno_index'.padEnd(14)} ${String(index.rows.length).padStart(6)} rows`);
const scanBytes = [...referencedScans].reduce((n, f) => n + statSync(join(SOURCES.scans, f)).size, 0);
console.log(`  ${'scans'.padEnd(14)} ${String(referencedScans.size).padStart(6)} files (${(scanBytes / 1e6).toFixed(1)} MB)`);
if (unreferenced.length) console.log(`  (not uploaded, no record refers to them: ${unreferenced.join(', ')})`);
console.log(`Tables written to ${BUILD_DIR}`);

if (problems.length) {
	console.error(`\n${problems.length} problem(s):\n  ${problems.slice(0, 30).join('\n  ')}`);
	process.exit(1);
}
console.log('Checks passed: ids and places resolve, every referenced scan exists, the tables rebuild data.json exactly.');
if (dryRun) process.exit(0);

// ---- upload ------------------------------------------------------------------------------------------------------
const redivis = (await import('redivis')).default;
// Sign in up front: the dataset is private, and an anonymous request just gets "not found" rather than a login prompt
await redivis.authorize();
const me = await redivis.currentUser().catch(() => null);
console.log(`Signed in to Redivis as ${me?.name ?? me?.properties?.userName ?? 'unknown'}`);
const dataset = await redivis.dataset(DATASET).createNextVersion({ ifNotExists: true });

async function ensureTable(name, { description, isFileIndex = false }) {
	const table = dataset.table(name);
	// Tabular tables are replaced on each upload; file tables keep earlier files (new scans are added)
	const uploadMergeStrategy = isFileIndex ? 'append' : 'replace';
	if (await table.exists()) {
		await table.update({ description, uploadMergeStrategy });
		return { table, created: false };
	}
	await table.create({ description, uploadMergeStrategy, isFileIndex });
	return { table, created: true };
}

const metadataFor = (vars) => Object.fromEntries(Object.entries(vars).map(([k, description]) => [k, { description }]));

for (const [name, rows] of Object.entries(tables)) {
	const { table, created } = await ensureTable(name, TABLES[name]);
	process.stdout.write(`${created ? 'Created' : 'Updating'} ${name}… `);
	// redivis-js sends an array of rows as newline-delimited JSON (type "jsonl")
	const upload = await table.upload(`${name}.jsonl`).create(rows, {
		replaceOnConflict: true,
		removeOnFail: true,
		metadata: metadataFor(TABLES[name].variables),
	});
	console.log(`${upload.properties?.numRows ?? '?'} rows`);
}

{
	const { table, created } = await ensureTable('lipno_index', INDEX_TABLE);
	process.stdout.write(`${created ? 'Created' : 'Updating'} lipno_index… `);
	const upload = await table.upload('lipno_index.csv').create(SOURCES.index, {
		type: 'delimited',
		hasHeaderRow: true,
		replaceOnConflict: true,
		removeOnFail: true,
		metadata: metadataFor(INDEX_TABLE.variables),
	});
	console.log(`${upload.properties?.numRows ?? '?'} rows`);
}

{
	const { table, created } = await ensureTable('scans', { ...SCANS_TABLE, isFileIndex: true });
	const present = created ? new Set() : new Set((await table.listFiles()).map((f) => f.name ?? f.properties?.name));
	const todo = [...referencedScans].filter((f) => !present.has(f)).sort();
	process.stdout.write(`${created ? 'Created' : 'Updating'} scans: ${present.size} already there, adding ${todo.length}… `);
	if (todo.length) {
		let last = 0;
		await table.addFiles({
			files: todo.map((f) => ({ path: join(SOURCES.scans, f), name: f })),
			onProgress: ({ filesUploaded, totalFiles }) => {
				if (filesUploaded !== last) process.stdout.write(`${(last = filesUploaded)}/${totalFiles} `);
			},
		});
	}
	console.log('done');
}

console.log(`\nUploaded to ${DATASET}:next. Not released: review it on Redivis, then release when ready.`);
