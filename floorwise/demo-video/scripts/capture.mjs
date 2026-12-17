import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { arg, readJson, ensureDirs, OUT, requireFromRepo, chromiumExecutable } from './common.mjs';
const {chromium}=requireFromRepo('playwright');

const configPath=path.resolve(arg('--config',path.join(new URL('..',import.meta.url).pathname,'storyboard.json')));
const config=await readJson(configPath);
const outputName=arg('--name',config.outputName??'capture');
const videoFile=outputName==='capture'?'capture.webm':`${outputName}-capture.webm`;
const targetUrl=config.url.startsWith('./') ? pathToFileURL(path.resolve(path.dirname(configPath),config.url)).href : config.url;
if(!config.url || !Array.isArray(config.steps) || !config.viewport) throw new Error('Storyboard must define url, viewport and steps.');
if(!config.steps.length) throw new Error('Storyboard has no steps yet. Add your approved walkthrough before recording.');
await ensureDirs();
const executablePath=chromiumExecutable(chromium);
if(!executablePath) throw new Error('No Playwright Chromium or installed Google Chrome executable found. Set CHROMIUM_PATH.');
const browser=await chromium.launch({headless:true,executablePath});
const context=await browser.newContext({viewport:config.viewport,recordVideo:{dir:OUT,size:config.viewport},deviceScaleFactor:1});
const page=context.pages()[0] || await context.newPage();
const resolveValue=(v)=>typeof v==='object'&&v.env?process.env[v.env]??'':v;
try {
  const started=Date.now();
  await page.goto(targetUrl,{waitUntil:'domcontentloaded',timeout:60000});
  for(const [i,s] of config.steps.entries()) {
    if(s.action==='wait') await page.waitForTimeout(s.ms ?? 500);
    else if(s.action==='click') { await page.locator(s.selector).click(); await page.waitForTimeout(s.holdMs ?? 500); }
    else if(s.action==='fill') {
      const field=page.locator(s.selector);
      if(s.secret) await field.evaluate(el=>{el.style.setProperty('-webkit-text-security','disc');el.setAttribute('autocomplete','off');});
      await field.fill(String(resolveValue(s.value) ?? ''));
    }
    else if(s.action==='press') await page.locator(s.selector).press(s.key);
    else if(s.action==='select') await page.locator(s.selector).selectOption(String(resolveValue(s.value) ?? ''));
    else if(s.action==='scroll') { await page.evaluate(y=>window.scrollTo({top:y,behavior:'smooth'}),s.y ?? 0); await page.waitForTimeout(s.holdMs ?? 700); }
    else if(s.action==='hover') { await page.locator(s.selector).hover(); await page.waitForTimeout(s.holdMs ?? 500); }
    else if(s.action==='assertText') await page.getByText(s.text,{exact:false}).waitFor({state:'visible',timeout:s.timeoutMs ?? 5000});
    else throw new Error(`Unsupported step ${i+1}: ${s.action}`);
  }
  const target=(config.durationSeconds??60)*1000;
  await page.waitForTimeout(Math.max(0,target-(Date.now()-started)));
  await page.waitForTimeout(300);
} finally {
  const pageVideo=page.video();
  if(pageVideo) {
    await page.close();
    await pageVideo.saveAs(path.join(OUT,videoFile));
    await pageVideo.delete();
  }
  await context.close();
  await browser.close();
}
console.log(`Recorded ${config.title ?? config.url} → ${path.join(OUT,videoFile)}`);
