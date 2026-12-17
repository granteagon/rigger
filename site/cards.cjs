// Regenerate the static PNGs from the site's own headings and vector artwork.
// Only this maintenance command needs Node. See README.md for pinned dependencies.
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const { execFileSync } = require('node:child_process');
const { Resvg } = require('@resvg/resvg-js');

const font = {
  loadSystemFonts: false,
  fontFiles: [require.resolve('@expo-google-fonts/inter/800ExtraBold/Inter_800ExtraBold.ttf')],
  defaultFontFamily: 'Inter',
};
const ink = '#152f33', paper = '#fffaf0', lime = '#dbf475';
const svg = body => new Resvg(`<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630">${body}</svg>`, { font });
const rect = (x, y, w, h, color, r = 0) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${color}" rx="${r}"/>`;
const type = (x, y, size, value, color = ink, spacing = -0.043) =>
  `<text x="${x}" y="${y}" font-family="Inter" font-weight="800" font-size="${size}" letter-spacing="${spacing * size}" fill="${color}">${value}</text>`;
const width = (value, size) => svg(type(0, 200, size, value)).getBBox().width;

// Fit a whole headline, keeping the last two words together when possible.
function headline(value, maxSize, limit, color) {
  const words = value.split(' ');
  for (let size = maxSize; size >= 40; size -= 2) {
    const lines = [];
    for (const word of words) {
      const next = lines.length ? lines.at(-1) + ' ' + word : word;
      if (lines.length && width(next, size) <= limit) lines[lines.length - 1] = next;
      else lines.push(word);
    }
    if (lines.length > 4 || size * lines.length > 300 || lines.some(l => width(l, size) > limit)) continue;
    if (lines.length > 1 && !lines.at(-1).includes(' ')) {
      const previous = lines.at(-2).split(' ');
      const last = previous.pop() + ' ' + lines.at(-1);
      if (previous.length && width(last, size) <= limit) lines.splice(-2, 2, previous.join(' '), last);
    }
    return lines.map((line, i) => {
      const y = 363 + size * (0.35 + (i - (lines.length - 1) / 2) * 1.06);
      const accent = i === lines.length - 1 && color === ink
        ? rect(68, y - size * 0.14, width(line, size) + 12, size * 0.23, lime) : '';
      return accent + type(70, y, size, line, color);
    }).join('');
  }
  throw new Error('Headline needs a shorter version: ' + value);
}

function artwork(file, x, y, scale) {
  const source = fs.readFileSync(file, 'utf8');
  return `<g transform="translate(${x} ${y}) scale(${scale})">${source.slice(source.indexOf('>') + 1, source.lastIndexOf('</svg>'))}</g>`;
}

function card(root, html) {
  const title = html.match(/<title>(.*?)<\/title>/)[1];
  const name = path.basename(html.match(/property="og:image" content="([^"]+)"/)[1]);
  const [heading, topic] = title.split(' · ');
  const docs = name.startsWith('guide');
  const fg = docs ? paper : ink;
  let body = rect(0, 0, 1200, 630, docs ? ink : paper);
  body += artwork(path.join(root, 'mark.svg'), 70, 65, 1.25) + type(146, 113, 54, 'Rigger', fg);
  if (name.startsWith('examples-')) {
    const slug = name.slice('examples-'.length, -4);
    body += type(329, 107, 26, '/   ' + topic, ink, -0.02);
    body += headline(heading, 64, 535, fg);
    body += rect(657, 183, 498, 283, ink, 18) + rect(649, 175, 498, 283, ink, 18);
    body += '<clipPath id="frame"><rect x="653" y="179" width="490" height="275" rx="14"/></clipPath>';
    body += '<g clip-path="url(#frame)">' + artwork(path.join(root, slug + '.svg'), 653, 179, 490 / 420) + '</g>';
  } else if (docs) {
    const chapter = html.match(/<small>Docs \/ (\d+) of /)[1];
    body += type(329, 107, 26, '/   Docs', lime, -0.02);
    body += headline(heading, 86, 620, fg);
    body += '<g transform="rotate(7 924 315)">';
    for (const [x, y, color] of [[805, 80, '#9fd9ed'], [775, 110, '#ff7847'], [745, 140, lime]]) {
      body += rect(x, y, 302, 403, ink, 23) + rect(x + 5, y + 5, 292, 393, color, 18);
    }
    body += type(781, 218, 23, 'CHAPTER', ink, 0.08) + rect(782, 249, 223, 5, ink);
    body += type(770, 456, 171, chapter) + '</g>';
  } else {
    body += headline(topic, 84, 568, fg) + artwork(path.join(root, 'rig.svg'), 644, 105, 0.94);
  }
  fs.writeFileSync(path.join(__dirname, 'social', name), svg(body).render().asPng());
}

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'rigger-cards-'));
try {
  execFileSync('python3', ['-I', '-B', path.join(__dirname, 'build.py'), tmp]);
  const root = path.join(tmp, 'rigger');
  fs.mkdirSync(path.join(__dirname, 'social'), { recursive: true });
  for (const file of fs.readdirSync(root, { recursive: true })) {
    if (path.basename(file) === 'index.html') card(root, fs.readFileSync(path.join(root, file), 'utf8'));
  }
} finally {
  fs.rmSync(tmp, { recursive: true, force: true });
}
