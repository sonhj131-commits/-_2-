import math
import platform
import random

import matplotlib.pyplot as plt


def set_korean_font():
    """matplotlib 한글 폰트를 설정합니다."""
    plt.style.use("default")
    os_name = platform.system()
    if os_name == "Windows":
        plt.rc("font", family="Malgun Gothic")
    elif os_name == "Darwin":
        plt.rc("font", family="AppleGothic")
    else:
        plt.rc("font", family="NanumGothic")
    plt.rcParams["axes.unicode_minus"] = False


def plot_comparison(pre_sum, post_sum, title):
    """공개 전후 평균 감성 점수와 긍정 비율 비교 그래프를 생성합니다."""
    set_korean_font()
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), facecolor="white")

    bars1 = axes[0].bar(
        ["공개 전", "공개 후"],
        [pre_sum["avg_score"], post_sum["avg_score"]],
        color=["#4F7CAC", "#2EC4B6"],
        width=0.42,
        edgecolor="none",
    )
    axes[0].set_ylim(0, 108)
    axes[0].axhline(50, color="#94A3B8", linestyle="--", linewidth=1)
    axes[0].set_title("평균 긍정 지수 (AI 문맥 추론 100점 환산)", fontsize=11.5, fontweight="bold", pad=10)
    axes[0].spines["top"].set_visible(False)
    axes[0].spines["right"].set_visible(False)
    for b in bars1:
        axes[0].text(
            b.get_x() + b.get_width() / 2,
            b.get_height() + 2.2,
            f"{b.get_height():.1f}점",
            ha="center",
            fontweight="bold",
            color="#1E293B",
        )

    bars2 = axes[1].bar(
        ["공개 전", "공개 후"],
        [pre_sum["pos_ratio"], post_sum["pos_ratio"]],
        color=["#6C63FF", "#FF9F1C"],
        width=0.42,
        edgecolor="none",
    )
    axes[1].set_ylim(0, 108)
    axes[1].set_title("긍정 댓글 비율 (%)", fontsize=11.5, fontweight="bold", pad=10)
    axes[1].spines["top"].set_visible(False)
    axes[1].spines["right"].set_visible(False)
    for b in bars2:
        axes[1].text(
            b.get_x() + b.get_width() / 2,
            b.get_height() + 2.2,
            f"{b.get_height():.1f}%",
            ha="center",
            fontweight="bold",
            color="#1E293B",
        )

    fig.suptitle(f"[{title}] 공개 전후 반응 비교", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    return fig


def plot_pie(summary_dict, title):
    """긍정·부정 비율 원그래프(파이차트)를 생성합니다."""
    set_korean_font()
    pos_c = summary_dict.get("pos_count", 0)
    neg_c = summary_dict.get("neg_count", 0)

    labels = []
    sizes = []
    colors = []
    if pos_c > 0:
        labels.append(f"긍정 ({pos_c}건)")
        sizes.append(pos_c)
        colors.append("#2EC4B6")
    if neg_c > 0:
        labels.append(f"부정 ({neg_c}건)")
        sizes.append(neg_c)
        colors.append("#FF6B6B")

    fig, ax = plt.subplots(figsize=(5.2, 4.2), facecolor="white")
    if not sizes:
        ax.text(0.5, 0.5, "데이터 없음", ha="center", va="center", fontsize=11)
    else:
        _, _, autotexts = ax.pie(
            sizes,
            labels=labels,
            autopct="%1.1f%%",
            colors=colors,
            startangle=90,
            counterclock=False,
            wedgeprops={"linewidth": 2, "edgecolor": "white"},
            textprops={"fontsize": 10.5, "color": "#1E293B"},
        )
        for at in autotexts:
            at.set_fontweight("bold")
            at.set_color("#0F172A")

    ax.set_title(title, fontsize=11.5, fontweight="bold", pad=10)
    plt.tight_layout()
    return fig


def plot_wordcloud(counts, title):
    """글자 크기 대비가 뚜렷하고 단어들이 오밀조밀하게 뭉치는 워드클라우드를 생성합니다."""
    set_korean_font()
    top_items = counts.most_common(42)

    fig, ax = plt.subplots(figsize=(11.5, 5.8), dpi=100, facecolor="#F8FAFC")
    ax.set_facecolor("#F8FAFC")
    ax.set_xlim(0, 1150)
    ax.set_ylim(0, 580)
    ax.axis("off")
    ax.set_title(title, fontsize=13.5, fontweight="bold", pad=12, color="#0F172A")

    if not top_items:
        ax.text(575, 290, "표시할 키워드가 없습니다.", ha="center", va="center", fontsize=13, color="#64748B")
        plt.tight_layout()
        return fig

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    ax_bbox = ax.get_window_extent(renderer=renderer)

    max_freq = max(c for _, c in top_items)
    min_freq = min(c for _, c in top_items)
    colors = [
        "#1D4ED8", "#0D9488", "#D97706", "#E11D48",
        "#4F46E5", "#16A34A", "#7C3AED", "#0284C7",
    ]

    rng = random.Random(7)
    placed_pixel_boxes = []

    for idx, (word, freq) in enumerate(top_items):
        if max_freq == min_freq:
            raw_norm = max(0.0, 1.0 - idx / max(1, len(top_items) - 1))
        else:
            raw_norm = (freq - min_freq) / (max_freq - min_freq)

        norm = raw_norm ** 1.35
        base_fontsize = int(round(12 + norm * 52))
        color = colors[idx % len(colors)]

        for scale in (1.0, 0.85, 0.72):
            fontsize = max(11, int(round(base_fontsize * scale)))
            txt_obj = ax.text(
                575.0,
                290.0,
                word,
                fontsize=fontsize,
                fontweight="bold" if norm >= 0.2 else "semibold",
                color=color,
                alpha=0.96 if norm >= 0.3 else 0.85,
                ha="center",
                va="center",
                zorder=10 + int(norm * 30),
            )

            placed = False
            for attempt in range(720):
                t = attempt / 720.0
                radius = (t ** 0.92) * 420.0
                angle = attempt * 1.6180339 + rng.uniform(-0.08, 0.08)
                cx = 575.0 + math.cos(angle) * radius * 1.28
                cy = 290.0 + math.sin(angle) * radius * 0.65

                txt_obj.set_position((cx, cy))
                bbox = txt_obj.get_window_extent(renderer=renderer)

                trim_x = 1.5
                trim_y = bbox.height * 0.14
                x0 = bbox.x0 + trim_x
                y0 = bbox.y0 + trim_y
                x1 = bbox.x1 - trim_x
                y1 = bbox.y1 - trim_y

                if (
                    x0 < ax_bbox.x0 + 10
                    or x1 > ax_bbox.x1 - 10
                    or y0 < ax_bbox.y0 + 10
                    or y1 > ax_bbox.y1 - 10
                ):
                    continue

                overlaps = any(
                    not (x1 <= px0 or x0 >= px1 or y1 <= py0 or y0 >= py1)
                    for (px0, py0, px1, py1) in placed_pixel_boxes
                )
                if not overlaps:
                    placed_pixel_boxes.append((x0, y0, x1, y1))
                    placed = True
                    break

            if placed:
                break
            txt_obj.remove()

    plt.tight_layout()
    return fig