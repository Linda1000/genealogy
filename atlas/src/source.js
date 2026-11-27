// Where the page gets its data: the private Redivis dataset (default), or local files for offline work.
//
//   index.html                  current release of the dataset; visitors sign in to Redivis
//   index.html?version=next     the unreleased next version (only people who can edit the dataset)
//   index.html?source=local     local/data.json and local/scans/ (npm run dev serves them from ../tree/viz)
//
// Both sources hand the page the same {people, places} object; record.scan holds the scan's file name, and
// scanSrc(name) turns it into something an <img> can show.
import { fromTables } from './data-model.js';

export const DATASET = 'ianmathews91.genealogy:9xa0';
const REDIVIS_JS = 'https://cdn.jsdelivr.net/npm/redivis@0.4.2/+esm';
// Tables by name plus their Redivis reference id, which stays the same if a table is renamed
const TABLE_REFS = { people: 'people:r0pc', events: 'events:9k1r', relationships: 'relationships:wgvg', records: 'records:asph', places: 'places:jz3v' };
const SCANS_REF = 'scans:ffy2';
const TABLES = Object.keys(TABLE_REFS);

export function createSource(params = new URLSearchParams(location.search)) {
	return params.get('source') === 'local' ? localSource() : redivisSource(params.get('version') || 'current');
}

async function getJson(url) {
	const r = await fetch(url);
	if (!r.ok) throw new Error(`${url}: ${r.status}`);
	return r.json();
}

function localSource() {
	return {
		label: 'local files',
		async prepare() {
			return { signedIn: true };
		},
		async load() {
			const data = await getJson('local/data.json');
			for (const p of data.people) for (const r of p.records || []) r.scan = r.scan ? r.scan.split('/').pop() : '';
			return data;
		},
		scanSrc: async (name) => `local/scans/${encodeURIComponent(name)}`,
	};
}

function redivisSource(version) {
	let redivis;
	let dataset;
	let scans;
	const urls = new Map();
	return {
		label: `Redivis (${version === 'current' ? 'latest release' : version})`,
		version,
		// Loads the library and says whether this tab is already signed in (the login lasts for the tab)
		async prepare() {
			redivis = (await import(REDIVIS_JS)).default;
			dataset = redivis.dataset(`${DATASET}:${version}`);
			return { signedIn: await redivis.isAuthorized() };
		},
		// Call straight from a click handler, so the browser allows the sign-in popup
		signIn: () => redivis.authorize(),
		signOut: () => redivis.deauthorize(),
		async load() {
			const rows = await Promise.all(TABLES.map((t) => dataset.table(TABLE_REFS[t]).toRowsArray()));
			return fromTables(Object.fromEntries(TABLES.map((t, i) => [t, rows[i]])), { scanUrl: (name) => name });
		},
		scanSrc(name) {
			if (!urls.has(name)) {
				const p = (async () => {
					scans ??= dataset.table(SCANS_REF).toDirectory();
					const file = (await scans).get(name);
					if (!file) throw new Error(`No scan named ${name}`);
					const blob = await new Response(file.stream()).blob();
					return URL.createObjectURL(new Blob([blob], { type: 'image/jpeg' }));
				})();
				p.catch(() => urls.delete(name)); // let a failed scan be tried again
				urls.set(name, p);
			}
			return urls.get(name);
		},
		// Turns an error into something to tell the visitor
		explain(err) {
			const kind = err?.name || err?.constructor?.name;
			if (kind === 'NotFoundError' || err?.status === 404) {
				return version === 'current'
					? 'Your Redivis account can’t see this dataset, or it has no released version yet. Ask the owner to share it with you.'
					: `Your Redivis account can’t see the ${version} version of this dataset (only its editors can).`;
			}
			if (kind === 'AuthorizationError' || err?.status === 401 || err?.status === 403) {
				return 'Your Redivis account doesn’t have access to this dataset, or signing in didn’t complete. Ask the owner to share it with you, or try again.';
			}
			if (kind === 'NetworkError') return 'Redivis couldn’t be reached. Check your connection and try again.';
			return `The family data couldn’t be loaded from Redivis (${err?.message || err}).`;
		},
	};
}
