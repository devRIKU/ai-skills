// Tiny static server WITH HTTP Range support.
// Chrome cannot seek large <video> files without Range (python -m http.server lacks it):
// the clip silently stays on frame 0. Usage: node serve.mjs <rootDir> [port=8766]
import { createServer } from 'node:http';
import { createReadStream, statSync } from 'node:fs';
import { extname, join, normalize, resolve } from 'node:path';

const ROOT = resolve(process.argv[2] || '.');
const PORT = +(process.argv[3] || 8766);
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.mp4': 'video/mp4', '.webm': 'video/webm', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.woff2': 'font/woff2' };

createServer((req, res) => {
  // render.mjs asks this to make sure the port serves THIS project, not a leftover server
  if (req.url === '/__root') return res.end(ROOT);
  const rel = normalize(decodeURIComponent(req.url.split('?')[0])).replace(/^(\.\.[/\\])+/, '');
  const file = join(ROOT, rel);
  let st;
  try {
    st = statSync(file);
    if (st.isDirectory()) throw new Error('dir');
  } catch {
    res.statusCode = 404;
    return res.end('not found');
  }
  res.setHeader('Accept-Ranges', 'bytes');
  res.setHeader('Content-Type', TYPES[extname(file)] || 'application/octet-stream');
  const m = /bytes=(\d*)-(\d*)/.exec(req.headers.range || '');
  if (m) {
    let start = m[1] ? +m[1] : st.size - (+m[2] || 0);
    let end = m[1] && m[2] ? +m[2] : st.size - 1;
    end = Math.min(end, st.size - 1);
    res.statusCode = 206;
    res.setHeader('Content-Range', `bytes ${start}-${end}/${st.size}`);
    res.setHeader('Content-Length', end - start + 1);
    createReadStream(file, { start, end }).pipe(res);
  } else {
    res.setHeader('Content-Length', st.size);
    createReadStream(file).pipe(res);
  }
}).listen(PORT, () => console.log(`serving ${ROOT} on http://localhost:${PORT}`));
