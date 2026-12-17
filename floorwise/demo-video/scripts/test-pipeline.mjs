import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { ROOT, TMP } from './common.mjs';
const config=JSON.parse(fs.readFileSync(path.join(ROOT,'fixtures/test-storyboard.json'),'utf8'));
config.url=new URL('../fixtures/test-page.html',import.meta.url).href;
const configPath=path.join(TMP,'test-storyboard.json');
fs.mkdirSync(TMP,{recursive:true});
fs.writeFileSync(configPath,JSON.stringify(config,null,2));
for(const [label,script,args] of [
  ['Capture local fixture','capture.mjs',['--config',configPath]],
  ['Generate local voice','narrate.mjs',['--config',configPath]],
  ['Render MP4','render.mjs',['--storyboard',configPath,'--narration',configPath,'--duration','8']],
  ['Validate MP4','validate.mjs',[]]
]) {
  console.log(`\n== ${label} ==`);
  const result=spawnSync(process.execPath,[path.join(ROOT,'scripts',script),...args],{cwd:ROOT,stdio:'inherit'});
  if(result.status!==0) throw new Error(`${label} failed with ${result.status}`);
}
console.log('\nEnd-to-end local test passed. This used only fixtures/test-page.html.');
