/** Re-embed the wallpaper pairs and the sandworm banner into client.js. */
import { readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const clientPath = path.join(root, 'client.js');

const targets = [
  ['WALLPAPER_LIGHT', 'arrakis-day.webp'],
  ['WALLPAPER_DARK', 'arrakis-dusk.webp'],
  ['SANDWORM_BANNER', 'sandworm-banner.webp'],
];

let source = await readFile(clientPath, 'utf8');
for (const [name, file] of targets) {
  const bytes = await readFile(path.join(root, 'assets', file));
  const dataUrl = `data:image/webp;base64,${bytes.toString('base64')}`;
  const marker = new RegExp(`const ${name} = '[^']*';`);
  if (!marker.test(source)) throw new Error(`marker for ${name} not found in client.js`);
  source = source.replace(marker, `const ${name} = '${dataUrl}';`);
}
await writeFile(clientPath, source);
console.log(`Embedded ${targets.length} images into client.js`);
