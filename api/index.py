"""Vercel Flask 应用入口：Twitter 视频下载器（单应用承载全部路由）。

与本地版共用同一份解析逻辑（src/twitter_downloader/api.py）和前端
（src/twitter_downloader/static/index.html），本文件只做薄适配层。
"""

import os
import re
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)
sys.path.insert(0, os.path.join(REPO_ROOT, 'src'))

import requests
from flask import Flask, Response, jsonify, request

from twitter_downloader.api import extract_tweet_id, get_tweet_detail

app = Flask(__name__)

_ALLOWED_HOST_RE = re.compile(r"^https://video\.twimg\.com/", re.IGNORECASE)


@app.get("/")
def index():
    with open(os.path.join(REPO_ROOT, "src/twitter_downloader/static/index.html"), "rb") as f:
        return Response(f.read(), content_type="text/html; charset=utf-8")


_PWA_FILES = {
    "manifest.json": "application/manifest+json",
    "sw.js": "application/javascript",
    "icon-192.png": "image/png",
    "icon-512.png": "image/png",
    "bookmarklet.html": "text/html; charset=utf-8",
}


@app.get("/<path:filename>")
def pwa_static(filename: str):
    ctype = _PWA_FILES.get(filename)
    if not ctype:
        return jsonify({"error": "not found"}), 404
    with open(os.path.join(REPO_ROOT, "src/twitter_downloader/static", filename), "rb") as f:
        return Response(f.read(), content_type=ctype)


@app.post("/api/parse")
def api_parse():
    try:
        data = request.get_json(force=True)
        url = (data.get("url") or "").strip()
    except AttributeError:
        return jsonify({"error": "请求格式错误"}), 400

    if not url:
        return jsonify({"error": "请输入推文链接"}), 400

    tweet_id = extract_tweet_id(url)
    if not tweet_id:
        return jsonify({"error": "无法从链接中识别出推文 ID，请检查链接格式"}), 400

    auth_token = request.headers.get("x-auth-token") or None
    ct0 = request.headers.get("x-ct0") or None

    try:
        detail = get_tweet_detail(tweet_id, auth_token=auth_token, ct0=ct0)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 502
    except Exception as e:  # noqa: BLE001
        return jsonify({"error": f"解析失败：{e}"}), 502

    return jsonify(detail)


@app.get("/api/download")
def api_download():
    url = request.args.get("url", "")
    filename = request.args.get("filename", "")
    if not _ALLOWED_HOST_RE.match(url):
        return jsonify({"error": "非法的下载地址"}), 400

    safe_name = re.sub(r'[\\/:*?"<>|\s]+', "_", filename) or "video.mp4"
    if not safe_name.lower().endswith(".mp4"):
        safe_name += ".mp4"

    upstream = requests.get(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/159.0.0.0 Safari/537.36"
        },
        stream=True,
        timeout=60,
    )
    if upstream.status_code != 200:
        return jsonify({"error": f"视频源返回 {upstream.status_code}"}), 502

    def stream():
        for chunk in upstream.iter_content(chunk_size=256 * 1024):
            if chunk:
                yield chunk

    return Response(
        stream(),
        content_type=upstream.headers.get("content-type", "video/mp4"),
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(safe_name)}",
            "Cache-Control": "no-cache",
        },
    )


HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Twitter 视频下载器</title>
  <style>
    :root {
      color-scheme: dark;
      --bg: #0f1117;
      --card: #1a1d27;
      --border: #2a2e3d;
      --text: #e7e9ee;
      --muted: #8b90a0;
      --accent: #4c8dff;
      --accent-hover: #6ba0ff;
    }
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body {
      font-family: -apple-system, "PingFang SC", "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
      display: flex;
      justify-content: center;
      padding: 48px 20px;
    }
    .container { width: 100%; max-width: 640px; }
    h1 { font-size: 26px; margin-bottom: 6px; }
    .subtitle { color: var(--muted); font-size: 14px; margin-bottom: 28px; }

    .input-row { display: flex; gap: 10px; }
    input[type="text"] {
      flex: 1;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 13px 16px;
      color: var(--text);
      font-size: 15px;
      outline: none;
      transition: border-color .15s;
    }
    input[type="text"]:focus { border-color: var(--accent); }
    button {
      background: var(--accent);
      border: none;
      border-radius: 10px;
      color: #fff;
      font-size: 15px;
      font-weight: 600;
      padding: 13px 24px;
      cursor: pointer;
      transition: background .15s;
      white-space: nowrap;
    }
    button:hover { background: var(--accent-hover); }
    button:disabled { opacity: .55; cursor: not-allowed; }

    .status { margin-top: 14px; font-size: 14px; color: var(--muted); min-height: 20px; }
    .status.error { color: #ff7a7a; }

    .card {
      margin-top: 20px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 20px;
      display: none;
    }
    .card.show { display: block; }

    .thumb {
      display: block;
      width: 100%;
      border-radius: 10px;
      border: 1px solid var(--border);
      margin-bottom: 14px;
    }

    .meta-text { font-size: 14px; line-height: 1.6; color: var(--text); margin-bottom: 12px; word-break: break-word; white-space: pre-wrap; }
    .meta-sub { font-size: 13px; color: var(--muted); margin-bottom: 14px; }

    .variant {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 12px 14px;
      border: 1px solid var(--border);
      border-radius: 10px;
      margin-top: 10px;
    }
    .variant-label { font-weight: 600; font-size: 15px; }
    .variant-url { color: var(--muted); font-size: 12px; margin-top: 3px; max-width: 340px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .dl-btn { font-size: 14px; padding: 9px 18px; border-radius: 8px; }
  </style>
</head>
<body>
  <div class="container">
    <h1>Twitter 视频下载器</h1>
    <p class="subtitle">粘贴推文链接（x.com / twitter.com），解析后选择清晰度下载</p>

    <div class="input-row">
      <input type="text" id="url" placeholder="https://x.com/xxx/status/1234567890" autofocus>
      <button id="parse-btn" onclick="parse()">解析</button>
    </div>
    <div class="status" id="status"></div>

    <div class="card" id="result">
      <img id="thumb" class="thumb" alt="视频封面预览" style="display:none;">
      <div class="meta-text" id="meta-text"></div>
      <div class="meta-sub" id="meta-sub"></div>
      <div id="variants"></div>
    </div>
  </div>

  <script>
    const input = document.getElementById('url');
    const btn = document.getElementById('parse-btn');
    const statusEl = document.getElementById('status');
    const card = document.getElementById('result');

    input.addEventListener('keydown', e => { if (e.key === 'Enter') parse(); });

    function setStatus(msg, isError) {
      statusEl.textContent = msg || '';
      statusEl.className = 'status' + (isError ? ' error' : '');
    }

    function fmtDuration(sec) {
      const m = Math.floor(sec / 60), s = sec % 60;
      return m > 0 ? `${m}分${s}秒` : `${s}秒`;
    }

    async function parse() {
      const url = input.value.trim();
      if (!url) { setStatus('请输入推文链接', true); return; }
      btn.disabled = true;
      setStatus('解析中…');
      card.classList.remove('show');
      try {
        const res = await fetch('/api/parse', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ url })
        });
        const data = await res.json();
        if (!res.ok) { setStatus(data.error || '解析失败', true); return; }
        setStatus('解析成功 ✓');
        render(data);
      } catch (err) {
        setStatus('请求失败：' + err.message, true);
      } finally {
        btn.disabled = false;
      }
    }

    function render(data) {
      const thumb = document.getElementById('thumb');
      if (data.thumbnail) {
        thumb.src = data.thumbnail;
        thumb.style.display = 'block';
      } else {
        thumb.style.display = 'none';
      }
      const metaText = document.getElementById('meta-text');
      const metaSub = document.getElementById('meta-sub');
      metaText.textContent = data.text || '';
      metaSub.textContent =
        (data.screen_name ? '@' + data.screen_name : '') +
        (data.user_name ? ' · ' + data.user_name : '') +
        ' · 时长 ' + fmtDuration(data.duration_sec);

      const box = document.getElementById('variants');
      box.innerHTML = '';
      data.variants.forEach((v, i) => {
        const row = document.createElement('div');
        row.className = 'variant';

        const left = document.createElement('div');
        const label = document.createElement('div');
        label.className = 'variant-label';
        label.textContent = v.label + (i === 0 ? '（推荐）' : '');
        const urlEl = document.createElement('div');
        urlEl.className = 'variant-url';
        urlEl.textContent = v.url;
        left.appendChild(label);
        left.appendChild(urlEl);

        const btn = document.createElement('button');
        btn.className = 'dl-btn';
        btn.textContent = '下载';
        btn.onclick = () => {
          const base = (data.screen_name || data.tweet_id) + '_' + data.tweet_id + '_' + v.label.split(' ')[0];
          const params = new URLSearchParams({ url: v.url, filename: base });
          window.location.href = '/api/download?' + params.toString();
        };

        row.appendChild(left);
        row.appendChild(btn);
        box.appendChild(row);
      });
      card.classList.add('show');
    }

    // ===== 剪贴板监控：定时轮询（浏览器无剪贴板变更事件 API） =====
    const TWEET_URL_RE = /((?:https?:\/\/)?(?:www\.)?(?:twitter\.com|x\.com)\/[^\s]*\/status(?:es)?\/\d+)/i;
    let lastClip = '';
    let clipboardHintShown = false;
    let parsing = false;

    const origParse = parse;
    parse = function () {
      parsing = true;
      const done = () => { parsing = false; };
      const p = origParse.apply(this, arguments);
      if (p && p.finally) p.finally(done); else done();
      return p;
    };

    async function pollClipboard() {
      if (parsing) return;
      let text;
      try {
        text = await navigator.clipboard.readText();
      } catch (e) {
        // 权限被拒或不支持（Firefox/Safari）：只提示一次，不影响手动粘贴
        if (!clipboardHintShown) {
          clipboardHintShown = true;
          if (!statusEl.textContent) {
            setStatus('提示：剪贴板自动读取不可用（浏览器未授权或不支持），可手动粘贴链接');
          }
        }
        return;
      }
      text = (text || '').trim();
      if (!text || text === lastClip) return;
      lastClip = text;

      const m = text.match(TWEET_URL_RE);
      if (!m) return;
      const url = m[1];
      if (url === input.value.trim()) return;
      input.value = url;
      parse();
    }
    setInterval(pollClipboard, 1000);
  </script>
</body>
</html>
"""