#!/usr/bin/env node
// Uploads the atlas data to the unreleased ("next") version of the Redivis dataset. It never releases the version.
//
//   npm run data:check    build and check the tables, write them to build/tables/, upload nothing
//   npm run data:upload   the same, then upload (tables are replaced) and check the scans are in act_scans
//
// The first run opens a browser to sign in to Redivis; the login is cached in ~/.redivis.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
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
// Scans are the original act scans, by their path in the act_scans table (uploaded by upload-sources.mjs)
const referencedScans = new Set(tables.records.map((r) => r.scan_file).filter(Boolean));
for (const f of referencedScans) if (!existsSync(join(SOURCES.scans, f))) problems.push(`records refer to missing scan ${f}`);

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
console.log(`  (records refer to ${referencedScans.size} act scans; they are uploaded with the sources, not here)`);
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
	// The page shows scans from act_scans, so every scan a record refers to must be there
	const present = new Set((await dataset.table('act_scans').listFiles()).map((f) => f.path));
	const missing = [...referencedScans].filter((f) => !present.has(f));
	if (missing.length) {
		console.error(`Not in act_scans (run npm run sources:upload): ${missing.join(', ')}`);
		process.exit(1);
	}
	console.log(`act_scans has all ${referencedScans.size} scans the records refer to`);
}

console.log(`\nUploaded to ${DATASET}:next. Not released: review it on Redivis, then release when ready.`);
