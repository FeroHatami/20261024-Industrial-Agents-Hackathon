import os from 'node:os';
import { run, requireFromRepo, ffmpegPath, chromiumExecutable } from './common.mjs';
const checks=[];
function check(label,fn){try{checks.push(`OK   ${label}: ${fn()}`)}catch(e){checks.push(`MISS ${label}: ${e.message}`)}}
check('Node.js',()=>process.version);
check('npm',()=>run('npm',['--version']));
check('macOS / architecture',()=>`${os.platform()} ${os.release()} ${os.arch()}`);
check('Free disk space',()=>{const out=run('df',['-Pk','.']).split('\n').at(-1).trim().split(/\s+/); return `${Math.round(Number(out[3])/1024/1024)} GiB`});
check('Playwright package',()=>requireFromRepo('playwright/package.json').version);
check('Browser executable',()=>{const {chromium}=requireFromRepo('playwright'); const p=chromiumExecutable(chromium); if(!p) throw new Error('No usable browser found'); return p});
check('FFmpeg',()=>run(ffmpegPath(),['-version']).split('\n')[0]);
check('macOS speech synthesis',()=>run('say',['-v','?']).split('\n').length+' voices');
console.log(checks.join('\n'));
if(checks.some(x=>x.startsWith('MISS'))) process.exitCode=1;
