import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
import os from 'node:os';
import { spawnSync } from 'node:child_process';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const OUT = path.join(ROOT, 'output');
export const TMP = path.join(ROOT, 'tmp');
export const requireFromRepo = createRequire(path.join(ROOT, '../web/package.json'));
export function chromiumExecutable(chromium) {
  const candidates=[process.env.CHROMIUM_PATH,chromium.executablePath(),...(os.platform()==='darwin'?['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']:[])].filter(Boolean);
  return candidates.find(p=>{try{return requireFromRepo('node:fs').existsSync(p)}catch{return false}});
}
export const arg = (name, fallback) => { const i=process.argv.indexOf(name); return i < 0 ? fallback : process.argv[i+1]; };
export async function readJson(file) { return JSON.parse(await fs.readFile(file, 'utf8')); }
export async function ensureDirs() { await fs.mkdir(OUT,{recursive:true}); await fs.mkdir(TMP,{recursive:true}); }
export function run(command,args,options={}) {
  const r=spawnSync(command,args,{encoding:'utf8',...options});
  if(r.error) throw r.error;
  if(r.status!==0) throw new Error(`${command} failed (${r.status}): ${r.stderr || r.stdout}`);
  return r.stdout.trim();
}
export function ffmpegPath() { return process.env.FFMPEG_PATH || 'ffmpeg'; }
export function escapeDrawtext(s) { return String(s).replaceAll('\\','\\\\').replaceAll(':','\\:').replaceAll("'","\\'").replaceAll('%','\\%'); }
export function srtTime(sec) { const ms=Math.max(0,Math.round(sec*1000)); return `${String(Math.floor(ms/3600000)).padStart(2,'0')}:${String(Math.floor(ms/60000)%60).padStart(2,'0')}:${String(Math.floor(ms/1000)%60).padStart(2,'0')},${String(ms%1000).padStart(3,'0')}`; }
