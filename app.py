import streamlit as st

from analyzer import extract_keywords, load_kiwi, summarize_sentiments
from exporter import build_comments_csv, build_summary_csv, build_text_report
from visualizer import plot_comparison, plot_pie, plot_wordcloud, set_korean_font
from youtube_api import collect_stage_comments, filter_drama_comments

PAGE_TITLE = "웹툰/소설 원작 영상화 작품 공개 전후 반응 분석"
st.set_page_config(page_title=PAGE_TITLE, layout="wide")


def get_default_api_key():
    """Streamlit Cloud Secrets에 저장된 API 키가 있으면 안전하게 불러옵니다."""
    try:
        return st.secrets.get("YOUTUBE_API_KEY", "")
    except Exception:
        return ""


def render_result(result):
    """수집·분석·시각화·내보내기 모듈 결과를 통합하여 화면에 출력합니다."""
    clean_title = result["title"]
    pre_sum = result["pre_sum"]
    post_sum = result["post_sum"]
    pre_texts = result["pre_texts"]
    post_texts = result["post_texts"]

    st.success(
        f"수집 및 AI 문맥 분석 완료 — 공개 전 {len(pre_texts)}건(유튜버 반응 {result['pre_removed']}건 제외) / "
        f"공개 후 {len(post_texts)}건(유튜버 반응 {result['post_removed']}건 제외)"
    )

    with st.expander("수집 대상 유튜브 영상 목록 보기 (출처 및 링크)"):
        v_col1, v_col2 = st.columns(2)
        with v_col1:
            st.markdown(f"**공개 전 수집 영상** (`{result.get('pre_query', '')}`)")
            for idx, v in enumerate(result.get("pre_videos", []), 1):
                st.markdown(
                    f"{idx}. [{v['title']}]({v['url']})  \n"
                    f"   - 채널: `{v['channel']}` · 수집 댓글: `{v.get('collected_count', 0)}건`"
                )
        with v_col2:
            st.markdown(f"**공개 후 수집 영상** (`{result.get('post_query', '')}`)")
            for idx, v in enumerate(result.get("post_videos", []), 1):
                st.markdown(
                    f"{idx}. [{v['title']}]({v['url']})  \n"
                    f"   - 채널: `{v['channel']}` · 수집 댓글: `{v.get('collected_count', 0)}건`"
                )

    pre_kw = extract_keywords(pre_texts, focus_adaptation=result["focus_adaptation"])
    post_kw = extract_keywords(
        post_texts,
        focus_adaptation=result["focus_adaptation"],
        distinct_from=pre_texts if result["distinct_mode"] else None,
    )

    dl1, dl2, _ = st.columns([1.3, 1.3, 2.4])
    with dl1:
        st.download_button(
            label="요약 수치·키워드 CSV 다운로드",
            data=build_summary_csv(result, pre_kw, post_kw),
            file_name=f"{clean_title}_반응분석_요약.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with dl2:
        st.download_button(
            label="분석 요약 리포트(TXT) 다운로드",
            data=build_text_report(result, pre_kw, post_kw),
            file_name=f"{clean_title}_반응분석_리포트.txt",
            mime="text/plain",
            use_container_width=True,
        )

    tab1, tab2, tab3 = st.tabs(["공개 전후 비교", "핵심 키워드 워드클라우드", "분석 댓글 목록"])

    with tab1:
        diff = round(post_sum["avg_score"] - pre_sum["avg_score"], 1)
        c1, c2, c3 = st.columns(3)
        c1.metric("공개 전 평균 긍정 지수", f"{pre_sum['avg_score']:.1f}점")
        c2.metric("공개 후 평균 긍정 지수", f"{post_sum['avg_score']:.1f}점", delta=f"{diff:+.1f}점")
        c3.metric("공개 후 긍정 비율", f"{post_sum['pos_ratio']:.1f}%", delta=f"{post_sum['pos_ratio'] - pre_sum['pos_ratio']:+.1f}%p")

        st.pyplot(plot_comparison(pre_sum, post_sum, clean_title))

        p1, p2 = st.columns(2)
        with p1:
            st.pyplot(plot_pie(pre_sum, "공개 전 긍정·부정 비율"))
        with p2:
            st.pyplot(plot_pie(post_sum, "공개 후 긍정·부정 비율"))

    with tab2:
        st.pyplot(plot_wordcloud(post_kw, f"[{clean_title}] 공개 후 핵심 키워드 워드클라우드"))

    with tab3:
        s_col, d_col = st.columns([3, 1.2])
        with s_col:
            search_word = st.text_input("댓글 내 단어 검색", placeholder="찾고 싶은 단어를 입력하세요 (예: 원작, 배우, 엔딩)")
        with d_col:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            st.download_button(
                label="댓글 목록 CSV 다운로드",
                data=build_comments_csv(pre_texts, post_texts),
                file_name=f"{clean_title}_분석댓글_목록.csv",
                mime="text/csv",
                use_container_width=True,
            )

        q = search_word.strip()
        filtered_pre = [t for t in pre_texts if not q or q in t]
        filtered_post = [t for t in post_texts if not q or q in t]

        col_pre, col_post = st.columns(2)
        with col_pre:
            st.subheader(f"공개 전 분석 댓글 ({len(filtered_pre)}건)")
            if not filtered_pre:
                st.info("표시할 공개 전 댓글이 없습니다.")
            else:
                st.dataframe(
                    [{"번호": i, "댓글 내용": t} for i, t in enumerate(filtered_pre, 1)],
                    use_container_width=True,
                    hide_index=True,
                )

        with col_post:
            st.subheader(f"공개 후 분석 댓글 ({len(filtered_post)}건)")
            if not filtered_post:
                st.info("표시할 공개 후 댓글이 없습니다.")
            else:
                st.dataframe(
                    [{"번호": i, "댓글 내용": t} for i, t in enumerate(filtered_post, 1)],
                    use_container_width=True,
                    hide_index=True,
                )


def main():
    set_korean_font()
    st.title(PAGE_TITLE)

    default_api_key = get_default_api_key()

    with st.sidebar:
        st.header("작품 및 API 설정")
        title = st.text_input("작품명", value="", placeholder="예: 내 남편과 결혼해줘")
        yt_api_key = st.text_input(
            "YouTube API Key",
            value=default_api_key,
            type="password",
            help="서버에 기본 키가 등록되어 있으면 자동으로 채워집니다.",
        )

        clean_title_preview = title.strip()
        default_pre = f"{clean_title_preview} 티저 예고편" if clean_title_preview else ""
        default_post = f"{clean_title_preview} 리뷰 후기" if clean_title_preview else ""

        st.header("키워드 검색 설정")
        pre_query = st.text_input("공개 전 검색 키워드", value=default_pre, placeholder="예: 작품명 티저 예고편")
        post_query = st.text_input("공개 후 검색 키워드", value=default_post, placeholder="예: 작품명 리뷰 후기")
        max_videos = st.slider("시기별 검색 영상 수", 1, 3, 2)

        st.header("필터 및 키워드 옵션")
        exclude_creator = st.checkbox("유튜버 요약·편집·채널 반응 댓글 제외", value=True)
        focus_adaptation = st.checkbox("각색·연출·캐릭터 키워드만 보기", value=False)
        distinct_mode = st.checkbox("공개 전과 구별되는 공개 후 키워드 강조", value=True)
        run_clicked = st.button("키워드 검색 및 분석 실행", type="primary", use_container_width=True)

    if run_clicked:
        clean_title = title.strip()
        if not clean_title:
            st.error("작품명을 입력해 주세요.")
            return
        if not yt_api_key.strip():
            st.error("YouTube API Key를 입력해 주세요.")
            return

        final_pre_query = pre_query.strip() or f"{clean_title} 티저 예고편"
        final_post_query = post_query.strip() or f"{clean_title} 리뷰 후기"
        status_box = st.empty()

        try:
            status_box.info("1/2단계: 키워드로 유튜브 영상 검색 및 댓글 수집 중...")
            raw_pre, pre_videos = collect_stage_comments(yt_api_key, final_pre_query, max_videos)
            raw_post, post_videos = collect_stage_comments(yt_api_key, final_post_query, max_videos)

            pre_texts, pre_removed = filter_drama_comments(raw_pre, exclude_creator)
            post_texts, post_removed = filter_drama_comments(raw_post, exclude_creator)

            if not pre_texts or not post_texts:
                status_box.empty()
                st.warning("분석할 감상 댓글이 부족합니다. 작품명이나 검색 키워드를 바꿔보세요.")
                return

            status_box.info("2/2단계: 한국어 AI 딥러닝 모델로 댓글 전체 뉘앙스 분석 중... (최초 실행 시 모델 다운로드로 10~20초 소요)")
            _ = load_kiwi()
            pre_sum = summarize_sentiments(pre_texts)
            post_sum = summarize_sentiments(post_texts)
            status_box.empty()

            st.session_state["analysis_result"] = {
                "title": clean_title,
                "pre_query": final_pre_query,
                "post_query": final_post_query,
                "pre_videos": pre_videos,
                "post_videos": post_videos,
                "pre_texts": pre_texts,
                "post_texts": post_texts,
                "pre_removed": pre_removed,
                "post_removed": post_removed,
                "pre_sum": pre_sum,
                "post_sum": post_sum,
                "focus_adaptation": focus_adaptation,
                "distinct_mode": distinct_mode,
            }
        except Exception as e:
            status_box.empty()
            st.error(f"실행 중 오류가 발생했습니다: {e}")
            return

    if "analysis_result" in st.session_state:
        res = dict(st.session_state["analysis_result"])
        res["focus_adaptation"] = focus_adaptation
        res["distinct_mode"] = distinct_mode
        render_result(res)
    else:
        st.info("왼쪽에 작품명을 입력한 뒤 [키워드 검색 및 분석 실행]을 눌러주세요.")


if __name__ == "__main__":
    main()