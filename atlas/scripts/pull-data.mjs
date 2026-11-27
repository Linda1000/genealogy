#!/usr/bin/env node
// Fills the local working copy of the data (.data/, or $GENEALOGY_DATA) from the Redivis dataset, laid out like the
// project folders so the research tools find their files where they always have (see layout.mjs).
//
//   npm run data:pull                      the tables, the GEDCOM, the act scans and the tools' working files
//   npm run data:pull -- scans 1870 1871/kt1_urodzenia    index and act scans under these paths (any prefix)
//   npm run data:pull -- archive [prefix…]  working files from the archive table (by original project path)
//   npm run data:pull -- notes | all
//   … -- --version current                 read the latest release instead of the next version
//
// Tables are always rewritten from Redivis (push your local changes first: npm run data:push). Files whose local
// copy already matches (same MD5) are not downloaded again.
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { CSV_TABLES, D, DEFAULT_FILES, FILE_TABLES, PULL_ONLY, TRANSCRIPTIONS } from './layout.mjs';
import { DATA, DATASET } from './lib.mjs';

const args = process.argv.slice(2);
const vi = args.indexOf('--version');
const version = vi >= 0 ? args.splice(vi, 2)[1] : 'next';
const [what = 'default', ...prefixes] = args;

const redivis = (await import('redivis')).default;
await redivis.authorize();
const dataset = redivis.dataset(`${DATASET}:${version}`);
console.log(`Pulling ${DATASET}:${version} into ${DATA}`);

const csvCell = (v) => (/[",\n\r]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);
const cell = (v) => (v == null ? '' : typeof v === 'object' && 'toString' in v ? v.toString() : String(v));
function writeCsv(path, header, rows) {
	mkdirSync(dirname(path), { recursive: true });
	writeFileSync(path, [header, ...rows.map((r) => header.map((h) => cell(r[h])))].map((r) => r.map(csvCell).join(',')).join('\r\n') + '\r\n');
}
async function columns(table) {
	return (await table.listVariables()).map((v) => v.name);
}

async function pullTables() {
	for (const t of [...CSV_TABLES, ...PULL_ONLY]) {
		const table = dataset.table(t.table);
		if (!(await table.exists())) {
			console.log(`  ${t.table}: not on Redivis, skipped`);
			continue;
		}
		const cols = (await columns(table)).filter((c) => c !== 'source_row');
		const rows = await table.toRowsArray();
		if (rows.length && 'source_row' in rows[0]) rows.sort((a, b) => Number(a.source_row) - Number(b.source_row));
		writeCsv(D(t.path), cols, rows);
		console.log(`  ${t.table.padEnd(36)} ${String(rows.length).padStart(7)} rows → ${t.path}`);
	}
	// The per-catalog transcription files
	const table = dataset.table(TRANSCRIPTIONS.table);
	const cols = (await columns(table)).filter((c) => c !== 'source_row' && c !== 'source_catalog');
	const byCatalog = new Map();
	for (const r of await table.toRowsArray()) {
		if (!byCatalog.has(r.source_catalog)) byCatalog.set(r.source_catalog, []);
		byCatalog.get(r.source_catalog).push(r);
	}
	let n = 0;
	for (const [cat, rows] of byCatalog) {
		rows.sort((a, b) => Number(a.source_row) - Number(b.source_row));
		writeCsv(D(TRANSCRIPTIONS.dir, `${cat}.csv`), cols, rows);
		n += rows.length;
	}
	console.log(`  ${TRANSCRIPTIONS.table.padEnd(36)} ${String(n).padStart(7)} rows → ${TRANSCRIPTIONS.dir}/ (${byCatalog.size} catalog files)`);
}

const md5 = (p) => createHash('md5').update(readFileSync(p)).digest('base64');
async function pullFiles(tableName, prefixList) {
	const ft = FILE_TABLES.find((t) => t.table === tableName);
	const table = dataset.table(tableName);
	if (!(await table.exists())) return console.log(`  ${tableName}: not on Redivis, skipped`);
	const files = (await table.listFiles()).filter((f) => !prefixList?.length || prefixList.some((p) => f.path.startsWith(p)));
	let got = 0;
	let kept = 0;
	let bytes = 0;
	for (const f of files) {
		const local = D(ft.root, f.path);
		if (existsSync(local) && md5(local) === f.properties?.md5_hash) {
			kept++;
			continue;
		}
		mkdirSync(dirname(local), { recursive: true });
		const data = Buffer.from(await f.read());
		writeFileSync(local, data);
		got++;
		bytes += data.length;
		if (got % 100 === 0) process.stdout.write(`    ${got}/${files.length}…\n`);
	}
	console.log(`  ${tableName.padEnd(36)} ${String(files.length).padStart(7)} files${prefixList?.length ? ` under ${prefixList.join(', ')}` : ''}: ${got} downloaded (${(bytes / 1e6).toFixed(1)} MB), ${kept} already up to date`);
}

if (what === 'default' || what === 'all') {
	await pullTables();
	for (const f of what === 'all' ? FILE_TABLES.map((t) => ({ table: t.table })) : DEFAULT_FILES) await pullFiles(f.table, f.prefixes);
} else if (what === 'tables') await pullTables();
else if (what === 'scans') {
	if (!prefixes.length) throw new Error('Say which scans, e.g.: npm run data:pull -- scans 1870 1871/kt1_urodzenia');
	await pullFiles('index_scans', prefixes);
	await pullFiles('act_scans', prefixes);
} else if (what === 'archive') await pullFiles('archive', prefixes);
else if (FILE_TABLES.some((t) => t.table === what)) await pullFiles(what, prefixes);
else throw new Error(`Unknown: ${what}. Use tables, scans <prefix…>, archive [prefix…], notes, gedcom, act_scans, index_scans or all.`);
console.log('Done.');
