from collections import Counter
import re

from kiwipiepy import Kiwi
import streamlit as st
from transformers import pipeline

SENTIMENT_MODEL_NAME = "matthewburke/korean_sentiment"

# 각색·연출·캐릭터 영역별 키워드 사전
ADAPTATION_KEYWORDS = {
    "각색·서사": {
        "각색", "원작", "설정", "전개", "스토리", "서사", "결말", "엔딩",
        "분량", "개연성", "대본", "빌드업", "원작초월", "원작훼손", "회차", "복선",
    },
    "연출·미장센": {
        "연출", "촬영", "영상미", "미장센", "조명", "색감", "액션", "CG",
        "특수효과", "음악", "OST", "편집", "속도감", "분위기", "퀄리티", "장면",
    },
    "캐릭터·연기": {
        "캐릭터", "싱크로율", "연기", "연기력", "배우", "캐스팅", "몰입",
        "케미", "대사", "표현", "캐붕", "주인공", "연기파",
    },
}

# 분석에서 제외할 일반 명사 불용어
STOPWORDS = {
    "드라마", "영화", "웹툰", "소설", "원작", "작품", "진짜", "정말", "너무",
    "그냥", "완전", "보고", "사람", "생각", "느낌", "부분", "정도", "이번", "때문",
    "영상", "리뷰", "후기", "예고편", "티저", "유튜브",
}


@st.cache_resource
def load_kiwi():
    """Kiwi 형태소 분석기를 캐싱합니다."""
    return Kiwi()


@st.cache_resource
def load_sentiment_model():
    """Hugging Face 한국어 문맥 기반 감성 분석 모델을 로드하고 캐싱합니다."""
    return pipeline(
        "sentiment-analysis",
        model=SENTIMENT_MODEL_NAME,
        tokenizer=SENTIMENT_MODEL_NAME,
        truncation=True,
        max_length=512,
    )


def summarize_sentiments(texts):
    """한국어 딥러닝 감성 분석 모델로 문장 전체 뉘앙스를 추론해 긍정/부정 및 100점 환산 점수를 반환합니다."""
    if not texts:
        return {
            "avg_score": 0.0,
            "pos_count": 0,
            "neg_count": 0,
            "pos_ratio": 0.0,
            "neg_ratio": 0.0,
        }

    clf = load_sentiment_model()
    predictions = clf(texts, batch_size=16)

    judgments = []
    scores_100 = []

    for pred in predictions:
        raw_label = str(pred["label"]).upper()
        prob = float(pred["score"])

        is_positive = raw_label in {"LABEL_1", "1", "POSITIVE", "POS"}
        pos_prob = prob if is_positive else (1.0 - prob)

        score_100 = round(pos_prob * 100.0, 1)
        judgment = "긍정" if pos_prob >= 0.5 else "부정"

        judgments.append(judgment)
        scores_100.append(score_100)

    pos_count = sum(1 for j in judgments if j == "긍정")
    neg_count = sum(1 for j in judgments if j == "부정")
    total = len(texts)
    avg_score = round(sum(scores_100) / total, 1)
    pos_ratio = round((pos_count / total) * 100.0, 1)
    neg_ratio = round((neg_count / total) * 100.0, 1)

    return {
        "avg_score": avg_score,
        "pos_count": pos_count,
        "neg_count": neg_count,
        "pos_ratio": pos_ratio,
        "neg_ratio": neg_ratio,
    }


def extract_keywords(texts, focus_adaptation=False, distinct_from=None):
    """형태소 분석으로 명사 키워드를 추출하고, 필요 시 공개 전 대비 차별화 키워드를 강조합니다."""
    kiwi = load_kiwi()
    target_words = {w for words in ADAPTATION_KEYWORDS.values() for w in words}
    words = []

    for text in texts:
        cleaned = re.sub(r"[^가-힣A-Za-z\s]", " ", text)
        for token in kiwi.tokenize(cleaned):
            if token.tag in {"NNG", "NNP"} and len(token.form) >= 2 and token.form not in STOPWORDS:
                if not focus_adaptation or token.form in target_words:
                    words.append(token.form)

    counts = Counter(words)
    if distinct_from:
        pre_counts = Counter()
        for text in distinct_from:
            cleaned = re.sub(r"[^가-힣A-Za-z\s]", " ", text)
            for token in kiwi.tokenize(cleaned):
                if token.tag in {"NNG", "NNP"} and len(token.form) >= 2 and token.form not in STOPWORDS:
                    pre_counts[token.form] += 1

        boosted = Counter()
        for w, c in counts.items():
            weight = 1.9 if pre_counts[w] == 0 else (1.35 if pre_counts[w] < c else 0.65)
            boosted[w] = max(1, int(round(c * weight)))
        return boosted

    return counts