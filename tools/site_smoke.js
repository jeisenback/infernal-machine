// A smoke test of the deck builder site (tools/build_site.py) in Chromium, run by the Pages workflow before it deploys:
//
//   node tools/site_smoke.js http://localhost:8800/
//
// It exits 0 only if the page reaches its start page, starts a Krenko deck, adds a suggestion, runs the engine check and finds the
// deck again after a reload, with no error on the page. It needs Playwright (`npm install playwright`, `npx playwright install chromium`).
const { chromium } = require("playwright");

const url = process.argv[2];
if (!url) { console.error("usage: node tools/site_smoke.js URL"); process.exit(2); }

function step(text) { console.log(`ok: ${text}`); }

(async () => {
  // where outbound HTTPS goes through a proxy (HTTPS_PROXY), the browser has to be told; GitHub's runners need none
  const proxy = process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY, bypass: "localhost,127.0.0.1" } : undefined;
  const browser = await chromium.launch({ proxy });
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", (err) => errors.push(String(err)));
  const size = async () => (await page.textContent("#size")).trim();
  try {
    await page.goto(url);
    await page.waitForSelector("#start:not([hidden])", { timeout: 120000 }).catch(async (err) => {
      throw new Error(`the page never reached its start page; it says: ${await page.textContent("#loading-text")}`);
    });
    step("the start page");
    await page.fill("#commander", "Krenko, Mob Boss");
    await page.click("#go");
    await page.waitForSelector("#list .row");
    if (await size() !== "1 / 100 cards") throw new Error(`a new deck should have 1 card, not ${await size()}`);
    step("Krenko, Mob Boss starts a deck");
    await page.click("#list .row >> nth=0 >> button");
    await page.waitForFunction(() => document.querySelector("#size").textContent.startsWith("2 "), null, { timeout: 30000 });
    step("a suggestion adds a card");
    await page.click("#check");
    await page.waitForFunction(() => /Bracket floor/.test(document.querySelector("#check-body").textContent), null, { timeout: 120000 });
    step("the engine check");
    await page.reload();
    await page.waitForSelector("#board:not([hidden])", { timeout: 120000 });
    if (await size() !== "2 / 100 cards") throw new Error(`after a reload the deck should have 2 cards, not ${await size()}`);
    step("a reload reopens the deck");
    if (errors.length) throw new Error(`errors on the page: ${errors.join("; ")}`);
  } catch (err) {
    console.error(`FAILED: ${err.message}`);
    await browser.close();
    process.exit(1);
  }
  await browser.close();
})();
