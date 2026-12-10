#!/usr/bin/env node
/**
 * 百家号交互式登录 —— 扫码获取 cookies
 * 用法:
 *   export PUPPETEER_EXECUTABLE_PATH=/path/to/chrome
 *   node baijiahao-publish.js login  (或 node login-interactive.js)
 *
 * 流程:
 *   1. 打开浏览器（headless）
 *   2. 点击登录 → 等弹窗加载 → 输出二维码截图
 *   3. 每隔 3 秒检查一次登录状态（URL 变 /home + 有发布按钮）
 *   4. 检测到登录态 → 保存 cookies 到 .baijiahao-cookies.json → 退出
 *   5. 超过 5 分钟未登录 → 输出新二维码 → 继续等
 */

const puppeteer = require("puppeteer");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const path = require("path");
const fs = require("fs");

const BASE = __dirname;
const OUT = path.join(BASE, "screenshots");
const COOKIE_FILE = path.join(BASE, ".baijiahao-cookies.json");
const LS_FILE = path.join(BASE, ".baijiahao-localstorage.json");
const QR_PATH = path.join(OUT, "qrcode-scan-me.png");

const log = (...args) => console.log(`[${new Date().toLocaleTimeString()}]`, ...args);

async function waitForLogin(page, browser) {
  console.log("\n🔐 请用百度 APP 扫码登录百家号");
  console.log(`   二维码截图已保存: ${QR_PATH}`);
  console.log("   正在轮询登录态... (Ctrl+C 可随时退出)\n");

  const MAX_WAIT = 300; // 5 分钟
  const STEP = 3;
  let cycles = 0;

  while (cycles * STEP < MAX_WAIT) {
    await sleep(STEP * 1000);
    cycles++;

    try {
      const url = page.url();

      // 登录态判断：URL 不再包含 login，且页面内容有"发布"
      const loggedIn = await page.evaluate(() => {
        const hasHome = location.href.includes("/home") || location.href.includes("/builder/rc");
        const hasNotLogin = !location.href.includes("login") && !location.href.includes("signin");
        const els = document.querySelectorAll("a, button, span");
        let hasPublish = false;
        for (const el of els) {
          const t = (el.innerText || el.textContent || "").trim();
          if (t.includes("发布作品") || t.includes("发布文章") || t.includes("开始创作") || t.includes("创作中心")) {
            hasPublish = true; break;
          }
        }
        return (hasHome || hasNotLogin) && hasPublish;
      }).catch(() => false);

      if (loggedIn) {
        log("✅ 检测到登录成功！");
        return true;
      }

      // 如果检测到二维码刷新了（点击"换一张"之类的），重新截图
      if (cycles % 20 === 0) {
        log(`⏳ 等待中... (${cycles * STEP}s) 当前: ${url.slice(-40)}`);
      }
    } catch (e) {
      // SPA 上下文偶发销毁
    }
  }
  return false;
}

async function main() {
  const executablePath = process.env.PUPPETEER_EXECUTABLE_PATH ||
    "/root/.cache/puppeteer/chrome/linux-155.0.8059.39/chrome-linux64/chrome";

  fs.mkdirSync(OUT, { recursive: true });

  console.log("🚀 启动浏览器...");
  const browser = await puppeteer.launch({
    headless: true,
    executablePath,
    args: ["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"],
    defaultViewport: { width: 1440, height: 900 },
  });

  const page = await browser.newPage();

  try {
    // Step 1: 打开百家号首页
    log("访问百家号...");
    await page.goto("https://baijiahao.baidu.com/builder/theme/bjh/login", {
      waitUntil: "domcontentloaded", timeout: 30000,
    });
    await sleep(3000);

    // Step 2: 点击登录/注册百家号
    log("点击登录按钮...");
    await page.evaluate(() => {
      const all = document.querySelectorAll("button, a, div, span");
      for (const el of all) {
        const t = (el.innerText || el.textContent || "").trim();
        if (t === "登录/注册百家号") { el.click(); return true; }
      }
      return false;
    }).catch(() => false);

    // Step 3: 等弹窗加载
    log("等待弹窗加载...");
    let modalReady = false;
    for (let i = 0; i < 15; i++) {
      await sleep(1000);
      const ready = await page.evaluate(() => {
        const m = document.querySelector('.login-modal, [class*="login-modal"]');
        if (!m) return false;
        return m.innerText.includes("扫码登录") || m.innerText.includes("百度账号登录");
      }).catch(() => false);
      if (ready) { modalReady = true; break; }
    }

    if (!modalReady) {
      log("⚠️ 弹窗加载超时，但继续尝试截图");
    }

    // Step 4: 输出二维码截图
    // 先切到扫码登录 tab（如果有多个 tab）
    await page.evaluate(() => {
      const tabs = document.querySelectorAll("[class*='tab'], [class*='Tab']");
      for (const tab of tabs) {
        const t = (tab.innerText || tab.textContent || "").trim();
        if (t === "扫码登录" || t.includes("扫码")) {
          tab.click(); break;
        }
      }
    }).catch(() => {});
    await sleep(1000);

    // 截完整弹窗
    await page.screenshot({ path: QR_PATH });
    log(`📱 二维码截图: ${QR_PATH}`);
    log("   (用百度 APP 右上角 + 号 → 扫一扫，扫描页面右侧的二维码)");

    // Step 5: 轮询登录态
    const ok = await waitForLogin(page, browser);

    if (ok) {
      // 保存 cookies
      const cookies = await page.cookies();
      fs.writeFileSync(COOKIE_FILE, JSON.stringify(cookies, null, 2));
      log(`✅ Cookies 已保存 (${cookies.length} 条) → ${COOKIE_FILE}`);

      // 保存 localStorage
      const ls = await page.evaluate(() => {
        const data = {};
        try {
          for (let i = 0; i < localStorage.length; i++) {
            const k = localStorage.key(i);
            data[k] = localStorage.getItem(k);
          }
        } catch (_) {}
        return data;
      });
      fs.writeFileSync(LS_FILE, JSON.stringify(ls, null, 2));
      log(`✅ localStorage 已保存 → ${LS_FILE}`);

      // 最后再存一张登录后的截图
      await page.screenshot({ path: path.join(OUT, "00-logged-in.png") });
      log(`✅ 登录后截图 → ${path.join(OUT, "00-logged-in.png")}`);

      console.log("\n🎉 登录成功！现在可以运行 publish 自动发布了:");
      console.log("   node baijiahao-publish.js publish");
    } else {
      console.log("\n⏰ 等待超时（5 分钟），下次运行脚本会重新输出二维码。");
    }
  } catch (e) {
    log("❌ 异常:", e.message);
  } finally {
    await browser.close();
  }
}

main();
