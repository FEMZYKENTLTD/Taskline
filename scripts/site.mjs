import { createHash } from 'node:crypto';
import { mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

export const sourcePath = new URL('../index.html', import.meta.url);
export const configPath = new URL('../vercel.json', import.meta.url);
const siteDirectory = new URL('../site/', import.meta.url);
export const outputPath = new URL('index.html', siteDirectory);

export function blocks(html, tag) {
  return [...html.matchAll(new RegExp(`<${tag}>([\\s\\S]*?)</${tag}>`, 'gi'))]
    .map((match) => match[1]);
}

export function contentPolicy(html) {
  // HTML parsers normalize line endings, including inside the script and style.
  html = html.replace(/\r\n?/g, '\n');
  const hash = (block) => `'sha256-${createHash('sha256').update(block).digest('base64')}'`;
  const [script, style] = ['script', 'style'].map((tag) => {
    const values = blocks(html, tag);
    if (values.length !== 1) throw new Error(`Expected one inline ${tag} block.`);
    return hash(values[0]);
  });
  return `default-src 'none'; script-src ${script}; style-src ${style}; ` +
    "base-uri 'none'; form-action 'none'; connect-src 'none'";
}

export async function readHeaders() {
  const config = JSON.parse(await readFile(configPath, 'utf8'));
  return Object.fromEntries(config.headers[0].headers.map(({ key, value }) => [key, value]));
}

async function syncPolicy() {
  const config = JSON.parse(await readFile(configPath, 'utf8'));
  config.headers[0].headers.find(({key}) => key === 'Content-Security-Policy').value =
    contentPolicy(await readFile(sourcePath, 'utf8'));
  await writeFile(configPath, JSON.stringify(config, null, 2) + '\n');
  console.log('Updated the Vercel hashes for the current inline JavaScript and CSS.');
}

export async function build() {
  const source = await readFile(sourcePath);
  const headers = await readHeaders();
  if (headers['Content-Security-Policy'] !== contentPolicy(source.toString('utf8'))) {
    throw new Error('Inline assets changed. Run npm run policy:sync before building.');
  }
  await rm(siteDirectory, { force: true, recursive: true });
  await mkdir(siteDirectory);
  await writeFile(outputPath, source);
  console.log(`Built site/index.html (${source.length} bytes). No package install needed.`);
}

export async function createPreviewServer() {
  const [html, headers] = await Promise.all([readFile(outputPath), readHeaders()]);
  return createServer((req, res) => {
    for (const [key, value] of Object.entries(headers)) res.setHeader(key, value);
    res.setHeader('Cache-Control', 'no-store');
    if (!['GET', 'HEAD'].includes(req.method)) {
      res.writeHead(405, { Allow: 'GET, HEAD' });
      return res.end();
    }
    const path = req.url?.split('?')[0];
    if (path === '/favicon.ico') { res.writeHead(204); return res.end(); }
    if (path !== '/' && path !== '/index.html') { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Content-Length': html.length });
    res.end(req.method === 'HEAD' ? undefined : html);
  });
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  switch (process.argv[2]) {
    case 'policy': await syncPolicy(); break;
    case 'build': await build(); break;
    case 'serve': {
      await build();
      const host = process.env.HOST ?? '127.0.0.1';
      const port = Number(process.env.PORT ?? 4173);
      const server = await createPreviewServer();
      server.listen(port, host, () => console.log(`Taskline: http://${host}:${server.address().port}/`));
      break;
    }
    default: throw new Error('Usage: node scripts/site.mjs build|serve|policy');
  }
}
