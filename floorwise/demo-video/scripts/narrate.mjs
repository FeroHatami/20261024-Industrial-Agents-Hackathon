import fs from 'node:fs/promises';
import path from 'node:path';
import { arg, readJson, ensureDirs, OUT, TMP, run, ffmpegPath } from './common.mjs';
const config=await readJson(path.resolve(arg('--config','narration.json')));
const name=arg('--name','');
const segments=config.segments??config.narration;
if(!Array.isArray(segments)) throw new Error('Narration config needs a segments array.');
await ensureDirs();
const manifest=[];
for(const [i,seg] of segments.entries()) {
  if(typeof seg.text!=='string'||!seg.text.trim()) continue;
  const file=path.join(TMP,`${name?`${name}-`:''}voice-${String(i).padStart(2,'0')}.aiff`);
  run('say',['-v',config.voice??'Ava (Premium)','-r',String(config.rate??158),'-o',file,seg.text]);
  const duration=Number(run('ffprobe',['-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',file]));
  manifest.push({file,start:Number(seg.start??0),duration,text:seg.text});
}
await fs.writeFile(path.join(TMP,`${name?`${name}-`:''}voice-manifest.json`),JSON.stringify(manifest,null,2));
console.log(`Generated ${manifest.length} local narration segment(s) with macOS say (${config.voice??'Ava (Premium)'}).`);
