/** Re-embed the wallpaper pairs, sandworm banner, and Bene Gesserit portrait into client.js. */
import { readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const clientPath = path.join(root, 'client.js');

const targets = [
  { name: 'WALLPAPER_LIGHT', file: 'arrakis-day.webp', mime: 'image/webp' },
  { name: 'WALLPAPER_DARK', file: 'arrakis-dusk.webp', mime: 'image/webp' },
  { name: 'SANDWORM_BANNER', file: 'sandworm-banner.webp', mime: 'image/webp' },
  { name: 'BENE_GESSERIT_PORTRAIT', file: 'bene-gesserit-portrait.svg', mime: 'image/svg+xml' },
];

let source = await readFile(clientPath, 'utf8');
for (const { name, file, mime } of targets) {
  const bytes = await readFile(path.join(root, 'assets', file));
  const dataUrl = `data:${mime};base64,${bytes.toString('base64')}`;
  const marker = new RegExp(`const ${name} = '[^']*';`);
  if (!marker.test(source)) throw new Error(`marker for ${name} not found in client.js`);
  source = source.replace(marker, `const ${name} = '${dataUrl}';`);
}
await writeFile(clientPath, source);
console.log(`Embedded ${targets.length} images into client.js`);
