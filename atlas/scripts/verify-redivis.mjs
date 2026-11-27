#!/usr/bin/env node
// Reads the atlas tables back from Redivis, rebuilds the page's data the way the page will, and compares it with
// the local data.json; also checks the index row count and that every referenced scan is in the act_scans table.
//
//   npm run data:verify              checks the unreleased next version
//   npm run data:verify -- current   checks the current release
import { readFileSync } from 'node:fs';
import redivis from 'redivis';
import { fromTables, toTables } from '../src/data-model.js';
import { DATASET, SOURCES, compareData, loadData, parseCsv } from './lib.mjs';

await redivis.authorize(); // the dataset is private
const version = process.argv[2] || 'next';
const dataset = redivis.dataset(`${DATASET}:${version}`);
const local = loadData();
const localTables = toTables(local);

const names = ['people', 'events', 'relationships', 'records', 'places'];
const remote = Object.fromEntries(
	await Promise.all(names.map(async (n) => [n, await dataset.table(n).toRowsArray()])),
);
const problems = [];
for (const n of names) {
	const msg = `${n.padEnd(14)} ${String(remote[n].length).padStart(6)} rows (local ${localTables[n].length})`;
	console.log(`  ${msg}`);
	if (remote[n].length !== localTables[n].length) problems.push(`${n}: row count differs`);
}

const diffs = compareData(local, fromTables(remote));
for (const d of diffs) problems.push(`data: ${d}`);

const indexRows = parseCsv(readFileSync(SOURCES.index, 'utf8')).rows.length;
const indexProps = await dataset.table('lipno_index').get();
const remoteIndexRows = Number(indexProps.properties?.numRows ?? indexProps.numRows);
console.log(`  ${'lipno_index'.padEnd(14)} ${String(remoteIndexRows).padStart(6)} rows (local ${indexRows})`);
if (remoteIndexRows !== indexRows) problems.push('lipno_index: row count differs');

const files = new Set((await dataset.table('act_scans').listFiles()).map((f) => f.path));
const wanted = new Set(localTables.records.map((r) => r.scan_file).filter(Boolean));
const missing = [...wanted].filter((f) => !files.has(f));
console.log(`  ${'act_scans'.padEnd(14)} ${String(files.size).padStart(6)} files (${wanted.size} referenced, ${missing.length} missing)`);
if (missing.length) problems.push(`scans missing: ${missing.join(', ')}`);

if (problems.length) {
	console.error(`\n${problems.length} problem(s):\n  ${problems.join('\n  ')}`);
	process.exit(1);
}
console.log(`\n${DATASET}:${version} matches the local data.`);
