import csv
import io


def build_summary_csv(result, pre_kw, post_kw):
    """공개 전후 요약 수치와 상위 키워드 빈도표를 UTF-8 BOM CSV로 변환합니다."""
    buf = io.StringIO()
    writer = csv.writer(buf)

    pre_sum = result["pre_sum"]
    post_sum = result["post_sum"]

    writer.writerow(["[1] 공개 전후 감성 요약 비교 (AI 문맥 분석 기반)"])
    writer.writerow(["구분", "분석 댓글 수", "제외된 유튜버 댓글 수", "평균 긍정 지수(100점)", "긍정 댓글 수", "부정 댓글 수", "긍정 비율(%)", "부정 비율(%)"])
    writer.writerow([
        "공개 전",
        len(result["pre_texts"]),
        result["pre_removed"],
        pre_sum["avg_score"],
        pre_sum["pos_count"],
        pre_sum["neg_count"],
        pre_sum["pos_ratio"],
        pre_sum["neg_ratio"],
    ])
    writer.writerow([
        "공개 후",
        len(result["post_texts"]),
        result["post_removed"],
        post_sum["avg_score"],
        post_sum["pos_count"],
        post_sum["neg_count"],
        post_sum["pos_ratio"],
        post_sum["neg_ratio"],
    ])
    writer.writerow([])

    writer.writerow(["[2] 상위 핵심 키워드 빈도표 (Top 20)"])
    writer.writerow(["순위", "공개 전 키워드", "공개 전 가중빈도", "공개 후 키워드", "공개 후 가중빈도"])
    pre_top = pre_kw.most_common(20)
    post_top = post_kw.most_common(20)
    max_len = max(len(pre_top), len(post_top))
    for i in range(max_len):
        w_pre, c_pre = pre_top[i] if i < len(pre_top) else ("", "")
        w_post, c_post = post_top[i] if i < len(post_top) else ("", "")
        writer.writerow([i + 1, w_pre, c_pre, w_post, c_post])

    return buf.getvalue().encode("utf-8-sig")


def build_comments_csv(pre_texts, post_texts):
    """분석에 사용된 공개 전후 댓글 원문 목록을 UTF-8 BOM CSV로 변환합니다."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["시기", "번호", "댓글 내용"])
    for idx, t in enumerate(pre_texts, 1):
        writer.writerow(["공개 전", idx, t])
    for idx, t in enumerate(post_texts, 1):
        writer.writerow(["공개 후", idx, t])
    return buf.getvalue().encode("utf-8-sig")


def build_text_report(result, pre_kw, post_kw):
    """보고서 작성에 바로 활용할 수 있는 텍스트 요약 리포트를 생성합니다."""
    title = result["title"]
    pre_sum = result["pre_sum"]
    post_sum = result["post_sum"]
    diff_score = round(post_sum["avg_score"] - pre_sum["avg_score"], 1)
    diff_ratio = round(post_sum["pos_ratio"] - pre_sum["pos_ratio"], 1)

    lines = [
        "==================================================",
        f"[{title}] 공개 전후 반응 분석 요약 리포트 (AI 문맥 추론)",
        "==================================================",
        "",
        "1. 수집 데이터 현황",
        f"- 공개 전 분석 댓글: {len(result['pre_texts'])}건 (유튜버 반응 {result['pre_removed']}건 제외)",
        f"- 공개 후 분석 댓글: {len(result['post_texts'])}건 (유튜버 반응 {result['post_removed']}건 제외)",
        "",
        "2. 공개 전후 감성 지수 및 긍정 비율 변화",
        f"- 평균 긍정 지수: 공개 전 {pre_sum['avg_score']:.1f}점 -> 공개 후 {post_sum['avg_score']:.1f}점 ({diff_score:+.1f}점)",
        f"- 긍정 댓글 비율: 공개 전 {pre_sum['pos_ratio']:.1f}% ({pre_sum['pos_count']}건) -> 공개 후 {post_sum['pos_ratio']:.1f}% ({post_sum['pos_count']}건) ({diff_ratio:+.1f}%p)",
        "",
        "3. 주요 키워드 TOP 10",
        f"- 공개 전: {', '.join(f'{w}({c})' for w, c in pre_kw.most_common(10)) or '없음'}",
        f"- 공개 후: {', '.join(f'{w}({c})' for w, c in post_kw.most_common(10)) or '없음'}",
        "",
        "4. 수집 대상 유튜브 영상 목록",
        f"[공개 전 검색: {result.get('pre_query', '')}]",
    ]
    for idx, v in enumerate(result.get("pre_videos", []), 1):
        lines.append(f"  {idx}. {v['title']} | 채널: {v['channel']} | 수집 댓글: {v.get('collected_count', 0)}건 | {v['url']}")

    lines.append(f"[공개 후 검색: {result.get('post_query', '')}]")
    for idx, v in enumerate(result.get("post_videos", []), 1):
        lines.append(f"  {idx}. {v['title']} | 채널: {v['channel']} | 수집 댓글: {v.get('collected_count', 0)}건 | {v['url']}")

    return "\n".join(lines).encode("utf-8")