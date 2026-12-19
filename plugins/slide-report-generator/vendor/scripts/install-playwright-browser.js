#!/usr/bin/env node
/**
 * Restore the platform-appropriate Chromium build into the lockfile-pinned runtime cache.
 *
 * Called by setup-playwright.py after restoring the locked Node dependencies.
 */
import { existsSync, mkdirSync } from 'fs';
import { resolve } from 'path';
import { spawnSync } from 'child_process';
import {
  configurePluginLocalPlaywright,
  pluginLocalBrowsersPath,
  runtimeDir,
  runtimeNodeModules,
  loadPlaywright,
  setupCommand,
} from './playwright-runtime.js';

configurePluginLocalPlaywright();
mkdirSync(pluginLocalBrowsersPath, { recursive: true });

const playwrightCli = resolve(runtimeNodeModules, 'playwright', 'cli.js');
if (!existsSync(playwrightCli)) {
  console.error(`playwright package missing: ${playwrightCli}`);
  console.error(setupCommand());
  process.exit(2);
}

const result = spawnSync(
  process.execPath,
  [playwrightCli, 'install', 'chromium'],
  {
    cwd: runtimeDir,
    env: process.env,
    stdio: 'inherit',
  },
);

if (result.error) {
  console.error(`Playwright Chromium install failed: ${result.error.message}`);
  process.exit(2);
}
if (result.status !== 0) process.exit(result.status ?? 2);

const { chromium } = loadPlaywright();
const executable = chromium.executablePath();
if (!executable || !existsSync(executable)) {
  console.error(`Playwright Chromium executable missing after install: ${executable || '(empty)'}`);
  process.exit(2);
}

console.log(`Playwright Chromium ready: ${executable}`);
