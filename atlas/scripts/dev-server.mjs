#!/usr/bin/env node
// Local server for the atlas: serves this folder, plus local data so that index.html?source=local works offline:
//   /local/data.json      <data>/tree/viz/data.json (written by tree/tools/build_viz_data.py)
//   /local/scans/<path>   <data>/skanoteka/data/id1196/<path> (the act scans, same paths as the act_scans table)
// <data> is $GENEALOGY_DATA, or <repo>/.data (npm run data:pull). Only for development; GitHub Pages serves the site as is.
//
//   npm run dev            http://localhost:8766/
//   PORT=9000 npm run dev
import { createReadStream, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { dirname, extname, join, normalize, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const ATLAS = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const DATA = resolve(process.env.GENEALOGY_DATA || resolve(ATLAS, '../.data'));
const LOCAL = { '/local/data.json': resolve(DATA, 'tree/viz'), '/local/scans/': resolve(DATA, 'skanoteka/data/id1196') };
const PORT = Number(process.env.PORT) || 8766;
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.svg': 'image/svg+xml', '.css': 'text/css' };
const HIDDEN = /^\/(node_modules|build|scripts)(\/|$)|\/\./; // not part of the site

createServer((req, res) => {
	let path = decodeURIComponent(new URL(req.url, 'http://x').pathname);
	if (HIDDEN.test(path)) return send404(res);
	let root = ATLAS;
	if (path === '/local/data.json') (root = LOCAL[path]), (path = '/data.json');
	else if (path.startsWith('/local/scans/')) (root = LOCAL['/local/scans/']), (path = path.slice('/local/scans'.length));
	else if (path.startsWith('/local/')) return send404(res);
	if (path.endsWith('/')) path += 'index.html';
	const file = normalize(join(root, path));
	if (!file.startsWith(root + sep)) return send404(res);
	try {
		if (!statSync(file).isFile()) return send404(res);
	} catch {
		return send404(res);
	}
	res.writeHead(200, { 'Content-Type': TYPES[extname(file)] || 'application/octet-stream', 'Cache-Control': 'no-cache' });
	createReadStream(file).pipe(res);
}).listen(PORT, '127.0.0.1', () => {
	console.log(`Atlas: http://localhost:${PORT}/   (offline: http://localhost:${PORT}/?source=local)`);
});

function send404(res) {
	res.writeHead(404, { 'Content-Type': 'text/plain' });
	res.end('Not found');
}
