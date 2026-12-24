// Opt-in browser check against an open local desk. Requires Playwright and Chrome.
// Example: node tests/desk-replay.cjs deepseek 2 5 59
const assert = require("node:assert/strict");
const { chromium } = require("playwright");
const base = "http://127.0.0.1:8765/";

async function check(page, uid, version, numbers) {
  // Only request the selected replays. Never submit, pause or start a competition.
  await page.route("**/*", route => {
    const req = route.request();
    if (!req.url().startsWith(base)) return route.abort();
    if (req.method() === "GET") return route.continue();
    if (req.url() === base + "run" && req.method() === "POST") {
      const data = req.postDataJSON();
      if (data.action === "replay" && data.uid === uid && data.v === version &&
          numbers.includes(data.number)) return route.continue();
    }
    return route.abort();
  });

  const session = page.waitForResponse(base + "session");
  await page.goto(base);
  const player = (await (await session).json()).state.players[uid];
  assert(player?.versions[version - 1]?.report, "Choose a completed practice round");
  const click = name => page.getByRole("button", {name, exact:true}).click();
  await click(player.name + " V" + version + " 已测试");
  for (const number of numbers) {
    await page.getByLabel("回放场次").fill(String(number));
    await click("按场次复算");
    const canvas = page.locator(".scene-host canvas.world-view");
    await canvas.waitFor({state:"visible"});
    await page.waitForFunction(() => document.querySelector(".world-view")?.width > 300);
    const original = await canvas.elementHandle();
    await original.evaluate(el => {
      el.addEventListener("webglcontextlost", () => {el.dataset.lost = "1"});
    });
    const verify = async () => {
      assert(await original.evaluate(el =>
        el.isConnected && el === document.querySelector(".scene-host canvas.world-view") &&
        !el.dataset.lost && el.clientWidth > 0
      ), "Playback replaced the 3D canvas, lost WebGL or fell back to 2D");
    };
    const progress = page.getByLabel("回放进度");
    assert.equal(Number(await progress.inputValue()), 0);
    for (let i = 1; i <= 10; ++i) {
      await click("下一帧");
      await page.waitForFunction(n => Math.round(+document.querySelector(".scrubber input").value) === n, i);
      await verify();
    }
    await click("播放");
    await page.waitForFunction(() => +document.querySelector(".scrubber input").value >= 100);
    await click("暂停");
    await verify();
    await progress.fill("30");
    await page.getByLabel("镜头模式").selectOption("wide");
    await click("上一帧");
    await page.waitForFunction(() => Math.round(+document.querySelector(".scrubber input").value) === 29);
    await verify();
    await click("关闭回放");
    await canvas.waitFor({state:"detached"});
    assert.equal(await original.evaluate(el => el.isConnected), false);
    await original.dispose();
    console.log("Stable canvas through play, stepping, seek and camera switch:", uid, version, number);
  }
}

async function main() {
  const [uid, version, ...matches] = process.argv.slice(2);
  assert(uid && version && matches.length, "Pass a seat ID, version and one or more match numbers");
  const browser = await chromium.launch({channel:"chrome", args:["--enable-unsafe-swiftshader"]});
  try {
    await check(await browser.newPage(), uid, +version, matches.map(Number));
  } finally {
    await browser.close();
  }
}
main().catch(error => {console.error(error); process.exitCode = 1});
