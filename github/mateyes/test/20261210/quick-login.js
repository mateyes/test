const puppeteer = require("puppeteer");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const path = require("path");
const fs = require("fs");

async function main() {
  const executablePath = process.env.PUPPETEER_EXECUTABLE_PATH ||
    "/root/.cache/puppeteer/chrome/linux-155.0.8059.39/chrome-linux64/chrome";

  const browser = await puppeteer.launch({
    headless: true,
    executablePath,
    args: ["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"],
    defaultViewport: { width: 1440, height: 900 },
  });

  const page = await browser.newPage();
  const out = path.join(__dirname, "screenshots");
  fs.mkdirSync(out, { recursive: true });

  // 方案 A：直接访问百度统一扫码登录页
  console.log("=== 方案 A：百度扫码登录页 ===");
  const urls = [
    "https://wappass.baidu.com/passport/qrcode",
    "https://wappass.baidu.com/static/api/qrcode/image?src=home&v=2",
    "https://account.baidu.com/accountcenter/",
  ];

  for (const url of urls) {
    try {
      console.log(`访问: ${url}`);
      await page.goto(url, { waitUntil: "domcontentloaded", timeout: 15000 });
      await sleep(3000);
      const finalUrl = page.url();
      console.log(`  → ${finalUrl}`);

      const info = await page.evaluate(() => {
        const imgs = Array.from(document.querySelectorAll("img"))
          .map(img => ({ src: img.src.slice(0, 100), w: img.naturalWidth, h: img.naturalHeight }))
          .filter(i => i.w > 100 && i.h > 100);
        const canvases = document.querySelectorAll("canvas").length;
        return { title: document.title, imgs, canvases };
      }).catch(() => ({ title: page.url() }));

      await page.screenshot({ path: path.join(out, "02_baidu-qr.png") });
      console.log(`  标题: ${info.title}`);
      console.log(`  图片: ${info.imgs?.length || 0}, canvas: ${info.canvases || 0}`);

      if (info.imgs && info.imgs.length > 0) {
        // 找到了二维码！
        console.log("✅ 找到二维码图片");
        const biggest = info.imgs.sort((a, b) => (b.w * b.h) - (a.w * a.h))[0];
        console.log("  最大:", biggest);
        break;
      }
    } catch (e) {
      console.log(`  ❌ ${e.message}`);
    }
  }

  // 方案 B：百家号首页 → 等更久 → 查弹窗里有什么
  console.log("\n=== 方案 B：百家号长等待 ===");
  await page.goto("https://baijiahao.baidu.com/builder/theme/bjh/login", {
    waitUntil: "domcontentloaded", timeout: 20000,
  });
  await sleep(4000);
  await page.evaluate(() => {
    const all = document.querySelectorAll("button, a, div, span");
    for (const el of all) {
      const t = (el.innerText || el.textContent || "").trim();
      if (t === "登录/注册百家号") { el.click(); break; }
    }
  }).catch(() => {});

  // 等 10 秒让弹窗异步加载
  console.log("等待弹窗加载...");
  for (let i = 0; i < 5; i++) {
    await sleep(2000);
    const modalText = await page.evaluate(() => {
      const m = document.querySelector('.login-modal, .cheetah-modal');
      if (!m) return "no modal";
      return m.innerText.slice(0, 300).replace(/\n/g, " | ");
    }).catch(() => "err");
    await page.screenshot({ path: path.join(out, `03_wait-${i}.png`) });
    console.log(`  +${(i+1)*2}s: ${modalText.slice(0, 100)}`);
  }

  await browser.close();
}

main().catch((e) => console.error("❌", e.message));
