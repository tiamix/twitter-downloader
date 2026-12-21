"""Web 服务：把视频解析封装成网页。"""

import re
from urllib.parse import quote

import requests
from flask import Flask, Response, jsonify, request
from werkzeug.exceptions import BadRequest

from .api import extract_tweet_id, get_tweet_detail

app = Flask(
    __name__,
    static_folder="static",
    static_url_path="",
)

# 下载代理只允许 twimg 视频域名，防止 SSRF
_ALLOWED_HOST_RE = re.compile(r"^https://video\.twimg\.com/", re.IGNORECASE)


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.post("/api/parse")
def api_parse():
    try:
        data = request.get_json(force=True)
        url = (data.get("url") or "").strip()
    except (BadRequest, AttributeError):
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

    # 文件名只保留安全字符
    safe_name = re.sub(r'[\\/:*?"<>|\s]+', "_", filename) or "video.mp4"
    if not safe_name.lower().endswith(".mp4"):
        safe_name += ".mp4"

    upstream = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/159.0.0.0 Safari/537.36"},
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


def main():
    # 开发服务器，本机使用
    app.run(host="127.0.0.1", port=5100, debug=False)


if __name__ == "__main__":
    main()
