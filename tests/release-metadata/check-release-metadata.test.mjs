import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

const root = fileURLToPath(new URL('../../', import.meta.url));
const read = (name) => readFileSync(join(root, name), 'utf8');
const version = read('VERSION').trim();
const headings = [...read('CHANGELOG.md').matchAll(/^##\s+(.+)$/gm)]
  .map((match) => match[1].trim());

test('the collection version is a stable numeric version', () => {
  assert.match(version, /^\d+\.\d+\.\d+$/);
});

test('the README displays the collection version', () => {
  const displayed = read('README.md').match(/Collection version: \[([^\]]+)\]\(VERSION\)/);
  assert.ok(displayed, 'README must link its collection version to VERSION');
  assert.equal(displayed[1], version);
});

test('the changelog contains only dated numbered release sections', () => {
  assert.ok(headings.length > 0, 'the changelog must contain a release');
  for (const heading of headings) {
    assert.match(heading, /^\d+\.\d+\.\d+ - \d{4}-\d{2}-\d{2}$/,
      `Expected a dated numbered release, not: ${heading}`);
  }
});

test('the newest changelog entry matches VERSION', () => {
  assert.ok(headings[0]?.startsWith(`${version} - `),
    `Expected the first release to be ${version}, not: ${headings[0]}`);
});
