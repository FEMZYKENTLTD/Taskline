import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile, readdir } from 'node:fs/promises';
import { Script } from 'node:vm';
import {
  blocks, build, contentPolicy, createPreviewServer, outputPath, readHeaders, sourcePath,
} from '../scripts/site.mjs';

const html = await readFile(sourcePath, 'utf8');

test('source is a standalone page with inline CSS and parseable browser code', () => {
  assert.match(html, /^<!doctype html>/i);
  const [script] = blocks(html, 'script');
  assert.doesNotThrow(() => new Script(script));
  assert.equal(blocks(html, 'style').length, 1);
  assert.doesNotMatch(html, /<script\b[^>]*\bsrc=|<link[^>]+stylesheet|<img[^>]+https?:/i);
});

test('the production policy pins both hashes and rejects an unreviewed inline change', async () => {
  const headers = await readHeaders();
  assert.equal(headers['Content-Security-Policy'], contentPolicy(html));
  assert.match(headers['Content-Security-Policy'], /form-action 'none'/);
  assert.doesNotMatch(headers['Content-Security-Policy'], /unsafe-inline/);
  assert.equal(contentPolicy(html.replaceAll('\n', '\r\n')), contentPolicy(html));
  assert.notEqual(contentPolicy(html.replace('<script>', '<script>\n// new code\n')),
    headers['Content-Security-Policy']);
});

test('build emits the exact HTML and no project internals', async () => {
  await build();
  assert.deepEqual(await readdir(new URL('./', outputPath)), ['index.html']);
  assert.equal(await readFile(outputPath, 'utf8'), html);
});

test('preview returns the page and policy, and declines other files and POST', async () => {
  await build();
  const server = await createPreviewServer();
  await new Promise((res) => server.listen(0, '127.0.0.1', res));
  const root = `http://127.0.0.1:${server.address().port}`;
  try {
    const home = await fetch(root);
    assert.equal(home.status, 200);
    assert.match(home.headers.get('content-type'), /^text\/html/);
    assert.equal(home.headers.get('content-security-policy'), contentPolicy(html));
    assert.equal(await home.text(), html);
    const head = await fetch(root, { method: 'HEAD' });
    assert.equal(head.status, 200);
    assert.equal(await head.text(), '');
    for (const path of ['/README.md', '/package.json', '/test/site.test.mjs']) {
      const response = await fetch(root + path);
      assert.equal(response.status, 404);
      await response.text();
    }
    const post = await fetch(root, { method: 'POST' });
    assert.equal(post.status, 405);
    await post.text();
  } finally {
    await new Promise((res) => server.close(res));
  }
});
