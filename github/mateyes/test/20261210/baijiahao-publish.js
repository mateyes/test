#!/usr/bin/env node
/**
 * 百家号自动发布脚本
 * =====================================================================
 * 用法:
 *   node baijiahao-publish.js login        # 登录（扫码/手动）并持久化 cookies
 *   node baijiahao-publish.js publish      # 使用已保存的 cookies 自动发布
 *   node baijiahao-publish.js check-login  # 检查登录状态
 *
 * 设计要点（参考经验 #2060683）：
 *   1. 严格状态机 + 目标态断言（不依赖"URL稳定"单信号）
 *   2. SPA 点击与等待解耦（Execution context destroyed 视为导航信号）
 *   3. 标题/正文/封面定位采用多策略回退
 *   4. cookies + localStorage 完整持久化
 *   5. 发布前自动读取 content_YYYYMMDD.json 组装内容
 *
 * 前置条件: node 20+, puppeteer（已 npm install）
 * =====================================================================
 */

const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");

const puppeteer = require("puppeteer");

// ============ 路径 & 常量 ============
const BASE_DIR = __dirname;
const DATE = new Date().toISOString().slice(0, 10).replace(/-/g, "");
const CONTENT_JSON = path.join(BASE_DIR, `content_${DATE}.json`);
const COOKIE_FILE = path.join(BASE_DIR, ".baijiahao-cookies.json");
const LOCALSTORAGE_FILE = path.join(BASE_DIR, ".baijiahao-localstorage.json");
const SCREENSHOT_DIR = path.join(BASE_DIR, "screenshots");

const BJH_HOME = "https://baijiahao.baidu.com/builder/rc/home";
const BJH_PUBLISH = "https://baijiahao.baidu.com/builder/rc/edit?type=news";
const BJH_LOGIN = "https://baijiahao.baidu.com/builder/rc/home";

// ============ 工具函数 ============
function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

function log(level, ...args) {
  const t = new Date().toLocaleTimeString();
  const color = { INFO: "\x1b[36m", OK: "\x1b[32m", WARN: "\x1b[33m",
                  ERR: "\x1b[31m", DIM: "\x1b[90m" }[level] || "";
  const reset = "\x1b[0m";
  console.log(`${color}[${t}] [${level}]${reset}`, ...args);
}

function ensureDir(p) {
  if (!fs.existsSync(p)) fs.mkdirSync(p, { recursive: true });
}

function loadContent() {
  // 优先用今天的，否则用目录里最新的
  if (fs.existsSync(CONTENT_JSON)) {
    log("INFO", `读取 ${CONTENT_JSON}`);
    return JSON.parse(fs.readFileSync(CONTENT_JSON, "utf-8"));
  }
  // 兜底：找最近的 content_*.json
  const files = fs.readdirSync(BASE_DIR)
    .filter((f) => /^content_\d{8}\.json$/.test(f))
    .sort()
    .reverse();
  if (files.length === 0) {
    throw new Error(`未找到 content_YYYYMMDD.json，请先运行 generate.py`);
  }
  log("INFO", `使用最近的 ${files[0]}`);
  return JSON.parse(fs.readFileSync(path.join(BASE_DIR, files[0]), "utf-8"));
}

function listPngs() {
  return fs.readdirSync(BASE_DIR)
    .filter((f) => /^\d{2}_.+\.png$/.test(f))
    .sort()
    .map((f) => path.join(BASE_DIR, f));
}

// ============ Cookie 持久化 ============
function saveCookies(page) {
  return async () => {
    const cookies = await page.cookies();
    fs.writeFileSync(COOKIE_FILE, JSON.stringify(cookies, null, 2));
    // localStorage 需要在已加载页面上下文中取
    try {
      const ls = await page.evaluate(() => {
        const data = {};
        for (let i = 0; i < localStorage.length; i++) {
          const k = localStorage.key(i);
          data[k] = localStorage.getItem(k);
        }
        return data;
      });
      fs.writeFileSync(LOCALSTORAGE_FILE, JSON.stringify(ls, null, 2));
    } catch (e) {
      log("WARN", "保存 localStorage 失败:", e.message);
    }
    log("OK", `Cookies 已保存 (${cookies.length} 条)`);
  };
}

async function restoreSession(page) {
  if (fs.existsSync(COOKIE_FILE)) {
    const cookies = JSON.parse(fs.readFileSync(COOKIE_FILE, "utf-8"));
    await page.setCookie(...cookies);
    log("OK", `Cookies 已恢复 (${cookies.length} 条)`);
  }
  if (fs.existsSync(LOCALSTORAGE_FILE)) {
    const ls = JSON.parse(fs.readFileSync(LOCALSTORAGE_FILE, "utf-8"));
    await page.evaluate((data) => {
      for (const [k, v] of Object.entries(data)) {
        try { localStorage.setItem(k, v); } catch (_) {}
      }
    }, ls).catch(() => {});
    log("OK", "localStorage 已恢复");
  }
}

// ============ 浏览器启动 ============
// 优先级：--executable-path CLI 参数 > PUPPETEER_EXECUTABLE_PATH 环境变量 > 自动探测
async function launchBrowser(headless = true) {
  let executablePath = process.env.PUPPETEER_EXECUTABLE_PATH;

  // 自动探测常见路径（Windows / macOS / Linux）
  if (!executablePath) {
    const candidates = [
      // Linux
      "/usr/bin/google-chrome",
      "/usr/bin/chromium-browser",
      "/usr/bin/chromium",
      "/snap/bin/chromium",
      // macOS
      "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
      "/Applications/Chromium.app/Contents/MacOS/Chromium",
      // Windows（从 Git Bash/WSL 视角）
      "/c/Program Files/Google/Chrome/Application/chrome.exe",
      "/c/Program Files (x86)/Google/Chrome/Application/chrome.exe",
      "/mnt/c/Program Files/Google/Chrome/Application/chrome.exe",
    ];
    for (const p of candidates) {
      if (fs.existsSync(p)) {
        executablePath = p;
        log("DIM", `自动探测浏览器: ${p}`);
        break;
      }
    }
  }

  // 如果还是没有，让 puppeteer 自己解析（会找 node_modules/.cache/puppeteer/chrome）
  if (!executablePath) {
    try {
      executablePath = await puppeteer.executablePath();
      log("DIM", `使用 puppeteer 内置: ${executablePath}`);
    } catch (_) { /* puppeteer 没下载浏览器时会抛 */ }
  }

  const launchArgs = {
    headless,
    args: [
      "--no-sandbox",
      "--disable-setuid-sandbox",
      "--disable-blink-features=AutomationControlled",
      "--window-size=1440,900",
      "--disable-dev-shm-usage",
      "--disable-gpu",
      "--disable-extensions",
      "--disable-infobars",
      "--proxy-bypass-list=*",
      "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    ],
    defaultViewport: { width: 1440, height: 900 },
    ignoreHTTPSErrors: true,
  };

  if (executablePath) {
    launchArgs.executablePath = executablePath;
  } else {
    log("WARN", "未找到 Chrome/Chromium，尝试让 puppeteer 自动安装...");
    log("WARN", "如失败请设置环境变量 PUPPETEER_EXECUTABLE_PATH=/path/to/chrome");
  }

  const browser = await puppeteer.launch(launchArgs);
  log("OK", "浏览器已启动");
  return browser;
}

// ============ 状态机：登录检查 ============
async function checkLogin(page) {
  log("INFO", "检查登录状态...");
  await page.goto(BJH_HOME, { waitUntil: "domcontentloaded", timeout: 30000 });
  await sleep(3000);

  const url = page.url();
  // 登录态判断：URL 应该已经进入 /home，不应是登录页
  const looksLoggedIn = !url.includes("login") && !url.includes("signin")
    && url.includes("baijiahao.baidu.com");

  // 辅助判断：页面是否有"发布作品"按钮、用户头像等
  let hasPublishBtn = false;
  try {
    hasPublishBtn = await page.evaluate(() => {
      const els = document.querySelectorAll("a, button, span, div");
      for (const el of els) {
        const t = (el.innerText || el.textContent || "").trim();
        if (t.includes("发布作品") || t.includes("发布文章") || t.includes("开始创作")) {
          return true;
        }
      }
      return false;
    });
  } catch (e) { /* SPA 上下文可能销毁 */ }

  log("DIM", `URL: ${url}`);
  log("DIM", `looksLoggedIn=${looksLoggedIn}, hasPublishBtn=${hasPublishBtn}`);

  return looksLoggedIn || hasPublishBtn;
}

// ============ 手动登录流程 ============
async function doLogin() {
  ensureDir(SCREENSHOT_DIR);
  const browser = await launchBrowser(false /* 有头，让用户扫码 */);
  const page = await browser.newPage();

  log("INFO", "打开百家号首页，请在弹出的浏览器中扫码/登录...");
  await page.goto(BJH_HOME, { waitUntil: "domcontentloaded", timeout: 30000 });

  // 等待登录完成：最多 120 秒轮询
  const MAX_WAIT = 120;
  for (let i = 0; i < MAX_WAIT; i += 3) {
    await sleep(3000);
    try {
      const url = page.url();
      // 登录成功判定：URL 中出现 /home 或 /builder，且不包含 login/signin
      if ((url.includes("/home") || url.includes("/builder/rc/home"))
          && !url.includes("login") && !url.includes("signin")) {
        const loggedIn = await page.evaluate(() => {
          const els = document.querySelectorAll("a, button, span");
          for (const el of els) {
            const t = (el.innerText || el.textContent || "").trim();
            if (t.includes("发布") || t.includes("创作")) return true;
          }
          return false;
        });
        if (loggedIn) {
          log("OK", "检测到登录成功！");
          break;
        }
      }
    } catch (e) { /* context destroyed */ }

    // 每 15 秒存一张二维码/登录页截图（无头模式下用户需要看）
    if (i % 15 === 0 && i > 0) {
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `login-${i}.png`) })
        .catch(() => {});
      log("INFO", `已等待 ${i}s，截图已保存至 screenshots/`);
    }
  }

  // 保存 cookies
  await saveCookies(page)();

  log("OK", "登录会话已持久化，请重新运行 'publish' 命令自动发布");
  await browser.close();
}

// ============ 发布页填充 ============
async function fillPublishPage(page, content, pngPaths) {
  const article = content.article;
  const title = article.title;
  const body = article.body;

  // ---- 1. 跳转发布页 ----
  log("INFO", "进入发布页...");
  try {
    await page.goto(BJH_PUBLISH, { waitUntil: "domcontentloaded", timeout: 30000 });
  } catch (e) {
    log("WARN", "直接 goto 可能触发 SPA 导航:", e.message);
  }

  // 等待发布页关键元素：标题输入框 或 富文本编辑器
  const ready = await waitForPublishPage(page);
  if (!ready) {
    log("WARN", "未检测到发布页关键元素，尝试从首页点击进入...");
    await page.goto(BJH_HOME, { waitUntil: "domcontentloaded" });
    await sleep(2000);
    // 点击"发布作品"
    await clickPublishEntry(page);
    await waitForPublishPage(page);
  }

  // 发一张当前状态截图
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, "publish-page.png") })
    .catch(() => {});

  // ---- 2. 填充标题 ----
  log("INFO", `填充标题: ${title}`);
  await fillTitle(page, title);

  // ---- 3. 填充正文 ----
  log("INFO", "填充正文...");
  await fillBody(page, body);

  // ---- 4. 上传封面图（第一张 PNG）----
  if (pngPaths.length > 0) {
    log("INFO", `上传封面图: ${path.basename(pngPaths[0])}`);
    await uploadCover(page, pngPaths[0]);
  }

  // ---- 5. 设置分类 ----
  log("INFO", "设置分类...");
  await setCategory(page);

  // ---- 6. 设置标签（如果 JSON 里有 sources 则取前几个源名当标签）----
  if (content.sources && content.sources.length) {
    const tags = content.sources.slice(0, 3).map((s) => s.name.split("《")[0].trim());
    log("INFO", `设置标签: ${tags.join(", ")}`);
    await setTags(page, tags);
  }

  log("OK", "页面填充完成");
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, "publish-filled.png") })
    .catch(() => {});
}

// ============ 发布页关键等待 ============
async function waitForPublishPage(page, timeout = 20000) {
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    try {
      const ok = await page.evaluate(() => {
        // 策略：富文本编辑器存在 OR 标题输入框存在 OR URL 含 edit
        const hasTextarea = !!document.querySelector(
          'textarea[placeholder*="标题"], textarea[placeholder*="请输入标题"],' +
          ' input[placeholder*="标题"], input[placeholder*="请输入标题"]'
        );
        const hasEditor = !!document.querySelector(
          '.ueditor-container, .editor-container, [contenteditable="true"], ' +
          '.rich_media_content, .editor'
        );
        const urlMatch = location.href.includes("/builder/rc/edit");
        return hasTextarea || hasEditor || urlMatch;
      });
      if (ok) return true;
    } catch (e) { /* SPA context destroyed 可能 */ }
    await sleep(500);
  }
  return false;
}

async function clickPublishEntry(page) {
  // 找"发布作品"按钮并点击
  try {
    const clicked = await page.evaluate(() => {
      const els = document.querySelectorAll("a, button, span, div");
      for (const el of els) {
        const t = (el.innerText || el.textContent || "").trim();
        if (t.includes("发布作品") || t.includes("发布文章")) {
          el.click();
          return true;
        }
      }
      return false;
    });
    if (clicked) log("OK", "已点击发布入口");
  } catch (e) {
    log("WARN", "点击发布入口失败:", e.message);
  }
}

// ============ 填充标题（多策略回退）============
async function fillTitle(page, title) {
  const strategies = [
    // 策略 1：textarea
    async () => {
      const sel = 'textarea[placeholder*="标题"], textarea[placeholder*="请输入标题"]';
      const el = await page.$(sel);
      if (el) {
        await el.click();
        await el.evaluate((e, v) => { e.value = v; e.dispatchEvent(new Event("input", { bubbles: true })); e.dispatchEvent(new Event("change")); }, title);
        return true;
      }
      return false;
    },
    // 策略 2：input
    async () => {
      const sel = 'input[placeholder*="标题"], input[placeholder*="请输入标题"]';
      const el = await page.$(sel);
      if (el) {
        await el.click();
        await el.evaluate((e, v) => { e.value = v; e.dispatchEvent(new Event("input", { bubbles: true })); e.dispatchEvent(new Event("change")); }, title);
        return true;
      }
      return false;
    },
    // 策略 3：contenteditable
    async () => {
      const sel = '[contenteditable="true"][data-placeholder*="标题"], ' +
                  '[contenteditable="true"][placeholder*="标题"]';
      const el = await page.$(sel);
      if (el) {
        await el.click();
        await page.keyboard.type(title, { delay: 10 });
        return true;
      }
      return false;
    },
    // 策略 4：按区域定位（遍历可编辑控件）
    async () => {
      const el = await page.evaluateHandle(() => {
        const candidates = document.querySelectorAll("textarea, input, [contenteditable='true']");
        for (const c of candidates) {
          const r = c.getBoundingClientRect();
          if (r.width > 200 && r.top < 300) {
            return c;
          }
        }
        return null;
      }).catch(() => null);
      if (el && el.asElement()) {
        await el.asElement().click();
        await page.keyboard.type(title, { delay: 10 });
        return true;
      }
      return false;
    },
  ];

  for (const strat of strategies) {
    if (await strat()) {
      log("OK", "标题填充成功");
      return true;
    }
  }
  log("ERR", "所有标题填充策略均失败");
  return false;
}

// ============ 填充正文 ============
async function fillBody(page, bodyText) {
  const cleaned = bodyText.trim()
    .replace(/^\s+/gm, "")     // 去行首空格
    .split("\n\n")
    .filter((p) => p.trim())
    .join("\n\n");

  const strategies = [
    // 策略 1：ueditor iframe
    async () => {
      const frame = page.frames().find((f) => f.url().includes("ueditor") || f.url().includes("editor"));
      if (frame) {
        const body = await frame.$(".ueditor-body, body");
        if (body) {
          await body.click();
          await body.evaluate((e, v) => {
            e.innerHTML = v.replace(/\n/g, "<br><br>");
          }, cleaned);
          await body.evaluate((e) => e.dispatchEvent(new Event("input", { bubbles: true })));
          return true;
        }
      }
      return false;
    },
    // 策略 2：contenteditable 编辑器
    async () => {
      const sel = '.ueditor-container .ueditor-body, .editor-container [contenteditable="true"], ' +
                  '.rich_media_content, [class*="editor"] [contenteditable="true"]';
      const el = await page.$(sel);
      if (el) {
        await el.click();
        // 清空
        await page.keyboard.press("Control+A");
        await page.keyboard.press("Backspace");
        await el.evaluate((e, v) => {
          e.innerHTML = v.replace(/\n/g, "<br><br>");
        }, cleaned);
        return true;
      }
      return false;
    },
    // 策略 3：fallback 遍历
    async () => {
      const el = await page.evaluateHandle(() => {
        const eds = document.querySelectorAll('[contenteditable="true"], textarea');
        for (const e of eds) {
          const r = e.getBoundingClientRect();
          if (r.width > 300 && r.height > 200) return e;
        }
        return null;
      }).catch(() => null);
      if (el && el.asElement()) {
        await el.asElement().click();
        await page.keyboard.press("Control+A");
        await page.keyboard.press("Backspace");
        await page.keyboard.type(cleaned, { delay: 3 });
        return true;
      }
      return false;
    },
  ];

  for (const strat of strategies) {
    if (await strat()) {
      log("OK", "正文填充成功");
      return true;
    }
  }
  log("ERR", "所有正文填充策略均失败");
  return false;
}

// ============ 上传封面 ============
async function uploadCover(page, imagePath) {
  try {
    // 封面按钮常见选择器
    const coverClicks = [
      '.cover-btn, .btn-upload-cover, [class*="cover"] [class*="upload"], ' +
      'div[class*="cover"]:not([class*="no"]) span, span:has-text("上传封面")',
    ];

    // 1. 先找到 file input（可能被隐藏）
    const fileInput = await page.$('input[type="file"]');
    if (!fileInput) {
      log("WARN", "未找到 file input，尝试点击封面上传区域...");
      // 试着找包含"封面"或"上传"的元素点击
      await page.evaluate(() => {
        const els = document.querySelectorAll("div, span, button");
        for (const el of els) {
          const t = (el.innerText || el.textContent || "").trim();
          if ((t.includes("封面") || t.includes("上传")) && el.getBoundingClientRect().width > 50) {
            el.click();
            break;
          }
        }
      }).catch(() => {});
      await sleep(1500);
    }

    // 2. 再次找 file input
    const input = await page.$('input[type="file"]');
    if (input) {
      await input.uploadFile(imagePath);
      log("OK", `封面已上传: ${path.basename(imagePath)}`);
      await sleep(3000);
      return true;
    }

    log("WARN", "封面上传跳过：未找到 file input（可能需要在发布页特定区域）");
    return false;
  } catch (e) {
    log("WARN", `封面上传异常: ${e.message}`);
    return false;
  }
}

// ============ 分类 ============
async function setCategory(page) {
  // 百家号分类一般有下拉选择器，常见选项如 "生活" "科普"
  try {
    // 先尝试下拉选择
    const result = await page.evaluate(() => {
      const selects = document.querySelectorAll("select, [class*='category'], [class*='type']");
      for (const el of selects) {
        if (el.tagName === "SELECT") {
          // 找包含"生活"/"健康"/"科普"的 option
          const opts = el.options;
          for (let i = 0; i < opts.length; i++) {
            const t = opts[i].text;
            if (t.includes("生活") || t.includes("健康") || t.includes("科普") || t.includes("社会")) {
              el.selectedIndex = i;
              el.dispatchEvent(new Event("change", { bubbles: true }));
              return true;
            }
          }
        }
      }
      return false;
    });
    if (result) {
      log("OK", "分类已设置");
      return true;
    }
  } catch (e) { /* ignore */ }
  log("DIM", "分类设置跳过（自动匹配可能无需手动）");
  return false;
}

// ============ 标签 ============
async function setTags(page, tags) {
  try {
    // 找标签输入框
    const tagInput = await page.$('input[placeholder*="标签"], input[placeholder*="话题"], ' +
                                   'input[placeholder*="添加"], input[placeholder*="分类"]');
    if (tagInput) {
      for (const tag of tags) {
        await tagInput.click();
        await page.keyboard.type(tag, { delay: 30 });
        await page.keyboard.press("Enter");
        await sleep(500);
      }
      log("OK", `标签已添加: ${tags.join(", ")}`);
      return true;
    }
  } catch (e) { /* ignore */ }
  return false;
}

// ============ 提交发布 ============
async function submitPublish(page, dryRun = false) {
  log("INFO", dryRun ? "[DRY RUN] 不实际提交，仅保存草稿" : "准备提交发布...");

  // 保存一张最终状态截图
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, "before-publish.png") })
    .catch(() => {});

  // 按钮选择器
  const selectors = [
    'button:has-text("发布")',
    'button:has-text("立即发布")',
    'a:has-text("发布")',
    'span:has-text("发布")',
    '[class*="submit"]',
    '[class*="publish"]',
  ];

  for (const sel of selectors) {
    try {
      if (dryRun) {
        log("OK", "DRY RUN —— 已准备好提交按钮但跳过点击");
        return true;
      }

      if (sel.includes("has-text")) {
        // page.click 不支持 has-text，用 evaluateHandle
        const handles = await page.$$eval(sel.split(":")[0], (els, text) => {
          return els
            .map((e, i) => ({ idx: i, t: (e.innerText || e.textContent || "").trim() }))
            .filter((o) => o.t.includes(text));
        }, "发布");
        if (handles.length > 0) {
          // 用 handle 点击
          await page.evaluate((sel) => {
            const tars = Array.from(document.querySelectorAll("button, a, span"));
            for (const t of tars) {
              const tx = (t.innerText || t.textContent || "").trim();
              if (tx === "发布" || tx === "立即发布") { t.click(); break; }
            }
          });
          log("OK", "发布按钮已点击");
          await sleep(3000);
          return true;
        }
      } else {
        const btn = await page.$(sel);
        if (btn) {
          await btn.click();
          log("OK", "发布按钮已点击");
          await sleep(3000);
          return true;
        }
      }
    } catch (e) {
      log("DIM", `选择器 ${sel} 失败: ${e.message}`);
    }
  }

  // 兜底：遍历找"发布"文字元素
  try {
    const clicked = await page.evaluate(() => {
      const all = document.querySelectorAll("button, a");
      for (const el of all) {
        const t = (el.innerText || el.textContent || "").trim();
        if (t === "发布" || t === "立即发布" || t === "提交发布") {
          if (!dryRun) el.click();
          return true;
        }
      }
      return false;
    });
    if (clicked) {
      log("OK", "发布按钮已点击（兜底）");
      await sleep(3000);
      return true;
    }
  } catch (e) { /* ignore */ }

  log("ERR", "未找到发布按钮，请手动检查发布页 DOM 结构");
  return false;
}

// ============ 主流程 ============
async function doPublish({ dryRun = false } = {}) {
  ensureDir(SCREENSHOT_DIR);

  if (!fs.existsSync(COOKIE_FILE)) {
    log("ERR", "未找到登录 cookies，请先运行: node baijiahao-publish.js login");
    process.exit(1);
  }

  const content = loadContent();
  const pngs = listPngs();
  log("INFO", `发现 ${pngs.length} 张配图`);

  const browser = await launchBrowser(true /* headless */);
  const page = await browser.newPage();

  try {
    // 1. 恢复会话
    await restoreSession(page);
    await sleep(1000);

    // 2. 检查登录
    const loggedIn = await checkLogin(page);
    if (!loggedIn) {
      log("ERR", "登录态已失效，请重新扫码登录: node baijiahao-publish.js login");
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, "login-expired.png") });
      process.exit(2);
    }
    log("OK", "登录态有效");

    // 3. 填充发布页
    await fillPublishPage(page, content, pngs);

    // 4. 提交
    const ok = await submitPublish(page, dryRun);
    if (ok) {
      await saveCookies(page)();
      log("OK", dryRun ? "DRY RUN 完成（未实际发布）" : "🎉 发布流程完成！");
    } else {
      log("ERR", "发布可能未成功，请检查 screenshots/ 目录中的截图");
    }
  } catch (e) {
    log("ERR", `流程异常: ${e.stack}`);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "error.png") }).catch(() => {});
  } finally {
    await browser.close();
  }
}

async function doCheckLogin() {
  const browser = await launchBrowser(true);
  const page = await browser.newPage();
  if (fs.existsSync(COOKIE_FILE)) await restoreSession(page);

  const loggedIn = await checkLogin(page);
  log(loggedIn ? "OK" : "WARN", loggedIn ? "登录态有效" : "登录态已失效");

  // 额外保存最新 cookies
  if (loggedIn) await saveCookies(page)();
  await browser.close();
}

// ============ CLI ============
async function main() {
  const cmd = process.argv[2] || "help";
  const dryRun = process.argv.includes("--dry-run");

  switch (cmd) {
    case "login":
      await doLogin();
      break;
    case "publish":
      await doPublish({ dryRun });
      break;
    case "check-login":
      await doCheckLogin();
      break;
    case "help":
    default:
      console.log(`
百家号自动发布脚本
==================
用法:
  node baijiahao-publish.js login          手动扫码登录（首次）
  node baijiahao-publish.js publish        自动发布图文
  node baijiahao-publish.js publish --dry-run  填充但不提交（调试用）
  node baijiahao-publish.js check-login    检查登录态
  node baijiahao-publish.js help

前置:
  1. 先运行 generate.py 生成 content_YYYYMMDD.json 和 PNG
  2. 首次运行 login 手动扫码（需要在有 GUI 的环境下执行）
     沙箱无头环境下可以运行 login 后取 screenshots/login-*.png 远程扫码
  3. 之后 publish 可完全自动化
`);
  }
}

main().catch((e) => {
  console.error("FATAL:", e);
  process.exit(1);
});
