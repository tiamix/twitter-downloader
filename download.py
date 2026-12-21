import json

import requests

cookies = {
    'guest_id': 'v1%3A178677449834213412',
    '__cuid': '89abd7ca-63ab-4e07-9150-a4c8835baef3',
    '__cf_bm': 'GP96IeAwwVbQ3FewLv6me2fRT10g6ak9lQV9IrvrX8w-1797836836.985977-1.0.1.1-BEGmCXtUelwbNthAY9cG8uzvPEGDla3vtf4yXq92UmJDHx.EVf6N1.PTg1fnrIBIGe7QXm0y7T7KEr.PzxgplUqnS_RM0RtVmZJap1mZZlrocXexrYRJpRdDZLAx10bD',
    'gt': '2134908562619113730',
}

def get_detail(focalTweetId):
    headers = {
        'accept': '*/*',
        'accept-language': 'zh-CN,zh;q=0.9',
        'authorization': 'Bearer AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA',
        'cache-control': 'no-cache',
        'content-type': 'application/json',
        'origin': 'https://x.com',
        'pragma': 'no-cache',
        'priority': 'u=1, i',
        'referer': 'https://x.com/',
        'sec-ch-ua': '"Google Chrome";v="159", "Not/A)Brand";v="8", "Chromium";v="159"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"macOS"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-site',
        'timezone': 'Asia/Shanghai',
        'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36',
        'x-client-transaction-id': 'jI2Du1UM2ccYnkd4dGbBjg/0PXYXWgrpFH9l2Y+qh4ocPizJ2sSq4CQdHtg/OMOLBEPgVYoAwZJRfx5U4EWeK2POa805jw',
        'x-guest-token': '2134908562619113730',
        'x-twitter-active-user': 'yes',
        'x-twitter-client-language': 'zh-cn',
        # 'cookie': 'guest_id=v1%3A178677449834213412; __cuid=89abd7ca-63ab-4e07-9150-a4c8835baef3; __cf_bm=GP96IeAwwVbQ3FewLv6me2fRT10g6ak9lQV9IrvrX8w-1797836836.985977-1.0.1.1-BEGmCXtUelwbNthAY9cG8uzvPEGDla3vtf4yXq92UmJDHx.EVf6N1.PTg1fnrIBIGe7QXm0y7T7KEr.PzxgplUqnS_RM0RtVmZJap1mZZlrocXexrYRJpRdDZLAx10bD; gt=2134908562619113730',
    }
    variables = {
        "cursor": None,
        "focalTweetId": focalTweetId,
        "rankingMode": None,
        "referrer": None,
        "ruxContext": None,
        "withFocalTweet": True,
        "withRuxInjections": None,
        "__relay_internal__pv__xclientsfeaturesappviewerisloggedinrelayprovider": False,
        "__relay_internal__pv__xclientsfeaturestweetcomponentssupplementaryframeenabledrelayprovider": False,
        "__relay_internal__pv__replydownvoteenabledrelayprovider": False,
        "__relay_internal__pv__xclientsfeaturestweetcomponentspostctapostctafetchenabledrelayprovider": False,
        "__relay_internal__pv__xclientsfeaturestweetcomponentsgrokanalyzepostrelayprovider": True,
        "__relay_internal__pv__xclientsfeaturestranslationgroktranslatedpostenabledrelayprovider": True,
        "__relay_internal__pv__xclientsfeaturestranslationnoteautotranslationenabledrelayprovider": True,
        "__relay_internal__pv__brandpartnerlabelenabledrelayprovider": False,
        "__relay_internal__pv__brandpartnerreviewenabledrelayprovider": False,
        "__relay_internal__pv__xclientsfeaturestweetcomponentsmediavideochaptersfetchenabledrelayprovider": False,
        "__relay_internal__pv__composerv2enabledrelayprovider": False,
        "__relay_internal__pv__xclientsfeaturestweetliveeventpostcontextliveeventpostcontextenabledrelayprovider": True,
        "__relay_internal__pv__xclientsfeaturestweetsportspostcontextenabledrelayprovider": True,
        "__relay_internal__pv__timelineuserbioautotranslationrelayprovider": True
    }
    variables_str = json.dumps(variables, separators=(',', ':'))
    # print(variables_str)

    params = {
        # 'variables': '{"cursor":null,"focalTweetId":"2134502568089018453","rankingMode":null,"referrer":null,"ruxContext":null,"withFocalTweet":true,"withRuxInjections":null,"__relay_internal__pv__xclientsfeaturesappviewerisloggedinrelayprovider":false,"__relay_internal__pv__xclientsfeaturestweetcomponentssupplementaryframeenabledrelayprovider":false,"__relay_internal__pv__replydownvoteenabledrelayprovider":false,"__relay_internal__pv__xclientsfeaturestweetcomponentspostctapostctafetchenabledrelayprovider":false,"__relay_internal__pv__xclientsfeaturestweetcomponentsgrokanalyzepostrelayprovider":true,"__relay_internal__pv__xclientsfeaturestranslationgroktranslatedpostenabledrelayprovider":true,"__relay_internal__pv__xclientsfeaturestranslationnoteautotranslationenabledrelayprovider":true,"__relay_internal__pv__brandpartnerlabelenabledrelayprovider":false,"__relay_internal__pv__brandpartnerreviewenabledrelayprovider":false,"__relay_internal__pv__xclientsfeaturestweetcomponentsmediavideochaptersfetchenabledrelayprovider":false,"__relay_internal__pv__composerv2enabledrelayprovider":false,"__relay_internal__pv__xclientsfeaturestweetliveeventpostcontextliveeventpostcontextenabledrelayprovider":true,"__relay_internal__pv__xclientsfeaturestweetsportspostcontextenabledrelayprovider":true,"__relay_internal__pv__timelineuserbioautotranslationrelayprovider":true}',
        'variables': variables_str,
    }
    # print(params['variables'])

    response = requests.get(
        'https://api.x.com/graphql/EPqEz6z4WlUBptr1zuatYA/TweetDetail',
        params=params,
        cookies=cookies,
        headers=headers,
    )
    print(response.text)
    print(response.status_code)
    root = response.json()
    # root.data.threaded_conversation_with_injections_v2.instructions[1].entries[0].content.itemContent.tweet_results.result.media_entities2[0].video_info
    try:
        video_info = (
            root["data"]["threaded_conversation_with_injections_v2"]
            ["instructions"][1]["entries"][0]
            ["content"]["itemContent"]["tweet_results"]["result"]
            ["media_entities2"][0]["video_info"]
        )
    except (KeyError, IndexError, TypeError):
        video_info = None
    if not video_info:
        print("没有找到视频。")
        return
    print(video_info)
    sec = video_info['duration_millis']/1000
    print(f"时长：{sec}秒")
    variants = video_info['variants']
    # 下载选择
    for variant in variants:
        print(variant['content_type'], variant['url'])


if __name__ == '__main__':
    # https://x.com/msjiaozhu/status/2134502568089018453
    get_detail(2134502568089018453)