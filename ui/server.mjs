// পুচুর উল্টা বুঝ — cartoon pipeline dashboard (v1, read-only)
// Run: node ui/server.mjs  (from ~/workspace/video-tools)  → http://localhost:4317
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const UI_DIR = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(UI_DIR, '..');               // video-tools/
const CARTOON = path.join(ROOT, 'cartoon');
const EPISODES = path.join(CARTOON, 'episodes');
const PORT = process.env.PORT || 4317;

const MIME = { '.html':'text/html; charset=utf-8', '.js':'text/javascript', '.css':'text/css',
  '.mp4':'video/mp4', '.png':'image/png', '.jpg':'image/jpeg', '.webp':'image/webp',
  '.mp3':'audio/mpeg', '.wav':'audio/wav', '.md':'text/plain; charset=utf-8', '.json':'application/json' };

function duration(file) {
  try {
    const out = execFileSync('ffprobe', ['-v','error','-show_entries','format=duration',
      '-of','csv=p=0', file], { encoding:'utf8', timeout:5000 });
    return Math.round(parseFloat(out) * 10) / 10;
  } catch { return null; }
}

function episodes() {
  if (!fs.existsSync(EPISODES)) return [];
  return fs.readdirSync(EPISODES).sort().map(id => {
    const dir = path.join(EPISODES, id);
    if (!fs.statSync(dir).isDirectory()) return null;
    const scriptPath = path.join(dir, 'script.md');
    const script = fs.existsSync(scriptPath) ? fs.readFileSync(scriptPath, 'utf8') : '';
    const title = (script.match(/^#\s*(.+)$/m) || [])[1] || id;
    const meta = (script.split('\n').find(l => l.startsWith('Series:')) || '');
    const mp4 = fs.readdirSync(dir).find(f => f.endsWith('.mp4') && f !== 'video-only.mp4');
    return { id, title, meta, hasScript: !!script,
      video: mp4 ? `/media/cartoon/episodes/${id}/${mp4}` : null,
      duration: mp4 ? duration(path.join(dir, mp4)) : null,
      sizeMB: mp4 ? Math.round(fs.statSync(path.join(dir, mp4)).size / 104857.6) / 10 : null,
      status: mp4 ? 'তৈরি' : 'স্ক্রিপ্ট' };
  }).filter(Boolean);
}

function cast() {
  const md = fs.existsSync(path.join(CARTOON,'characters/CAST-LOCKED.md'))
    ? fs.readFileSync(path.join(CARTOON,'characters/CAST-LOCKED.md'), 'utf8') : '';
  const out = [];
  for (const line of md.split('\n')) {
    const m = line.match(/^- (.+?) \(([\w-]+\.png)\) — (.+)$/);
    if (m) out.push({ name: m[1], img: `/media/cartoon/characters/single/${m[2]}`, desc: m[3] });
  }
  return out;
}

function send(res, code, body, type='application/json; charset=utf-8') {
  res.writeHead(code, { 'Content-Type': type }); res.end(body);
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, 'http://localhost');
  const p = decodeURIComponent(url.pathname);
  try {
    if (p === '/' ) return send(res, 200, fs.readFileSync(path.join(UI_DIR,'public/index.html')), MIME['.html']);
    if (p === '/api/episodes') return send(res, 200, JSON.stringify(episodes()));
    if (p.startsWith('/api/episode/')) {
      const id = p.slice(13);
      if (!/^[\w-]+$/.test(id)) return send(res, 400, '{"error":"bad id"}');
      const ep = episodes().find(e => e.id === id);
      if (!ep) return send(res, 404, '{"error":"not found"}');
      const script = fs.readFileSync(path.join(EPISODES, id, 'script.md'), 'utf8');
      return send(res, 200, JSON.stringify({ ...ep, script }));
    }
    if (p === '/api/cast') return send(res, 200, JSON.stringify(cast()));
    if (p === '/api/improvements') {
      const f = path.join(CARTOON, 'IMPROVEMENTS.md');
      return send(res, 200, JSON.stringify({ md: fs.existsSync(f) ? fs.readFileSync(f,'utf8') : '' }));
    }
    if (p.startsWith('/media/')) {
      const file = path.resolve(ROOT, p.slice(7));
      if (!file.startsWith(ROOT + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile())
        return send(res, 404, 'not found', 'text/plain');
      const type = MIME[path.extname(file)] || 'application/octet-stream';
      const size = fs.statSync(file).size;
      const range = req.headers.range;
      if (range) {
        const [s, e] = range.replace('bytes=','').split('-');
        const start = parseInt(s) || 0, end = e ? parseInt(e) : size - 1;
        res.writeHead(206, { 'Content-Type': type, 'Content-Range': `bytes ${start}-${end}/${size}`,
          'Accept-Ranges': 'bytes', 'Content-Length': end - start + 1 });
        return fs.createReadStream(file, { start, end }).pipe(res);
      }
      res.writeHead(200, { 'Content-Type': type, 'Content-Length': size, 'Accept-Ranges': 'bytes' });
      return fs.createReadStream(file).pipe(res);
    }
    return send(res, 404, 'not found', 'text/plain');
  } catch (err) { return send(res, 500, JSON.stringify({ error: String(err) })); }
});

server.listen(PORT, () => console.log(`পুচুর উল্টা বুঝ dashboard → http://localhost:${PORT}`));
