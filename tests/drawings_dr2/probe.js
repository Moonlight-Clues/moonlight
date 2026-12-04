// Ticket DR2. Opens a saved medicine page in a real browser; keyboard only.
const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 390, height: 800 } });
  await page.goto('file://' + process.argv[2]);
  const out = { requests: 0 };
  page.on('request', () => { out.requests += 1; });
  const open = () => page.evaluate(() => document.querySelector('dialog.mol-large').open);
  out.before = await open();
  out.reached = false;
  for (let i = 0; i < 80 && !out.reached; i++) {
    await page.keyboard.press('Tab');
    out.reached = await page.evaluate(() => document.activeElement === document.querySelector('.mol-open'));
  }
  await page.keyboard.press('Enter');
  out.afterEnter = await open();
  await page.keyboard.press('Escape');
  out.afterEscape = await open();
  out.focusBack = await page.evaluate(() => document.activeElement === document.querySelector('.mol-open'));
  await page.keyboard.press('Enter');
  await page.click('.mol-close');
  out.afterClose = await open();
  await browser.close();
  console.log(JSON.stringify(out));
})();
