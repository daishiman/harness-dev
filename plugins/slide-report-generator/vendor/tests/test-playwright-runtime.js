#!/usr/bin/env node
/**
 * Lockfile-pinned Playwright path and Chromium acceptance test.
 */
import { existsSync } from 'fs';
import {
  configurePluginLocalPlaywright,
  loadPlaywright,
  runtimeDir,
  pluginRoot,
  pluginLocalBrowsersPath,
} from '../scripts/playwright-runtime.js';

const configured = configurePluginLocalPlaywright();
if (configured !== pluginLocalBrowsersPath) {
  throw new Error(`configured browser path mismatch: ${configured}`);
}
if (process.env.PLAYWRIGHT_BROWSERS_PATH !== pluginLocalBrowsersPath) {
  throw new Error('PLAYWRIGHT_BROWSERS_PATH is outside the pinned runtime cache');
}

if (runtimeDir.startsWith(pluginRoot + '/')) throw new Error('runtime mutates the plugin bundle');
const { chromium } = loadPlaywright();
const executable = chromium.executablePath();
if (!executable.startsWith(pluginLocalBrowsersPath) || !existsSync(executable)) {
  throw new Error(`Cached Chromium is unavailable: ${executable}`);
}

console.log(`test-playwright-runtime: PASS (${executable})`);
