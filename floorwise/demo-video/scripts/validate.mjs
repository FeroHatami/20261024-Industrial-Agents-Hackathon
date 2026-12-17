import path from 'node:path';
import { OUT, run, ffmpegPath, arg } from './common.mjs';
const name=arg('--name','demo');
const file=path.join(OUT,`${name}.mp4`);
const out=run('ffprobe',['-v','error','-show_entries','format=duration:stream=codec_type,width,height,r_frame_rate','-of','json',file]);
const meta=JSON.parse(out); const video=meta.streams.find(s=>s.codec_type==='video'); const seconds=Number(meta.format.duration);
if(!video||video.width!==1920||video.height!==1080||video.r_frame_rate!=='30/1'||seconds<1) throw new Error(`Unexpected output properties: ${JSON.stringify(meta)}`);
run(ffmpegPath(),['-v','error','-i',file,'-f','null','-']);
console.log(`VALID ${file}: ${video.width}x${video.height}, ${video.r_frame_rate} FPS, ${seconds.toFixed(2)}s, full decode passed.`);
