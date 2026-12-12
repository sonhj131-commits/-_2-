import re
import requests

# 유튜버·요약·채널 향발 댓글 필터링 키워드
CREATOR_COMMENT_KEYWORDS = {
    "요약", "정리", "리캡", "편집", "목소리", "톤", "발음", "구독", "좋아요",
    "알림", "유튜버", "채널", "업로드", "고생", "수고", "감사", "고마워", "고맙",
}


def filter_drama_comments(texts, exclude_creator=True):
    """유튜버 요약·편집·채널 향발 댓글을 제외하고 실제 감상 댓글을 반환합니다."""
    if not exclude_creator:
        return texts, 0
    kept = [t for t in texts if not any(w in t for w in CREATOR_COMMENT_KEYWORDS)]
    return kept, len(texts) - len(kept)


def search_videos(api_key, query, max_videos):
    """YouTube Data API로 키워드 검색 후 영상 상세 정보 딕셔너리 목록을 반환합니다."""
    url = "https://www.googleapis.com/youtube/v3/search"
    params = {
        "part": "snippet",
        "q": query.strip(),
        "type": "video",
        "maxResults": max_videos,
        "key": api_key.strip(),
        "relevanceLanguage": "ko",
    }
    res = requests.get(url, params=params, timeout=8)
    res.raise_for_status()
    videos = []
    for item in res.json().get("items", []):
        vid = item.get("id", {}).get("videoId")
        if vid:
            snippet = item.get("snippet", {})
            videos.append({
                "video_id": vid,
                "title": snippet.get("title", ""),
                "channel": snippet.get("channelTitle", ""),
                "url": f"https://www.youtube.com/watch?v={vid}",
            })
    return videos


def fetch_comments(api_key, video_id, max_results=20):
    """특정 유튜브 영상의 댓글 목록을 수집합니다."""
    url = "https://www.googleapis.com/youtube/v3/commentThreads"
    params = {
        "part": "snippet",
        "videoId": video_id,
        "key": api_key.strip(),
        "maxResults": max_results,
        "textFormat": "plainText",
        "order": "relevance",
    }
    try:
        res = requests.get(url, params=params, timeout=8)
        res.raise_for_status()
    except requests.HTTPError:
        return []

    comments = []
    for item in res.json().get("items", []):
        text = re.sub(r"\s+", " ", item["snippet"]["topLevelComment"]["snippet"]["textDisplay"]).strip()
        if text:
            comments.append(text)
    return comments


def collect_stage_comments(api_key, query, max_videos):
    """키워드 검색을 통해 공개 전/후 단계별 댓글과 수집된 영상 메타데이터 목록을 반환합니다."""
    found_videos = search_videos(api_key, query, max_videos)
    comments = []
    for video in found_videos:
        vid_comments = fetch_comments(api_key, video["video_id"], max_results=20)
        video["collected_count"] = len(vid_comments)
        comments.extend(vid_comments)
    return comments, found_videos