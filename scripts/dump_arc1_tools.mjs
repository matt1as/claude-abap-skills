#!/usr/bin/env node
// Regenerates scripts/arc1-tools.json from an unpacked arc-1 npm package.
//   npm pack arc-1 && mkdir x && tar xzf arc-1-*.tgz -C x && (cd x/package && npm i --omit=dev --omit=optional --legacy-peer-deps --ignore-scripts)
//   node scripts/dump_arc1_tools.mjs x/package > scripts/arc1-tools.json
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
const pkg = resolve(process.argv[2] ?? '.');
const load = (p) => import(pathToFileURL(resolve(pkg, p)).href);
const { getToolDefinitions } = await load('dist/handlers/tools.js');
const { DEFAULT_CONFIG } = await load('dist/server/types.js');
const version = JSON.parse((await import('node:fs')).readFileSync(resolve(pkg, 'package.json'), 'utf8')).version;
const tools = {};
for (const over of [{}, { systemType: 'btp' }]) {
  const cfg = { ...DEFAULT_CONFIG, ...over, allowWrites: true, allowTransportWrites: true, allowGitWrites: true, allowDataPreview: true, allowFreeSql: true };
  for (const d of getToolDefinitions(cfg, true, {})) {
    const e = (tools[d.name] ??= { actions: new Set(), types: new Set() });
    for (const a of d.inputSchema.properties?.action?.enum ?? []) e.actions.add(a);
    for (const t of d.inputSchema.properties?.type?.enum ?? []) e.types.add(t);
  }
}
const sorted = Object.fromEntries(Object.keys(tools).sort().map((k) => [k, { actions: [...tools[k].actions].sort(), types: [...tools[k].types].sort() }]));
console.log(JSON.stringify({ arc1_version: version, source: 'getToolDefinitions() of the published npm package arc-1, union of on-prem and BTP, all write scopes enabled', tools: sorted }, null, 1));
