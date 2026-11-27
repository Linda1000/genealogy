// The atlas data model, shared by the upload scripts (Node) and the page (browser). No imports, so it runs in both.
//
// The page works with one nested object, {people: [...], places: {...}} (the shape tree/tools/build_viz_data.py
// writes to data.json). Redivis tables are flat, so the people are stored as five tables:
//
//   people         one row per person            person_id
//   events         one row per life event        event_id = person_id#seq
//   relationships  parent and spouse links       (kind, person_id, related_id); children are derived from parent rows
//   records        one row per linked act        record_id = person_id#seq
//   places         one row per place             place_key
//
// toTables() splits the nested object into those tables; fromTables() puts it back together.

const PERSON_OPTIONAL = ['confidence', 'evidence', 'relation'];

export const TABLES = {
	people: {
		description:
			'One row per person shown in the atlas: everyone in the family tree (status "tree", from the Gramps export) ' +
			'plus additions proposed by the parish-register research (status "proposed").',
		variables: {
			person_id: 'Stable id. Tree people keep their Gramps/GEDCOM xref (e.g. @I332690834864@); proposed people are P1, P2, …',
			name: 'Full name as shown in the atlas',
			surname: 'Surname',
			sex: 'M, F or U',
			status: '"tree" = in the family tree; "proposed" = suggested addition from the research, not yet in the tree',
			family: 'Surname group used for colouring in the atlas',
			near: 'Whether the person is part of the Lipno–Toruń group shown on the map by default',
			note: 'Free-text note',
			confidence: 'Proposed people only: confidence in the identification (high / medium / low)',
			relation: 'Proposed people only: how the person relates to the tree',
			evidence: 'Proposed people only: the records the proposal rests on',
		},
	},
	events: {
		description: 'Life events (birth, marriage, death, residence, burial), one row per event per person.',
		variables: {
			event_id: 'person_id#seq',
			person_id: 'The person (people.person_id)',
			seq: 'Order of the event within the person, starting at 0',
			type: 'birth, marriage, death, residence or burial',
			year: 'Year, parsed from date',
			date: 'Date as written in the source, GEDCOM style (e.g. "ABT 1640", "29 APR 1749")',
			place_key: 'Mapped place (places.place_key); empty if the place is outside the map',
			place_text: 'Place as written in the source',
			with_person_id: 'Marriages: the spouse (people.person_id)',
			proposed: 'True if this event is a proposed addition rather than in the tree',
		},
	},
	relationships: {
		description:
			'Family links. kind "parent": related_id is a parent of person_id (seq orders the parents). ' +
			'kind "spouse": one row per couple. Children are derived from the parent rows.',
		variables: {
			kind: '"parent" or "spouse"',
			person_id: 'parent rows: the child; spouse rows: one partner',
			related_id: 'parent rows: the parent; spouse rows: the other partner',
			seq: 'Order of the link within person_id',
		},
	},
	records: {
		description:
			'Parish records (Lipno Evangelical-Augsburg parish, via Skanoteka) linked to a person, one row per person per act.',
		variables: {
			record_id: 'person_id#seq',
			person_id: 'The person (people.person_id)',
			seq: 'Order of the record within the person',
			year: 'Year of the register',
			label: 'What the record is, from this person\'s point of view (e.g. "Birth of son August")',
			role: "The person's role in the act (e.g. mother, deceased, groom); empty when the act is about them",
			status: '"yes" = act read and matches; "index" = found in the index only; other values are research notes',
			act: 'Act number',
			unit: 'Skanoteka unit (usually the year; 1808–1823 units have letter suffixes, e.g. 1816b)',
			kt: 'Skanoteka catalog number within the unit',
			catalog: 'urodzenia (births), malzenstwa (marriages), zgony (deaths) or zapowiedzi (banns)',
			url: 'The act scan on Skanoteka',
			index_url: 'The index page on Skanoteka',
			index_entry: 'The entry as written in the register index',
			scan_file: 'File name of the act scan in the scans table; empty if no copy is stored',
		},
	},
	places: {
		description: 'Places shown on the map, with coordinates from OpenStreetMap (Nominatim) and historic names.',
		variables: {
			place_key: 'Key used by events.place_key',
			name: 'Place name (modern Polish)',
			lat: 'Latitude (WGS84)',
			lon: 'Longitude (WGS84)',
			alt_names: 'Names found in the records (German, Russian, older spellings)',
			admin: 'Administrative unit today',
		},
	},
};

const nn = (v) => (v === undefined || v === '' ? null : v);

/** Splits the nested {people, places} object into flat table rows. */
export function toTables(data) {
	const people = [];
	const events = [];
	const relationships = [];
	const records = [];
	const spousePairs = new Set();

	for (const p of data.people) {
		people.push({
			person_id: p.id,
			name: p.name,
			surname: nn(p.surname),
			sex: nn(p.sex),
			status: p.status,
			family: nn(p.family),
			near: !!p.near,
			note: nn(p.note),
			confidence: nn(p.confidence),
			relation: nn(p.relation),
			evidence: nn(p.evidence),
		});
		p.events.forEach((e, seq) =>
			events.push({
				event_id: `${p.id}#${seq}`,
				person_id: p.id,
				seq,
				type: e.type,
				year: e.year ?? null,
				date: nn(e.date),
				place_key: nn(e.place),
				place_text: nn(e.place_text),
				with_person_id: nn(e.with),
				proposed: e.proposed ?? null,
			}),
		);
		p.parents.forEach((parent, seq) => relationships.push({ kind: 'parent', person_id: p.id, related_id: parent, seq }));
		p.spouses.forEach((spouse, seq) => {
			const key = [p.id, spouse].sort().join('|');
			if (spousePairs.has(key)) return;
			spousePairs.add(key);
			relationships.push({ kind: 'spouse', person_id: p.id, related_id: spouse, seq });
		});
		(p.records || []).forEach((r, seq) =>
			records.push({
				record_id: `${p.id}#${seq}`,
				person_id: p.id,
				seq,
				year: r.year ?? null,
				label: nn(r.label),
				role: nn(r.role),
				status: nn(r.status),
				act: r.act ?? null,
				unit: r.unit == null ? null : String(r.unit),
				kt: r.kt ?? null,
				catalog: nn(r.catalog),
				url: nn(r.url),
				index_url: nn(r.index_url),
				index_entry: nn(r.index_entry),
				scan_file: r.scan ? r.scan.split('/').pop() : null,
			}),
		);
	}

	const places = Object.entries(data.places).map(([key, pl]) => ({
		place_key: key,
		name: pl.name,
		lat: pl.lat,
		lon: pl.lon,
		alt_names: nn(pl.alt),
		admin: nn(pl.admin),
	}));

	return { people, events, relationships, records, places };
}

/**
 * Rebuilds the nested {people, places} object the page uses from table rows (as returned by toTables(), or read
 * from Redivis with table.toRowsArray()). `scanUrl(fileName)` turns a scan file name into what the page puts in
 * record.scan; by default the local path scans/<name>.
 */
export function fromTables(tables, { scanUrl = (name) => `scans/${name}` } = {}) {
	const bySeq = (a, b) => Number(a.seq) - Number(b.seq);
	const group = (rows) => {
		const m = new Map();
		for (const r of rows) {
			if (!m.has(r.person_id)) m.set(r.person_id, []);
			m.get(r.person_id).push(r);
		}
		for (const list of m.values()) list.sort(bySeq);
		return m;
	};
	const eventsBy = group(tables.events);
	const recordsBy = group(tables.records);
	const parentsBy = group(tables.relationships.filter((r) => r.kind === 'parent'));
	const spouseRows = tables.relationships.filter((r) => r.kind === 'spouse').sort(bySeq);
	const num = (v) => (v == null ? null : Number(v));

	const people = tables.people.map((row) => {
		const p = {
			id: row.person_id,
			name: row.name,
			surname: row.surname ?? '',
			sex: row.sex ?? '',
			status: row.status,
			parents: (parentsBy.get(row.person_id) || []).map((r) => r.related_id),
			spouses: [],
			children: [],
			note: row.note ?? '',
			near: row.near === true || row.near === 'true',
			events: (eventsBy.get(row.person_id) || []).map((e) => {
				const ev = {
					type: e.type,
					year: num(e.year),
					date: e.date ?? '',
					place: e.place_key ?? null,
					place_text: e.place_text ?? '',
				};
				if (e.with_person_id != null) ev.with = e.with_person_id;
				if (e.proposed != null) ev.proposed = e.proposed === true || e.proposed === 'true';
				return ev;
			}),
			family: row.family ?? '',
		};
		for (const k of PERSON_OPTIONAL) if (row[k] != null) p[k] = row[k];
		const recs = recordsBy.get(row.person_id);
		if (recs) {
			p.records = recs.map((r) => ({
				year: num(r.year),
				label: r.label ?? '',
				role: r.role ?? '',
				status: r.status ?? '',
				act: num(r.act),
				unit: r.unit ?? '',
				kt: num(r.kt),
				catalog: r.catalog ?? '',
				url: r.url ?? '',
				index_url: r.index_url ?? '',
				index_entry: r.index_entry ?? '',
				scan: r.scan_file ? scanUrl(r.scan_file) : '',
			}));
		}
		return p;
	});

	const byId = new Map(people.map((p) => [p.id, p]));
	for (const p of people) for (const parent of p.parents) byId.get(parent)?.children.push(p.id);
	for (const r of spouseRows) {
		byId.get(r.person_id)?.spouses.push(r.related_id);
		byId.get(r.related_id)?.spouses.push(r.person_id);
	}

	const places = {};
	for (const pl of tables.places) {
		places[pl.place_key] = { name: pl.name, lat: Number(pl.lat), lon: Number(pl.lon), alt: pl.alt_names ?? '', admin: pl.admin ?? '' };
	}
	return { people, places };
}
