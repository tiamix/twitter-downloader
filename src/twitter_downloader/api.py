"""Twitter (X) 视频解析：调用 TweetDetail GraphQL API，提取视频信息。"""

import json
import re

import requests

# ====== 固定配置（过期后请手动更新这里） ======
COOKIE_HEADER = (
    "guest_id=v1%3A178677449834213412; "
    "__cuid=89abd7ca-63ab-4e07-9150-a4c8835baef3; "
    "__cf_bm=GP96IeAwwVbQ3FewLv6me2fRT10g6ak9lQV9IrvrX8w-1797836836.985977-1.0.1.1-BEGmCXtUelwbNthAY9cG8uzvPEGDla3vtf4yXq92UmJDHx.EVf6N1.PTg1fnrIBIGe7QXm0y7T7KEr.PzxgplUqnS_RM0RtVmZJap1mZZlrocXexrYRJpRdDZLAx10bD; "
    "gt=2134908562619113730"
)
GUEST_TOKEN = "2134908562619113730"

_HEADERS = {
    "accept": "*/*",
    "accept-language": "zh-CN,zh;q=0.9",
    "authorization": "Bearer AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA",
    "cache-control": "no-cache",
    "content-type": "application/json",
    "origin": "https://x.com",
    "pragma": "no-cache",
    "priority": "u=1, i",
    "referer": "https://x.com/",
    "sec-ch-ua": '"Google Chrome";v="159", "Not/A)Brand";v="8", "Chromium";v="159"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"macOS"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-site",
    "timezone": "Asia/Shanghai",
    "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
    "x-client-transaction-id": "jI2Du1UM2ccYnkd4dGbBjg/0PXYXWgrpFH9l2Y+qh4ocPizJ2sSq4CQdHtg/OMOLBEPgVYoAwZJRfx5U4EWeK2POa805jw",
    "x-guest-token": GUEST_TOKEN,
    "x-twitter-active-user": "yes",
    "x-twitter-client-language": "zh-cn",
    "cookie": COOKIE_HEADER,
}

_VARIABLE_KEYS = [
    ("__relay_internal__pv__xclientsfeaturesappviewerisloggedinrelayprovider", False),
    ("__relay_internal__pv__xclientsfeaturestweetcomponentssupplementaryframeenabledrelayprovider", False),
    ("__relay_internal__pv__replydownvoteenabledrelayprovider", False),
    ("__relay_internal__pv__xclientsfeaturestweetcomponentspostctapostctafetchenabledrelayprovider", False),
    ("__relay_internal__pv__xclientsfeaturestweetcomponentsgrokanalyzepostrelayprovider", True),
    ("__relay_internal__pv__xclientsfeaturestranslationgroktranslatedpostenabledrelayprovider", True),
    ("__relay_internal__pv__xclientsfeaturestranslationnoteautotranslationenabledrelayprovider", True),
    ("__relay_internal__pv__brandpartnerlabelenabledrelayprovider", False),
    ("__relay_internal__pv__brandpartnerreviewenabledrelayprovider", False),
    ("__relay_internal__pv__xclientsfeaturestweetcomponentsmediavideochaptersfetchenabledrelayprovider", False),
    ("__relay_internal__pv__composerv2enabledrelayprovider", False),
    ("__relay_internal__pv__xclientsfeaturestweetliveeventpostcontextliveeventpostcontextenabledrelayprovider", True),
    ("__relay_internal__pv__xclientsfeaturestweetsportspostcontextenabledrelayprovider", True),
    ("__relay_internal__pv__timelineuserbioautotranslationrelayprovider", True),
]

URL_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:twitter\.com|x\.com)/\S*?/status(?:es)?/(\d+)", re.IGNORECASE)


def extract_tweet_id(text: str) -> str | None:
    """从链接或纯数字中提取推文 ID。"""
    text = (text or "").strip()
    if text.isdigit():
        return text
    m = URL_RE.search(text)
    return m.group(1) if m else None


def _build_variables(focal_tweet_id: str) -> str:
    variables = {
        "cursor": None,
        "focalTweetId": focal_tweet_id,
        "rankingMode": None,
        "referrer": None,
        "ruxContext": None,
        "withFocalTweet": True,
        "withRuxInjections": None,
        **dict(_VARIABLE_KEYS),
    }
    return json.dumps(variables, separators=(",", ":"))


def _iter_tweet_results(root: dict):
    conversation = (
        root.get("data", {}).get("threaded_conversation_with_injections_v2", {})
    )
    for instruction in conversation.get("instructions", []):
        for entry in instruction.get("entries") or []:
            result = (
                entry.get("content", {})
                .get("itemContent", {})
                .get("tweet_results", {})
                .get("result")
            )
            if result:
                # 转发等嵌套结构，往里探一层
                yield result
                inner = (
                    result.get("tweet_results", {})
                    .get("result")
                )
                if inner:
                    yield inner


def _variant_label(variant: dict) -> str:
    url = variant.get("url", "")
    m = re.search(r"/(\d{3,4}x\d{3,4})/", url)
    res = m.group(1) if m else None
    bitrate = variant.get("bitrate")
    if res:
        label = res.split("x")[0] + "p"
        if bitrate:
            label += f" · {bitrate // 1000}kbps"
        return label
    if bitrate:
        return f"{bitrate // 1000}kbps"
    return "未知清晰度"


def _build_headers(auth_token: str | None = None, ct0: str | None = None) -> dict:
    """登录态优先：传入 auth_token/ct0 时构造登录请求头（不落盘，仅本次使用）。"""
    if not (auth_token and ct0):
        return _HEADERS
    h = dict(_HEADERS)
    h.pop("x-guest-token", None)
    h["cookie"] = f"auth_token={auth_token}; ct0={ct0}"
    h["x-csrf-token"] = ct0
    return h


# 动态获取游客 Token（guest token 有有效期，不能写死；进程内缓存复用）
_guest_token_cache = {"token": None}


def _activate_guest_token() -> str:
    """用公开 Bearer Token 调 guest/activate.json 领取新的游客 Token。"""
    if _guest_token_cache["token"]:
        return _guest_token_cache["token"]
    r = requests.post(
        "https://api.x.com/1.1/guest/activate.json",
        headers={
            "authorization": _HEADERS["authorization"],
            "user-agent": _HEADERS["user-agent"],
        },
        timeout=30,
    )
    token = (r.json() or {}).get("guest_token")
    if not token:
        raise RuntimeError(f"获取游客 Token 失败：{r.status_code} {r.text[:200]}")
    _guest_token_cache["token"] = token
    return token


def _get_guest_headers() -> dict:
    """游客模式请求头：动态领取 guest token（失败时退回写死的备用值）。"""
    try:
        token = _activate_guest_token()
    except Exception:
        token = GUEST_TOKEN  # noqa: F841
    h = dict(_HEADERS)
    h["x-guest-token"] = token
    h["cookie"] = h["cookie"].replace(GUEST_TOKEN, token) if GUEST_TOKEN in h["cookie"] else h["cookie"]
    return h


def get_tweet_detail(tweet_id: str, auth_token: str | None = None, ct0: str | None = None) -> dict:
    """调用 API 并整理出推文元信息与视频 variant 列表。

    auth_token/ct0 为用户自己的登录 Cookie（可选）：传入后可解析敏感内容等
    需要登录态的推文；后端仅在本次请求中使用，不存储。
    """
    params = {"variables": _build_variables(tweet_id)}
    headers = _build_headers(auth_token, ct0) if (auth_token and ct0) else _get_guest_headers()
    response = requests.get(
        "https://api.x.com/graphql/EPqEz6z4WlUBptr1zuatYA/TweetDetail",
        params=params,
        headers=headers,
        timeout=30,
    )
    if response.status_code != 200:
        mode = "登录 Cookie" if (auth_token and ct0) else "游客 Token"
        raise RuntimeError(
            f"API 返回 {response.status_code}（{mode}模式）。"
            f"{'auth_token 可能填错/填反/已过期，或与 ct0 不属于同一登录会话' if auth_token and ct0 else '游客 Token 可能已过期，请在 Cookie 设置中配置登录 Cookie'}：{response.text[:200]}"
        )

    root = response.json()
    # 按推文 ID 精确匹配：只取链接指向的那条推文（焦点推文）
    # media_entities2 是媒体列表（可能含图片+视频），遍历找到带视频的项
    # 墓碑结构（TweetTombstone）：推文因敏感内容/删除/受限而不可见
    tweet_result = None
    video_info = None
    tombstone = None
    for result in _iter_tweet_results(root):
        if result.get("__typename") == "TweetTombstone":
            if tombstone is None:
                tombstone = result.get("tombstone") or {}
            continue
        if result.get("rest_id") != tweet_id:
            continue
        tweet_result = result
        for entity in result.get("media_entities2") or []:
            vid = entity.get("video_info")
            if vid and vid.get("variants"):
                video_info = vid
                break
        break

    if tweet_result is None:
        if tombstone and tombstone.get("__typename") == "BlurredMediaTombstone":
            raise RuntimeError(
                "该推文包含敏感内容，X 未返回视频数据。"
                "可在 X 网页版「设置 → 隐私和安全」开启「显示可能包含敏感内容的媒体」后重试。"
            )
        reason = ""
        if tombstone:
            t = tombstone.get("text") or {}
            reason = t.get("text") if isinstance(t, dict) else str(t)
        if reason:
            raise RuntimeError(f"该推文不可访问（{reason}）。")
        if tombstone:
            raise RuntimeError("该推文不可访问（被 X 限制展示）。")
        raise RuntimeError("响应中未找到链接指向的推文，接口返回结构可能已变化。")
    if not video_info:
        raise RuntimeError("该推文中没有找到视频。")

    core = (
        tweet_result.get("core", {})
        .get("user_results", {})
        .get("result", {})
        .get("core", {})
    )
    # 封面图优先取视频所在媒体项的缩略图（amplify_video_thumb），否则退回第一个媒体项
    entities = tweet_result.get("media_entities2") or []
    video_entity = next((e for e in entities if e.get("video_info")), None)
    media_entity = video_entity or (entities[0] if entities else {})
    thumbnail = media_entity.get("media_url_https") or None
    variants = []
    for v in video_info.get("variants", []):
        if v.get("content_type") == "application/x-mpegURL":
            continue  # HLS 播放列表无法直接下载，只保留 mp4
        variants.append(
            {
                "content_type": v.get("content_type"),
                "bitrate": v.get("bitrate"),
                "url": v.get("url"),
                "label": _variant_label(v),
            }
        )
    # 清晰度从高到低
    variants.sort(key=lambda x: x.get("bitrate") or 0, reverse=True)

    duration_sec = round(video_info.get("duration_millis", 0) / 1000)
    full_text = (tweet_result.get("legacy", {}) or {}).get("full_text", "") or ""

    return {
        "tweet_id": tweet_id,
        "duration_sec": duration_sec,
        "screen_name": core.get("screen_name", ""),
        "user_name": core.get("name", ""),
        "text": full_text,
        "thumbnail": thumbnail,
        "variants": variants,
    }
