import fs from 'node:fs/promises';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { ROOT, OUT } from './common.mjs';

const run=(label,script,args=[])=>{
  console.log(`\n== ${label} ==`);
  const result=spawnSync(process.execPath,[path.join(ROOT,'scripts',script),...args],{cwd:ROOT,stdio:'inherit'});
  if(result.status!==0) throw new Error(`${label} failed with exit ${result.status}.`);
};

run('Dependency check','check.mjs');
await fs.copyFile(path.join(OUT,'capture.webm'),path.join(OUT,'product-capture.webm'));
run('Product narration','narrate.mjs',['--config','product.narration.json','--name','product']);
run('Product video render','render.mjs',['--storyboard','product.storyboard.json','--narration','product.narration.json','--duration','60','--name','product']);
run('Product validation','validate.mjs',['--name','product']);

run('Architecture capture','capture.mjs',['--config','tech.storyboard.json','--name','architecture']);
run('Architecture narration','narrate.mjs',['--config','tech.narration.json','--name','architecture']);
run('Architecture render','render.mjs',['--storyboard','tech.storyboard.json','--narration','tech.narration.json','--duration','60','--name','architecture']);
run('Architecture validation','validate.mjs',['--name','architecture']);
console.log(`\nPair ready: ${path.join(OUT,'product.mp4')} and ${path.join(OUT,'architecture.mp4')}`);
