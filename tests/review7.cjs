const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('fs'),path=require('path');
(async()=>{
const browser=await chromium.launch({channel:'chrome',headless:true});
try{
const page=await browser.newPage({viewport:{width:1300,height:940}}),errors=[];
page.on('pageerror',e=>errors.push(e.message))
const folder=process.argv[2];
await page.goto(require('url').pathToFileURL(path.resolve(folder,'TouchGuard.html')).href);
assert.deepEqual(errors,[]);
const report=JSON.parse(fs.readFileSync("reports/v2-alpha7-evidence/results.json","utf8")).replay;
for(const m of ['stop','rank','gap','lower','robust','calibrated']){
 await page.selectOption('#method',m);
 for(const mode of ['open','limited','skip']){
 await page.selectOption('#mode',mode);
 const r=report[m+(mode=='open'?'':'_'+mode)];
 const a=await page.locator('.metric b').allTextContents()
 assert.deepEqual(a.map(Number),[r.requests,r.fixes,r.harms,+r.points.toFixed(2)]);
 const res=await page.evaluate(()=>rows.map(x=>[x.anchor,x.asked,x.why,x.answer,x.change]));
 fs.writeFileSync(path.join(folder,m+'-'+mode+'.json'),JSON.stringify(res));
 }}
await page.click('#reset');await page.screenshot({path:path.join(folder,'desktop.png')});
await page.fill('#Metal','0'); await page.fill('#Plastic_Rubber','0');assert.equal(await page.locator('.metric b').first().innerText(),'0');
await page.selectOption('#method','rank');await page.selectOption('#mode','open');await page.locator('#grid button').nth(2).click();
await page.fill('#query','bolt');assert.ok(await page.locator('#history tr').count()>0);
const [dl]=await Promise.all([page.waitForEvent('download'),page.click('#save')]);await dl.saveAs(path.join(folder,'export.csv'));
assert.equal(fs.readFileSync(path.join(folder,'export.csv'),'utf8').split('\n').length,181);
await page.click('#reset');await page.setViewportSize({width:390,height:840});
assert.equal(await page.evaluate(()=>document.body.scrollWidth),390);assert.deepEqual(errors,[]);console.log("18 modes and export OK")
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1})
