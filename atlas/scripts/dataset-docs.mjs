#!/usr/bin/env node
// Sends the dataset's documentation, kept as files in docs/redivis/ in this repository, to the Redivis dataset:
//
//   abstract.txt                     → the abstract (description)
//   methodology.md + status.md       → Methodology (status.md under "Status and next steps")
//   contents.md + usage.md           → Usage (contents.md under "Contents")
//
// (The API can't write custom documentation sections, so the contents and status go into these two.)
//
//   npm run docs:check    show what would be sent and how it differs from what's on Redivis
//   npm run docs:push     send it
//
// Edit the files, not the documentation on Redivis: a push replaces the abstract, Methodology and Usage with them.
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import redivis from 'redivis';
import { DATASET, GENEALOGY } from './lib.mjs';

const DOCS = resolve(GENEALOGY, 'docs/redivis');
// Redivis shows every newline as a line break, so join the files' wrapped lines back into paragraphs and list items
// (headings, tables, list markers and code blocks stay as they are)
function unwrap(md) {
	const out = [];
	let code = false;
	for (const line of md.split('\n')) {
		if (line.trimStart().startsWith('```')) code = !code;
		const prev = out[out.length - 1];
		const starts = /^\s*(#|\||```|[-*] |\d+\. |$)/.test(line);
		const prevJoinable = prev && prev.trim() !== '' && !/^\s*(#|\||```)/.test(prev);
		if (!code && !line.trimStart().startsWith('```') && !starts && prevJoinable) out[out.length - 1] = `${prev} ${line.trim()}`;
		else out.push(line);
	}
	return out.join('\n');
}
const read = (f) => unwrap(readFileSync(resolve(DOCS, f), 'utf8').trim());
const push = process.argv.includes('--push');
// A file's own sections (##) become subsections (###) under the heading it is placed under
const under = (heading, f) => `## ${heading}\n\n${read(f).replace(/^## /gm, '### ')}`;

await redivis.authorize();
const dataset = redivis.dataset(DATASET);
const current = (await dataset.get()).properties;

const wanted = {
	description: read('abstract.txt'),
	methodologyMarkdown: `${read('methodology.md')}\n\n${under('Status and next steps', 'status.md')}`,
	usageMarkdown: `${under('Contents', 'contents.md')}\n\n${read('usage.md')}`,
};
for (const [k, v] of Object.entries(wanted)) {
	console.log(`${k.padEnd(20)} ${current[k] === v ? 'unchanged' : `${current[k] ? 'changed' : 'new'} (${v.length} characters)`}`);
}
if (!push) process.exit(0);

await dataset.update(wanted);
const after = (await dataset.get()).properties;
const ok = Object.entries(wanted).every(([k, v]) => after[k] === v);
console.log(ok ? `Documentation updated: ${after.url}` : 'The documentation on Redivis does not match the files after the update.');
process.exit(ok ? 0 : 1);
