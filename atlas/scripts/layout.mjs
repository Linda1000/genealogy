// Where each Redivis table lives in the local working copy of the data (.data/ by default), so that the research
// tools (skanoteka/tools, tree/tools) find their files where they always have. Used by pull-data.mjs (Redivis →
// .data) and upload-sources.mjs (.data → Redivis). The atlas tables (people, events, …, lipno_index) are pushed by
// sync-redivis.mjs from tree/viz/data.json; lipno_index is pulled here because the tools read it.
import { readdirSync, statSync } from 'node:fs';
import { join, relative, resolve, sep } from 'node:path';
import { DATA } from './lib.mjs';

export const D = (...p) => resolve(DATA, ...p);
export const SCANS_ROOT = D('skanoteka/data/id1196');

// CSV tables: local file (relative to DATA) ⇄ table. Uploads add a source_row column (the row's position in the
// file) so that a pull writes the rows back in the same order.
export const CSV_TABLES = [
	{
		table: 'index_scan_manifest',
		path: 'skanoteka/data/id1196/manifest.csv',
		description:
			'One row per downloaded index page scan (Lipno ev.-augsb. parish, Skanoteka collection 1196): unit, catalog, ' +
			'file, size and Skanoteka URLs. local_path is the file\'s path in the index_scans file table.',
	},
	{
		table: 'geneteka_sample',
		path: 'skanoteka/geneteka/sample_1808-1830.csv',
		description: 'Records from Geneteka (geneteka.genealodzy.pl) for Lipno ev. 1808–1830, used to validate the transcriptions.',
	},
	{
		table: 'proposed_additions',
		path: 'tree/research/proposed_additions.csv',
		description: 'Research: people and facts proposed for addition to the family tree, with evidence and confidence.',
	},
	{
		table: 'person_records',
		path: 'tree/research/person_records.csv',
		description: 'Research: links between people in the tree and parish acts (unit, catalog, act, role).',
	},
	{
		table: 'kruger_births_1858_1880_acts',
		path: 'tree/research/kruger_births_1858_1880_acts.csv',
		description: 'Research: Krüger birth acts 1858–1880 read in full (child, parents, ages, places, witnesses).',
	},
	{
		table: 'kruger_births_1858_1880_candidates',
		path: 'tree/research/kruger_births_1858_1880_candidates.csv',
		description: 'Research: Krüger births 1858–1880 found in the index, the candidates for kruger_births_1858_1880_acts.',
	},
	{
		table: 'gazetteer',
		path: 'tree/places/gazetteer.csv',
		description: 'Places in the research with coordinates (OpenStreetMap Nominatim), names found in the records and role.',
	},
];

// The transcribers' per-catalog files ⇄ one table, with source_catalog (<unit>_kt<N>) and source_row
export const TRANSCRIPTIONS = {
	table: 'index_transcriptions',
	dir: 'skanoteka/transcriptions/raw',
	description:
		'The index transcriptions as written by the transcribers, one row per index entry, before merging. ' +
		'source_catalog is the catalog file (<unit>_kt<N>) and source_row the row\'s position in it. lipno_index is ' +
		'built from this table by merge_and_compare.py (it adds the Cyrillic-to-family-spelling links in norm_source). ' +
		'Rules: skanoteka/transcriptions/SPEC.md in the code repository.',
};

// Pulled only (pushed by sync-redivis.mjs)
export const PULL_ONLY = [{ table: 'lipno_index', path: 'skanoteka/transcriptions/index_all.csv' }];

// Built from the cached Skanoteka listing pages; pushed only
export const CATALOG_LISTING = {
	table: 'skanoteka_catalog_files',
	cache: 'skanoteka/data/id1196/_cache',
	description:
		'Every file Skanoteka lists for the Lipno ev.-augsb. collection (id 1196), per unit and catalog, in order: ' +
		'index pages (is_index, names starting Sk) and act scans. Built from the cached listing pages; it is the ' +
		'inventory used to download index pages and fetch acts.',
};

// File tables: a file's name in the table is its path below `root` (relative to DATA)
export const FILE_TABLES = [
	{
		table: 'index_scans',
		root: 'skanoteka/data/id1196',
		keep: (n) => n.endsWith('.jpg') && !n.includes('/acts/'),
		description:
			'Scans of the alphabetical index pages of the Lipno ev.-augsb. parish registers (Skanoteka collection 1196), ' +
			'named <unit>/kt<N>_<catalog>/<file> as downloaded. 1864/kt3_zgony/extra/ holds the deaths index page that ' +
			'Skanoteka files inside the last act scan.',
	},
	{
		table: 'act_scans',
		root: 'skanoteka/data/id1196',
		keep: (n) => n.endsWith('.jpg') && n.includes('/acts/'),
		description:
			'Scans of individual parish acts fetched from Skanoteka, named <unit>/kt<N>_<catalog>/acts/<act or range>.jpg. ' +
			'records.scan_file refers to them.',
	},
	{
		table: 'gedcom',
		root: 'tree',
		keep: (n) => n.endsWith('.ged') && !n.includes('/'),
		description:
			'The family tree as GEDCOM: kruger24Nov.ged is the Gramps export; kruger24Nov_with_additions.ged has the ' +
			'research proposals merged in (new records @IKR###@/@FKR###@, citations to @S0129@).',
	},
	{
		table: 'notes',
		root: 'tree/research',
		keep: (n) => n.endsWith('.md') && !n.includes('/'),
		description: 'Research write-ups (Markdown): the Karl Krüger findings and the tree validation report.',
	},
	{
		table: 'archive',
		root: '.',
		// Working files under their original project paths
		keep: (n) =>
			[
				'skanoteka/transcriptions/validation_1808-1830.csv',
				'skanoteka/transcriptions/index_1810.csv',
				'skanoteka/transcriptions/index_1810_vs_geneteka.csv',
				'skanoteka/transcriptions/remaining_catalogs.txt',
				'skanoteka/geneteka/lipno_births_1810-1811.csv',
				'skanoteka/geneteka/lipno_deaths_1810-1811.csv',
				'lipno-genealogy-conversation.pdf',
				'skanoteka/download.log',
				'skanoteka/data_test.log',
			].includes(n) ||
			['skanoteka/transcriptions/alt_versions/', 'skanoteka/transcriptions/bakeoff/', 'skanoteka/transcriptions/partial_drafts/',
				'skanoteka/data/id1196/_cache/', 'tree/viz/basemap_src/'].some((p) => n.startsWith(p)) ||
			(n.startsWith('tree/places/') && n !== 'tree/places/gazetteer.csv'),
		description:
			'Working files kept for reference, under their original project paths: the scan download logs, transcription validation and model ' +
			'bake-off, partial drafts, Geneteka extracts, geocoding intermediates, the raw OpenStreetMap basemap source, ' +
			'the cached Skanoteka listing pages (parsed into skanoteka_catalog_files) and the research conversation.',
	},
];

// What a plain `npm run data:pull` fetches besides the tables: what the tools need to run
export const DEFAULT_FILES = [
	{ table: 'gedcom' },
	{ table: 'act_scans' },
	{ table: 'archive', prefixes: ['tree/places/', 'skanoteka/data/id1196/_cache/'] },
];

// ---- local file helpers --------------------------------------------------------------------------------------------
function walk(dir) {
	const out = [];
	let entries;
	try {
		entries = readdirSync(dir, { withFileTypes: true });
	} catch {
		return out;
	}
	for (const e of entries) {
		if (e.name === '.DS_Store' || e.name === '__pycache__') continue;
		const p = join(dir, e.name);
		if (e.isDirectory()) out.push(...walk(p));
		else if (e.isFile()) out.push(p);
	}
	return out;
}
const rel = (root, p) => relative(root, p).split(sep).join('/');

/** The local files of a file table that exist in DATA: [{path, name}] */
export function localFiles(ft) {
	const root = D(ft.root);
	// The archive's root is DATA itself; don't walk into the big scan folders for it
	const dirs = ft.table === 'archive' ? ['skanoteka/transcriptions', 'skanoteka/geneteka', 'skanoteka/data/id1196/_cache', 'tree/places', 'tree/viz/basemap_src'].map((d) => D(d)) : [root];
	const files = dirs.flatMap((d) => walk(d));
	if (ft.table === 'archive') files.push(...['lipno-genealogy-conversation.pdf', 'skanoteka/download.log', 'skanoteka/data_test.log'].map((f) => D(f)));
	return files
		.filter((p) => {
			try {
				return statSync(p).isFile();
			} catch {
				return false;
			}
		})
		.map((p) => ({ path: p, name: rel(root, p) }))
		.filter((f) => ft.keep(f.name));
}
