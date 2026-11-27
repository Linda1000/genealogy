#!/usr/bin/env node
// Uploads all the research source data (scans, transcriptions, research tables, GEDCOM, notes, working files) to
// the unreleased ("next") version of the Redivis dataset, so the project folder can hold code only.
// See tree/PRODUCTION_PLAN.md, "Phase 2b". The atlas tables themselves are handled by sync-redivis.mjs.
//
//   npm run sources:check    build the generated tables, count everything, upload nothing
//   npm run sources:upload   upload: tables are replaced; files already in a file table are skipped
//   npm run sources:verify   compare Redivis with the local files (counts, sizes, a sample byte for byte)
//
// Nothing local is changed or deleted.
import { execFileSync } from 'node:child_process';
import { mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { basename, join, relative, resolve, sep } from 'node:path';
import { DATASET, GENEALOGY, parseCsv } from './lib.mjs';

const mode = process.argv.includes('--verify') ? 'verify' : process.argv.includes('--dry-run') ? 'check' : 'upload';
const G = (...p) => resolve(GENEALOGY, ...p);
const SCANS_ROOT = G('skanoteka/data/id1196');
const BUILD = resolve(GENEALOGY, 'atlas/build/sources');

// ---- file listing helpers ------------------------------------------------------------------------------------------
function walk(dir) {
	const out = [];
	for (const e of readdirSync(dir, { withFileTypes: true })) {
		if (e.name === '.DS_Store' || e.name === '__pycache__') continue;
		const p = join(dir, e.name);
		if (e.isDirectory()) out.push(...walk(p));
		else if (e.isFile()) out.push(p);
	}
	return out;
}
const rel = (root, p) => relative(root, p).split(sep).join('/');
// [{path, name}] for the files under root matching keep(relPath)
const filesUnder = (root, keep = () => true) =>
	walk(root).map((p) => ({ path: p, name: rel(root, p) })).filter((f) => keep(f.name));

// ---- generated tables ------------------------------------------------------------------------------------------------
const csvCell = (v) => (/[",\n\r]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);
function writeCsv(path, header, rows) {
	writeFileSync(path, [header, ...rows].map((r) => r.map((c) => csvCell(String(c ?? ''))).join(',')).join('\n') + '\n');
}

function buildGenerated() {
	mkdirSync(BUILD, { recursive: true });
	// Every file Skanoteka lists, from the cached listing pages (reuses the downloader's parser)
	execFileSync('python3', ['-I', G('skanoteka/tools/catalog_listing.py'), join(SCANS_ROOT, '_cache'), join(BUILD, 'skanoteka_catalog_files.csv')], { stdio: 'inherit' });
	// All per-catalog transcriptions in one table, with the catalog file each row came from
	const dir = G('skanoteka/transcriptions/raw');
	let header;
	const rows = [];
	for (const f of readdirSync(dir).filter((f) => f.endsWith('.csv')).sort()) {
		const csv = parseCsv(readFileSync(join(dir, f), 'utf8'));
		header ??= csv.header;
		if (csv.header.join() !== header.join()) throw new Error(`${f}: different columns`);
		for (const r of csv.rows) rows.push([...r, f.replace(/\.csv$/, '')]);
	}
	writeCsv(join(BUILD, 'index_transcriptions.csv'), [...header, 'source_catalog'], rows);
	return { transcriptionCatalogs: readdirSync(dir).filter((f) => f.endsWith('.csv')).length };
}

// ---- what goes where -----------------------------------------------------------------------------------------------
const TABULAR = [
	{
		table: 'index_scan_manifest',
		file: G('skanoteka/data/id1196/manifest.csv'),
		description:
			'One row per downloaded index page scan (Lipno ev.-augsb. parish, Skanoteka collection 1196): unit, catalog, ' +
			'file, size and Skanoteka URLs. local_path is the file\'s path in the index_scans file table.',
	},
	{
		table: 'skanoteka_catalog_files',
		file: join(BUILD, 'skanoteka_catalog_files.csv'),
		description:
			'Every file Skanoteka lists for the Lipno ev.-augsb. collection (id 1196), per unit and catalog, in order: ' +
			'index pages (is_index, names starting Sk) and act scans. Built from the cached listing pages; it is the ' +
			'inventory used to download index pages and fetch acts.',
	},
	{
		table: 'index_transcriptions',
		file: join(BUILD, 'index_transcriptions.csv'),
		description:
			'The index transcriptions as written by the transcribers, one row per index entry, before merging. ' +
			'source_catalog is the catalog file (<unit>_kt<N>). lipno_index is built from this table (it adds the ' +
			'Cyrillic-to-family-spelling links in norm_source). Rules: SPEC.md in the code repository.',
	},
	{
		table: 'geneteka_sample',
		file: G('skanoteka/geneteka/sample_1808-1830.csv'),
		description: 'Records from Geneteka (geneteka.genealodzy.pl) for Lipno ev. 1808–1830, used to validate the transcriptions.',
	},
	{
		table: 'proposed_additions',
		file: G('tree/research/proposed_additions.csv'),
		description: 'Research: people and facts proposed for addition to the family tree, with evidence and confidence.',
	},
	{
		table: 'person_records',
		file: G('tree/research/person_records.csv'),
		description: 'Research: links between people in the tree and parish acts (unit, catalog, act, role).',
	},
	{
		table: 'kruger_births_1858_1880_acts',
		file: G('tree/research/kruger_births_1858_1880_acts.csv'),
		description: 'Research: Krüger birth acts 1858–1880 read in full (child, parents, ages, places, witnesses).',
	},
	{
		table: 'kruger_births_1858_1880_candidates',
		file: G('tree/research/kruger_births_1858_1880_candidates.csv'),
		description: 'Research: Krüger births 1858–1880 found in the index, the candidates for kruger_births_1858_1880_acts.',
	},
	{
		table: 'gazetteer',
		file: G('tree/places/gazetteer.csv'),
		description: 'Places in the research with coordinates (OpenStreetMap Nominatim), names found in the records and role.',
	},
];

const ARCHIVE_PATHS = [
	'skanoteka/transcriptions/validation_1808-1830.csv',
	'skanoteka/transcriptions/index_1810.csv',
	'skanoteka/transcriptions/index_1810_vs_geneteka.csv',
	'skanoteka/transcriptions/remaining_catalogs.txt',
	'skanoteka/transcriptions/alt_versions',
	'skanoteka/transcriptions/bakeoff',
	'skanoteka/transcriptions/partial_drafts',
	'skanoteka/geneteka/lipno_births_1810-1811.csv',
	'skanoteka/geneteka/lipno_deaths_1810-1811.csv',
	'skanoteka/data/id1196/_cache',
	'tree/places',
	'tree/viz/basemap_src',
	'lipno-genealogy-conversation.pdf',
];
const archiveFiles = () =>
	ARCHIVE_PATHS.flatMap((p) => (statSync(G(p)).isDirectory() ? filesUnder(G(p)).map((f) => f.path) : [G(p)]))
		.filter((p) => !p.endsWith(`${sep}gazetteer.csv`))
		.map((p) => ({ path: p, name: rel(GENEALOGY, p) }));

const FILE_TABLES = [
	{
		table: 'index_scans',
		files: () => filesUnder(SCANS_ROOT, (n) => n.endsWith('.jpg') && !n.includes('/acts/')),
		description:
			'Scans of the alphabetical index pages of the Lipno ev.-augsb. parish registers (Skanoteka collection 1196), ' +
			'named <unit>/kt<N>_<catalog>/<file> as downloaded. 1864/kt3_zgony/extra/ holds the deaths index page that ' +
			'Skanoteka files inside the last act scan.',
	},
	{
		table: 'act_scans',
		files: () => filesUnder(SCANS_ROOT, (n) => n.endsWith('.jpg') && n.includes('/acts/')),
		description:
			'Scans of individual parish acts fetched from Skanoteka, named <unit>/kt<N>_<catalog>/acts/<act or range>.jpg.',
	},
	{
		table: 'gedcom',
		files: () => readdirSync(G('tree')).filter((f) => f.endsWith('.ged')).map((f) => ({ path: G('tree', f), name: f })),
		description:
			'The family tree as GEDCOM: kruger24Nov.ged is the Gramps export; kruger24Nov_with_additions.ged has the ' +
			'research proposals merged in (new records @IKR###@/@FKR###@, citations to @S0129@).',
	},
	{
		table: 'notes',
		files: () => readdirSync(G('tree/research')).filter((f) => f.endsWith('.md')).map((f) => ({ path: G('tree/research', f), name: f })),
		description: 'Research write-ups (Markdown): the Karl Krüger findings and the tree validation report.',
	},
	{
		table: 'archive',
		files: archiveFiles,
		description:
			'Working files kept for reference, under their original project paths: transcription validation and model ' +
			'bake-off, partial drafts, Geneteka extracts, geocoding intermediates, the raw OpenStreetMap basemap source, ' +
			'the cached Skanoteka listing pages (parsed into skanoteka_catalog_files) and the research conversation.',
	},
];

// ---- run -----------------------------------------------------------------------------------------------------------
const gen = buildGenerated();
const fileSets = FILE_TABLES.map((t) => ({ ...t, list: t.files() }));
console.log(`Dataset: ${DATASET}:next  (${mode})`);
for (const t of TABULAR) {
	const n = parseCsv(readFileSync(t.file, 'utf8')).rows.length;
	t.rows = n;
	console.log(`  ${t.table.padEnd(36)} ${String(n).padStart(7)} rows`);
}
console.log(`  (index_transcriptions from ${gen.transcriptionCatalogs} catalog files)`);
for (const t of fileSets) {
	const bytes = t.list.reduce((n, f) => n + statSync(f.path).size, 0);
	t.bytes = bytes;
	console.log(`  ${t.table.padEnd(36)} ${String(t.list.length).padStart(7)} files  ${(bytes / 1e6).toFixed(1).padStart(7)} MB`);
	const dup = t.list.length - new Set(t.list.map((f) => f.name)).size;
	if (dup) throw new Error(`${t.table}: ${dup} duplicate names`);
}
if (mode === 'check') process.exit(0);

const redivis = (await import('redivis')).default;
await redivis.authorize();
const me = await redivis.currentUser().catch(() => null);
console.log(`Signed in to Redivis as ${me?.name ?? 'unknown'}`);
const dataset = mode === 'verify' ? redivis.dataset(`${DATASET}:next`) : await redivis.dataset(DATASET).createNextVersion({ ifNotExists: true });

if (mode === 'upload') {
	for (const t of TABULAR) {
		const table = dataset.table(t.table);
		const exists = await table.exists();
		if (exists) await table.update({ description: t.description, uploadMergeStrategy: 'replace' });
		else await table.create({ description: t.description, uploadMergeStrategy: 'replace' });
		process.stdout.write(`${exists ? 'Updating' : 'Created'} ${t.table}… `);
		const up = await table.upload(basename(t.file)).create(t.file, { type: 'delimited', hasHeaderRow: true, replaceOnConflict: true, removeOnFail: true });
		console.log(`${up.properties?.numRows ?? '?'} rows`);
	}
	for (const t of fileSets) {
		const table = dataset.table(t.table);
		const exists = await table.exists();
		if (exists) await table.update({ description: t.description, uploadMergeStrategy: 'append' });
		else await table.create({ description: t.description, uploadMergeStrategy: 'append', isFileIndex: true });
		const present = exists ? new Set((await table.listFiles()).map((f) => f.path)) : new Set();
		const todo = t.list.filter((f) => !present.has(f.name));
		process.stdout.write(`${exists ? 'Updating' : 'Created'} ${t.table}: ${present.size} there, adding ${todo.length}… `);
		let last = -1;
		const started = Date.now();
		if (todo.length) {
			await table.addFiles({
				files: todo,
				onProgress: ({ filesUploaded, totalFiles, bytesUploaded, totalBytes }) => {
					if (filesUploaded !== last && (filesUploaded % 100 === 0 || filesUploaded === totalFiles)) {
						last = filesUploaded;
						process.stdout.write(`${filesUploaded}/${totalFiles} (${(bytesUploaded / 1e6).toFixed(0)}/${(totalBytes / 1e6).toFixed(0)} MB) `);
					}
				},
			});
		}
		console.log(`done in ${Math.round((Date.now() - started) / 1000)} s`);
	}
	console.log(`\nUploaded to ${DATASET}:next. Not released. Nothing local was changed.`);
}

if (mode === 'verify') {
	const problems = [];
	for (const t of TABULAR) {
		const props = (await dataset.table(t.table).get()).properties;
		const n = Number(props?.numRows);
		console.log(`  ${t.table.padEnd(36)} ${String(n).padStart(7)} rows (local ${t.rows})`);
		if (n !== t.rows) problems.push(`${t.table}: ${n} rows, local ${t.rows}`);
	}
	for (const t of fileSets) {
		const remote = new Map((await dataset.table(t.table).listFiles()).map((f) => [f.path, f]));
		const missing = t.list.filter((f) => !remote.has(f.name));
		const sizeOff = t.list.filter((f) => remote.has(f.name) && remote.get(f.name).properties?.size != null && Number(remote.get(f.name).properties.size) !== statSync(f.path).size);
		// byte-compare a sample: first, last and a few spread through
		const idx = [...new Set([0, t.list.length - 1, ...[1, 2, 3].map((k) => Math.floor((k * t.list.length) / 4))])].filter((i) => i >= 0 && i < t.list.length);
		let same = 0;
		for (const i of idx) {
			const f = t.list[i];
			const r = remote.get(f.name);
			if (!r) continue;
			const bytes = Buffer.from(await r.read());
			if (bytes.equals(readFileSync(f.path))) same++;
			else problems.push(`${t.table}: ${f.name} differs`);
		}
		console.log(`  ${t.table.padEnd(36)} ${String(remote.size).padStart(7)} files (local ${t.list.length}); missing ${missing.length}; size mismatches ${sizeOff.length}; sample ${same}/${idx.length} identical`);
		if (missing.length) problems.push(`${t.table}: missing ${missing.slice(0, 5).map((f) => f.name).join(', ')}${missing.length > 5 ? '…' : ''}`);
		if (sizeOff.length) problems.push(`${t.table}: size differs for ${sizeOff.slice(0, 5).map((f) => f.name).join(', ')}`);
	}
	if (problems.length) {
		console.error(`\n${problems.length} problem(s):\n  ${problems.join('\n  ')}`);
		process.exit(1);
	}
	console.log(`\nEverything local is on ${DATASET}:next.`);
}
