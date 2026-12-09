/* Browser acceptance for the existing local RCT fixture.
   Run from the checkout with TG_NODE_MODULES pointing at local Playwright.
   The baseline JSON must be captured from the original demo before the change. */
const assert = require("node:assert/strict");
const {spawn} = require("node:child_process");
const {once} = require("node:events");
const fs = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {setTimeout: wait} = require("node:timers/promises");

const {chromium} = require(path.join(process.env.TG_NODE_MODULES, "playwright"));
const owner = process.env.TG_RCT_OWNER || "D:/tu_projects/touchguard";
const python = path.join(owner, ".venv/Scripts/python.exe");
const work = path.resolve(".cache/operator-receipt");
const baseline = JSON.parse(fs.readFileSync(path.join(work, "baseline.json"), "utf8"));
const port = "18514";
const origin = "http://127.0.0.1:" + port;
const target = "0700000__p4__s1";
const initial = baseline.live[target]["0.5"];
const caps = ["0.25","0.5","0.75"];
const network = [];
const errors = [];
const passed = [];
const field = (page, id) => page.locator("#" + id);
const evidence = page => page.evaluate(() => activeReceipt);
const filename = "touchguard-decision-receipt.v1.json";

function launch(extra) {
  return spawn(python, [
    ".cache/wp5-20261208/offline_launcher.py",
    "--experiment", path.join(owner,"reports/sprint-cpu"),
    "--root", path.join(owner,"data/rct/rct_dataset"),
    "--manifest", path.join(owner,"reports/category/manifest.csv"),
    "--archive", path.join(owner,"data/raw/rct_dataset.zip"),
    "--research","reports/final-research",
    "--upgrade-evidence","reports/competitive-upgrade/history/utility.json", ...extra,
  ], {windowsHide:true, env:{...process.env, PYTHONPATH:"src", PYTHONDONTWRITEBYTECODE:"1",
    HTTP_PROXY:"", HTTPS_PROXY:"", ALL_PROXY:"", PYTHONUNBUFFERED:"1"}});
}

async function openBrowser() {
  return chromium.launch({
    executablePath: process.env.TG_EDGE || "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    headless:true,
    args:["--disable-background-networking","--disable-component-update","--no-proxy-server",
      "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1"],
  });
}

async function choose(page, row, cap) {
  const index = baseline.saved.examples.findIndex(item => item.id===row.id);
  await field(page,"example").selectOption(String(index));
  await field(page,"cap").selectOption(cap);
}

async function runLive(page) {
  const pending = page.waitForResponse(r => r.url().includes("/infer?"));
  await field(page,"live").click();
  const response = await pending;
  assert.equal(response.status(),200);
  const data = await response.json();
  await page.waitForFunction(() => document.getElementById("mode").textContent.startsWith("Live software inference"));
  return data;
}

async function getDownload(page, button, expectedName) {
  const [download] = await Promise.all([page.waitForEvent("download"),field(page,button).click()]);
  assert.equal(download.suggestedFilename(),expectedName);
  return JSON.parse(fs.readFileSync(await download.path(),"utf8"));
}

function assertDecision(receipt, card) {
  assert.deepEqual(receipt.decision, {
    action:card.decision, reason:card.reason, estimated_classification_error:card.estimated_error,
    assumed_abstention_cost:card.abstain_cost, cost_units:"loss relative to a wrong classification (1 unit)",
    historical_policy_status:card.candidate_status,
  });
  assert.deepEqual(receipt.prediction, {
    category:card.category, raw_confidence:card.raw_confidence, calibrated_confidence:card.calibrated_confidence,
    class_probabilities:card.expected_categories,
  });
  assert.deepEqual(receipt.quality_screen,{type:"severe image screen",flagged_frames:card.flagged,total_frames:card.frames});
}

(async()=>{
  const proc = launch(["--port",port]);
  let browser, serverLog="";
  proc.stdout.on("data",chunk=>serverLog+=chunk.toString());
  proc.stderr.on("data",chunk=>serverLog+=chunk.toString());
  try {
    for(let i=0;!serverLog.includes(origin);i++){
      assert.ok(i<120 && proc.exitCode===null,serverLog);
      await wait(100);
    }
    assert.match(serverLog,/external DNS and connect blocked/);
    browser = await openBrowser();
    const ctx = await browser.newContext({acceptDownloads:true,serviceWorkers:"block",viewport:{width:1024,height:768}});
    await ctx.route(/^https?:/,route=>{
      if(new URL(route.request().url()).origin===origin)return route.continue();
      network.push(route.request().url());
      return route.abort("internetdisconnected");
    });
    const page = await ctx.newPage();
    page.on("pageerror",error=>errors.push(String(error)));
    await page.goto(origin);
    await field(page,"receipt").locator("summary").first().focus();
    await page.keyboard.press("Enter");
    assert.equal(await field(page,"receipt").getAttribute("open"),"");
    await field(page,"trace").locator("..").locator("summary").click();
    for(const row of baseline.saved.examples){
      for(const cap of caps){
        await choose(page,row,cap);
        const saved = await evidence(page);
        assertDecision(saved,row.cards[cap]);
        assert.equal(saved.input.episode_id,row.id);
        assert.equal(saved.evidence_mode,"replay");
        assert.equal(saved.model.sha256,baseline.saved.model_sha256);
        const live = await runLive(page);
        assert.deepEqual(live,baseline.live[row.sequence_id][cap]);
        const result = await evidence(page);
        assertDecision(result,live.card);
        assert.equal(result.model.name,"frame_mean");
        assert.equal(result.model.sha256,live.model_sha256);
        assert.deepEqual(result.input.file_sha256,live.file_sha256);
        assert.equal(result.input.sequence_id,row.sequence_id);
        const legacy = await getDownload(page,"download","touchguard-trace.json");
        const {preview, ...rest} = live;
        assert.deepEqual(legacy,{...rest,research_comparison:row.research});
      }
    }
    passed.push("15 live payloads and 15 replay receipts match baseline exactly. 15 legacy trace downloads retained.");
    const row=baseline.saved.examples.find(x=>x.sequence_id===target);
    await choose(page,row,"0.5");
    await runLive(page);
    assert.match(await field(page,"receipt-source").innerText(),/^LIVE CPU INFERENCE ON RECORDED DATA/);
    assert.equal(await field(page,"receipt-action").innerText(),"ABSTAIN");
    assert.equal(await field(page,"receipt-reason").innerText(),initial.card.reason);
    assert.match(await field(page,"receipt-facts").innerText(),/0 of 16 frames flagged/);
    assert.match(await field(page,"receipt-facts").innerText(),/NO_CANDIDATE/);
    await field(page,"receipt-review").check();
    await field(page,"receipt").scrollIntoViewIfNeeded();
    await page.screenshot({path:path.join(work,"p06-receipt.png")});
    const saved=await getDownload(page,"receipt-download",filename);
    assert.equal(saved.record_type,"operator_review_record");
    assert.equal(saved.schema_version,1);
    assert.ok(saved.receipt_id && Number.isFinite(Date.parse(saved.exported_at)));
    assert.equal(saved.operator_review_requested,true);
    const {exported_at,operator_review_requested,...deviceRecord}=saved;
    assert.deepEqual(deviceRecord,await evidence(page));
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth),false);
    await field(page,"inspect-research").click();
    assert.match(await field(page,"receipt-source").innerText(),/^SAVED SPARSH RESEARCH EVIDENCE.*Sparsh \/ incumbent/);
    assert.equal(await field(page,"receipt-action").innerText(),"Decision unavailable");
    assert.equal(await field(page,"receipt-download").isDisabled(),true);
    assert.equal(await evidence(page),null);
    assert.match(await field(page,"receipt-facts").innerText(),/Paper Cardboard/);
    await field(page,"receipt-provenance").locator("summary").click();
    const ids=await field(page,"receipt-ids").innerText();
    assert.ok(ids.includes(row.research.sha256) && !ids.includes(saved.model.sha256));
    await field(page,"receipt-cpu").click();
    assert.equal(await field(page,"receipt-review").isChecked(),false);
    assert.equal((await getDownload(page,"receipt-download",filename)).operator_review_requested,false);
    passed.push("P06 0/16 and backend ABSTAIN reason, model-only Sparsh view, review-record schema and annotation reset.");
    await page.route("**/infer?*",route=>route.abort("internetdisconnected"));
    await field(page,"live").click();
    await page.waitForFunction(()=>document.getElementById("mode").textContent==="Live CPU inference unavailable");
    assert.equal(await field(page,"receipt-source").textContent(),"");
    assert.equal(await field(page,"receipt-action").textContent(),"");
    assert.equal(await field(page,"receipt-download").isDisabled(),true);
    assert.equal(await field(page,"result").isVisible(),false);
    await page.unroute("**/infer?*");
    await field(page,"replay").click();
    assert.equal((await evidence(page)).evidence_mode,"replay");
    let release;
    const delayed=new Promise(resolve=>release=resolve);
    await page.route("**/infer?*",async route=>{await delayed;await route.fulfill({json:initial});});
    await field(page,"live").click();
    assert.equal(await field(page,"receipt-download").isDisabled(),true);
    const next=baseline.saved.examples.find(x=>x.sequence_id!==target);
    await choose(page,next,"0.75");
    const stable=await evidence(page);
    const late=page.waitForResponse(r=>r.url().includes("/infer?"));
    release();
    await late;
    assert.deepEqual(await evidence(page),stable);
    await page.unroute("**/infer?*");
    await choose(page,row,"0.5");
    let releaseOld, oldRequested;
    const holdOld=new Promise(resolve=>releaseOld=resolve);
    const oldStarted=new Promise(resolve=>oldRequested=resolve);
    await page.route("**/infer?*",async route=>{
      if(new URL(route.request().url()).searchParams.get("cap")!=="0.5")return route.fallback();
      oldRequested();
      await holdOld;
      await route.fulfill({json:initial});
    });
    await field(page,"live").click();
    await oldStarted;
    await choose(page,row,"0.75");
    await runLive(page);
    const latest=await evidence(page);
    assert.equal(latest.input.request_cap,0.75);
    const oldResponse=page.waitForResponse(r=>new URL(r.url()).searchParams.get("cap")==="0.5");
    releaseOld();
    await oldResponse;
    assert.deepEqual(await evidence(page),latest);
    await page.unroute("**/infer?*");
    passed.push("Failed request invalidates prior live data. Late responses preserve both newer replay and newer live results.");

    await choose(page,row,"0.5");
    for(const variant of ["missing-provenance","missing-decision"]){
      const partial = structuredClone(initial);
      if(variant==="missing-provenance")delete partial.model_sha256;
      else delete partial.card.decision;
      await page.route("**/infer?*",route=>route.fulfill({json:partial}));
      await field(page,"live").click();
      await page.waitForFunction(()=>document.getElementById("mode").textContent==="Live CPU inference unavailable");
      assert.equal(await field(page,"receipt-download").isDisabled(),true);
      assert.match(await field(page,"receipt-state").innerText(),/unavailable/);
      await page.unroute("**/infer?*");
    }
    const optional=structuredClone(initial);
    delete optional.card.expected_categories;
    delete optional.card.gain_lower_bound;
    await page.route("**/infer?*",route=>route.fulfill({json:optional}));
    await runLive(page);
    assert.equal((await evidence(page)).prediction.class_probabilities,null);
    assert.match(await field(page,"receipt-classes").textContent(),/Unavailable/);
    assert.match(await field(page,"utility").innerText(),/Gain lower bound\s*Unavailable/);
    await page.unroute("**/infer?*");
    const synthetic = structuredClone(initial);
    synthetic.card = {...synthetic.card,flagged:16,raw_confidence:.95,calibrated_confidence:.9,estimated_error:.1,
      reason:"All input frames failed the image quality screen."};
    await page.route("**/infer?*",route=>route.fulfill({json:synthetic}));
    await runLive(page);
    assert.match(await field(page,"receipt-facts").innerText(),/16 of 16 frames flagged/);
    assert.equal(await field(page,"receipt-reason").innerText(),synthetic.card.reason);
    await page.unroute("**/infer?*");
    passed.push("Incomplete CPU provenance or action fails closed. A synthetic quality-only reason is copied verbatim.");
    await field(page,"replay").click();
    await field(page,"show").click();
    assert.match(await field(page,"outcome").innerText(),/NEUTRAL/);
    await field(page,"utility-evidence").locator("summary").click();
    const utility=await field(page,"utility-examples").innerText();
    assert.match(utility,/RESCUE.*0700000__p4__s1.*0700000__p1__s1/);
    assert.match(utility,/HARM.*0700330__p3__s3.*0700330__p4__s3/);
    assert.ok(utility.includes(baseline.saved.upgrade_evidence.source_sha256));
    const idSet=["rescue","harm"].map(k=>baseline.saved.upgrade_evidence.examples[k].episode_id);
    for(const id of idSet) {
      for(const [file,expected] of [
        ["reports/final-research/pairs_incumbent_test.csv",id===idSet[0]?"rescue":"harm"],
        [path.join(owner,"reports/sprint-cpu/pairs_test.csv"),"neutral"],
      ]) {
        const [header,...lines]=fs.readFileSync(file,"utf8").trim().split(/\r?\n/);
        const rec=lines.find(line=>line.startsWith(id+","));
        assert.equal(rec.split(",")[header.split(",").indexOf("transition")],expected);
      }
    }
    passed.push("Both historical Sparsh outcomes remain model-specific. The matching CPU pair rows stay neutral.");

    const timings=[];
    async function walkthrough(p, live){
      const start=performance.now();
      await choose(p,row,"0.5");
      if(live)await runLive(p);
      if(await field(p,"receipt").getAttribute("open")===null)await field(p,"receipt").locator("summary").first().click();
      assert.match(await field(p,"receipt-facts").innerText(),/0 of 16 frames flagged/);
      await field(p,"receipt-review").check();
      const result=await getDownload(p,"receipt-download",filename);
      assert.equal(result.evidence_mode,live?"live":"replay");
      timings.push({mode:result.evidence_mode,seconds:(performance.now()-start)/1000});
    }
    await walkthrough(page,true);
    await walkthrough(page,true);
    await ctx.close();
    const ended=once(proc,"exit");proc.kill();await ended;
    await assert.rejects(fetch(origin));
    const exportPath=path.join(work,"TouchGuard-Offline-Replay-Receipt.html");
    const exporter=launch(["--export",exportPath]);
    const [code]=await once(exporter,"exit");
    assert.equal(code,0);
    await browser.close();browser=null;
    browser=await openBrowser();
    const offline=await browser.newContext({offline:true,acceptDownloads:true,serviceWorkers:"block"});
    await offline.route(/^https?:/,route=>{network.push(route.request().url());return route.abort();});
    const local=await offline.newPage();
    local.on("pageerror",error=>errors.push(String(error)));
    await local.goto(pathToFileURL(exportPath).href);
    assert.equal(await field(local,"live").isVisible(),false);
    await walkthrough(local,false);
    const initialId=(await evidence(local)).receipt_id;
    await local.reload();
    await choose(local,row,"0.5");
    assert.equal((await evidence(local)).receipt_id,initialId);
    assert.equal(await local.evaluate(()=>[...document.images].every(i=>i.complete && i.naturalWidth>0)),true);
    await field(local,"inspect-research").click();
    assert.match(await field(local,"receipt-source").innerText(),/^SAVED SPARSH/);
    assert.equal(await field(local,"receipt-download").isDisabled(),true);
    const prior=await offline.newPage();
    await prior.goto(pathToFileURL(path.resolve(".cache/wp5-20261208/TouchGuard-Offline-Replay.html")).href);
    assert.equal(await field(prior,"live").isVisible(),false);
    await choose(prior,row,"0.5");
    await field(prior,"show").click();
    assert.match(await field(prior,"outcome").innerText(),/NEUTRAL/);
    passed.push("Fresh offline Edge export and original WP5 fallback with stopped server. Saved receipt export and deterministic ID verified.");
    assert.deepEqual(network,[]);
    assert.deepEqual(errors,[]);
    assert.ok(timings.every(run=>run.seconds<5));
    const report={passed,timings,browser:browser.version(),external_page_requests:network.length,page_errors:errors.length};
    fs.writeFileSync(path.join(work,"acceptance.json"),JSON.stringify(report,null,2)+"\n");
    console.log(JSON.stringify(report,null,2));
  }finally{
    if(browser)await browser.close();
    if(proc.exitCode===null){const ended=once(proc,"exit");proc.kill();await ended;}
    fs.writeFileSync(path.join(work,"enhanced-server.log"),serverLog);
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
