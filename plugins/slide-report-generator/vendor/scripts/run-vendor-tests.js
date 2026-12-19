#!/usr/bin/env node
/** Run the vendor acceptance tests while keeping c8 output out of the plugin bundle. */
import { resolve } from 'path';
import { spawnSync } from 'child_process';
import { runtimeDir, runtimeNodeModules, vendorDir } from './playwright-runtime.js';

const node = process.execPath;
const c8 = resolve(runtimeNodeModules, 'c8', 'bin', 'c8.js');
const coverage = [
  '--temp-directory', resolve(runtimeDir, 'coverage', 'tmp'),
  '--reports-dir', resolve(runtimeDir, 'coverage'),
  '--include', 'scripts/render-report.js', '--include', 'scripts/mermaid-render.js',
];
const runs = [
  [c8, ...coverage, '--clean=true', '--silent=true', 'node', 'tests/test-render-report.js'],
  [c8, ...coverage, '--clean=false', '--check-coverage', '--lines', '80', '--per-file', '--reporter=text-summary', 'node', 'tests/test-mermaid-render.js'],
  ['tests/test-cross-deck-consistency.js'],
  ['tests/test-playwright-runtime.js'],
  ['tests/test-verify-slides.js'],
  ['tests/test-style-css-integrity.js'],
  ['scripts/verify-report-runtime.js', '--self-test'],
];
for (const args of runs) {
  const result = spawnSync(node, args, { cwd: vendorDir, stdio: 'inherit' });
  if (result.error) throw result.error;
  if (result.status !== 0) process.exit(result.status ?? 1);
}
