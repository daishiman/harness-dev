/**
 * Lockfile-pinned runtime paths for slide-report-generator.
 * Generated dependencies and browsers live outside the verified plugin bundle.
 */
import { createHash } from 'crypto';
import { existsSync, readFileSync } from 'fs';
import { createRequire } from 'module';
import { homedir } from 'os';
import { dirname, isAbsolute, relative, resolve, sep } from 'path';
import { fileURLToPath } from 'url';

const scriptsDir = dirname(fileURLToPath(import.meta.url));
export const vendorDir = resolve(scriptsDir, '..');
export const pluginRoot = resolve(vendorDir, '..');
const lockPath = resolve(vendorDir, 'package-lock.json');
const lockHash = existsSync(lockPath)
  ? createHash('sha256').update(readFileSync(lockPath)).digest('hex')
  : 'missing-lock';
const cacheDir = process.env.SRG_RUNTIME_CACHE_DIR || resolve(homedir(), '.cache', 'slide-report-generator');
if (!isAbsolute(cacheDir)) throw new Error('SRG_RUNTIME_CACHE_DIR must be an absolute path');
export const runtimeDir = resolve(cacheDir, lockHash, `${process.platform}-${process.arch}`);
const relativeRuntime = relative(pluginRoot, runtimeDir);
if (!relativeRuntime || (relativeRuntime !== '..' && !relativeRuntime.startsWith('..' + sep) && !isAbsolute(relativeRuntime))) {
  throw new Error('Playwright runtime cache must be outside the plugin bundle');
}
export const runtimeNodeModules = resolve(runtimeDir, 'node_modules');
// The historical public name denotes a cache dedicated to this plugin.
export const pluginLocalBrowsersPath = resolve(runtimeDir, 'playwright-browsers');
const requireRuntime = createRequire(import.meta.url);

export function loadPlaywright() {
  return requireRuntime(resolve(runtimeNodeModules, 'playwright'));
}

export function configurePluginLocalPlaywright() {
  process.env.PLAYWRIGHT_BROWSERS_PATH = pluginLocalBrowsersPath;
  return pluginLocalBrowsersPath;
}

export function setupCommand() {
  return `python3 "${resolve(pluginRoot, 'scripts', 'setup-playwright.py')}" --install`;
}
