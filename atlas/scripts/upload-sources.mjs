#!/usr/bin/env node
// Uploads the research source data from the local working copy (.data/, see layout.mjs) to the unreleased ("next")
// version of the Redivis dataset: transcriptions, research tables, GEDCOM, scans and working files. The atlas tables
// themselves are pushed by sync-redivis.mjs. `npm run data:push` runs both.
//
//   npm run sources:check    count what would be uploaded; upload nothing
//   npm run sources:upload   upload: tables are replaced, new files are added (files already there are skipped)
//   npm run sources:verify   compare Redivis with the local copy (row counts; every local file by MD5)
//
// Only what is in the local copy is uploaded: a table whose file isn't there is skipped, not emptied. A table is
// not replaced by one with fewer rows unless --allow-shrink is given (a guard against pushing a partial copy).
// Nothing local is changed.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { CATALOG_LISTING, CSV_TABLES, D, FILE_TABLES, TRANSCRIPTIONS, localFiles } from './layout.mjs';
import { DATA, DATASET, GENEALOGY, parseCsv } from './lib.mjs';

const args = process.argv.slice(2);
const mode = args.includes('--verify') ? 'verify' : args.includes('--dry-run') ? 'check' : 'upload';
const allowShrink = args.includes('--allow-shrink');
// --verify --version current checks the release instead of next (uploads always go to next)
const version = mode === 'verify' && args.includes('--version') ? args[args.indexOf('--version') + 1] : 'next';
const BUILD = resolve(GENEALOGY, 'atlas/build/sources');

const csvCell = (v) => (/[",\n\r]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);
const writeCsv = (path, header, rows) =>
	writeFileSync(path, [header, ...rows].map((r) => r.map((c) => csvCell(String(c ?? ''))).join(',')).join('\r\n') + '\r\n');

// ---- the tables to upload, as CSV files with source_row (and source_catalog) added ---------------------------------
mkdirSync(BUILD, { recursive: true });
const uploads = []; // {table, description, file, rows}
const skipped = [];

for (const t of CSV_TABLES) {
	const src = D(t.path);
	if (!existsSync(src)) {
		skipped.push(`${t.table} (no ${t.path})`);
		continue;
	}
	const { header, rows } = parseCsv(readFileSync(src, 'utf8'));
	const file = join(BUILD, `${t.table}.csv`);
	writeCsv(file, [...header, 'source_row'], rows.map((r, i) => [...r, i + 1]));
	uploads.push({ ...t, file, rows: rows.length });
}

{
	const dir = D(TRANSCRIPTIONS.dir);
	const catalogs = existsSync(dir) ? readdirSync(dir).filter((f) => f.endsWith('.csv')).sort() : [];
	if (!catalogs.length) skipped.push(`${TRANSCRIPTIONS.table} (no ${TRANSCRIPTIONS.dir}/)`);
	else {
		let header;
		const rows = [];
		for (const f of catalogs) {
			const csv = parseCsv(readFileSync(join(dir, f), 'utf8'));
			header ??= csv.header;
			if (csv.header.join() !== header.join()) throw new Error(`${f}: different columns from the other catalogs`);
			csv.rows.forEach((r, i) => rows.push([...r, f.replace(/\.csv$/, ''), i + 1]));
		}
		const file = join(BUILD, `${TRANSCRIPTIONS.table}.csv`);
		writeCsv(file, [...header, 'source_catalog', 'source_row'], rows);
		uploads.push({ ...TRANSCRIPTIONS, file, rows: rows.length, catalogs: catalogs.length });
	}
}

{
	const cache = D(CATALOG_LISTING.cache);
	if (!existsSync(cache)) skipped.push(`${CATALOG_LISTING.table} (no ${CATALOG_LISTING.cache}/)`);
	else {
		const file = join(BUILD, `${CATALOG_LISTING.table}.csv`);
		execFileSync('python3', ['-I', resolve(GENEALOGY, 'skanoteka/tools/catalog_listing.py'), cache, file], { stdio: ['ignore', 'ignore', 'inherit'] });
		uploads.push({ ...CATALOG_LISTING, file, rows: parseCsv(readFileSync(file, 'utf8')).rows.length });
	}
}

const fileSets = FILE_TABLES.map((t) => ({ ...t, list: localFiles(t) }));
const md5 = (p) => createHash('md5').update(readFileSync(p)).digest('base64');

console.log(`Data: ${DATA}\nDataset: ${DATASET}:${version}  (${mode})`);
for (const u of uploads) console.log(`  ${u.table.padEnd(36)} ${String(u.rows).padStart(7)} rows${u.catalogs ? ` (from ${u.catalogs} catalog files)` : ''}`);
for (const t of fileSets) console.log(`  ${t.table.padEnd(36)} ${String(t.list.length).padStart(7)} local files`);
if (skipped.length) console.log(`  not in the local copy, skipped: ${skipped.join('; ')}`);
if (mode === 'check') process.exit(0);

// ---- Redivis ---------------------------------------------------------------------------------------------------------
const redivis = (await import('redivis')).default;
await redivis.authorize();
const me = await redivis.currentUser().catch(() => null);
console.log(`Signed in to Redivis as ${me?.name ?? 'unknown'}`);
const dataset = mode === 'verify' ? redivis.dataset(`${DATASET}:${version}`) : await redivis.dataset(DATASET).createNextVersion({ ifNotExists: true });
const remoteRows = async (table) => ((await table.exists()) ? Number((await table.get()).properties?.numRows) : null);
const remoteFiles = async (table) => ((await table.exists()) ? new Map((await table.listFiles()).map((f) => [f.path, f])) : new Map());
const problems = [];

// Each table holds exactly one upload, named <table>.csv. Uploads to the same draft version add up (the "replace"
// strategy only replaces the previous version's data), so an upload under any other name, e.g. from an earlier run
// that named it after its file, would double the rows: remove those first.
async function removeOtherUploads(table, keep) {
	if (!(await table.exists())) return [];
	const others = (await table.listUploads()).filter((up) => up.name !== keep);
	for (const up of others) await up.delete();
	return others.map((up) => up.name);
}

for (const u of uploads) {
	const table = dataset.table(u.table);
	if (mode === 'upload') {
		const removed = await removeOtherUploads(table, `${u.table}.csv`);
		if (removed.length) console.log(`  ${u.table}: removed earlier upload(s) ${removed.join(', ')}`);
	}
	const before = await remoteRows(table);
	if (mode === 'verify') {
		console.log(`  ${u.table.padEnd(36)} ${String(before).padStart(7)} rows (local ${u.rows})`);
		if (before !== u.rows) problems.push(`${u.table}: ${before} rows on Redivis, ${u.rows} local`);
		continue;
	}
	if (before != null && u.rows < before && !allowShrink) {
		problems.push(`${u.table}: not uploaded, it would shrink from ${before} to ${u.rows} rows (use --allow-shrink if that is intended)`);
		continue;
	}
	if (before == null) await table.create({ description: u.description, uploadMergeStrategy: 'replace' });
	else await table.update({ description: u.description, uploadMergeStrategy: 'replace' });
	const up = await table.upload(`${u.table}.csv`).create(u.file, { type: 'delimited', hasHeaderRow: true, replaceOnConflict: true, removeOnFail: true });
	console.log(`  ${u.table.padEnd(36)} ${String(up.properties?.numRows ?? '?').padStart(7)} rows (was ${before ?? 'new'})`);
}

for (const t of fileSets) {
	const table = dataset.table(t.table);
	const remote = await remoteFiles(table);
	const changed = t.list.filter((f) => remote.has(f.name) && remote.get(f.name).properties?.md5_hash !== md5(f.path));
	const todo = t.list.filter((f) => !remote.has(f.name));
	if (mode === 'verify') {
		console.log(`  ${t.table.padEnd(36)} ${String(remote.size).padStart(7)} files on Redivis; local ${t.list.length}: ${t.list.length - todo.length - changed.length} identical, ${changed.length} different, ${todo.length} only local`);
		if (todo.length || changed.length) problems.push(`${t.table}: ${todo.length} local files not on Redivis, ${changed.length} differ (e.g. ${[...todo, ...changed].slice(0, 3).map((f) => f.name).join(', ')})`);
		continue;
	}
	if (changed.length) problems.push(`${t.table}: ${changed.length} files changed locally but are already on Redivis and were not replaced (file tables only add): ${changed.slice(0, 5).map((f) => f.name).join(', ')}`);
	if (!remote.size && !(await table.exists())) await table.create({ description: t.description, uploadMergeStrategy: 'append', isFileIndex: true });
	// (setting uploadMergeStrategy on an existing file table returns a 500 from the API; file tables only add anyway)
	else await table.update({ description: t.description });
	process.stdout.write(`  ${t.table.padEnd(36)} ${String(remote.size).padStart(7)} files there, adding ${todo.length}`);
	if (todo.length) {
		let last = -1;
		await table.addFiles({
			files: todo,
			onProgress: ({ filesUploaded, totalFiles }) => {
				if (filesUploaded !== last && (filesUploaded % 200 === 0 || filesUploaded === totalFiles)) {
					last = filesUploaded;
					process.stdout.write(` ${filesUploaded}/${totalFiles}`);
				}
			},
		});
	}
	console.log('');
}

if (problems.length) {
	console.error(`\n${problems.length} problem(s):\n  ${problems.join('\n  ')}`);
	process.exit(1);
}
console.log(mode === 'verify' ? `\nThe local copy matches ${DATASET}:${version}.` : `\nUploaded to ${DATASET}:next. Not released.`);
