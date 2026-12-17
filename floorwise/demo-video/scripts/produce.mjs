import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { ROOT, arg } from './common.mjs';
const config=path.resolve(arg('--config','storyboard.json'));
const name=arg('--name','');
const narration=path.resolve(arg('--narration','narration.json'));
const suffix=name?['--name',name]:[];
function task(label,script,args=[]){const r=spawnSync(process.execPath,[path.join(ROOT,'scripts',script),...args],{cwd:ROOT,stdio:'inherit'}); if(r.status!==0) throw new Error(`${label} failed (exit ${r.status}).`);}
task('Dependency check','check.mjs');
task('Browser capture','capture.mjs',['--config',config,...suffix]);
task('Narration','narrate.mjs',['--config',narration,...suffix]);
task('Render','render.mjs',['--storyboard',config,'--narration',narration,...suffix]);
task('Validation','validate.mjs',suffix);
