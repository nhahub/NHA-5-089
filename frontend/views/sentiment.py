import streamlit as st
import plotly.graph_objects as go
import textwrap
import html

from services.db_service import (
    COMPANY_COLORS,
    get_sentiment_summary,
    get_sentiment_reviews,
)


# تحويل أسماء الشركات والمشاعر للعرض في الواجهة
SENTIMENT_LABELS = {
    "positive": "إيجابي",
    "neutral": "محايد",
    "negative": "سلبي",
}

SENTIMENT_COLORS = {
    "positive": "#10B981",
    "neutral": "#F59E0B",
    "negative": "#EF4444",
}

PROVIDER_DISPLAY_NAMES = {
    "Etisalat": "Etisalat",
    "Orange": "Orange",
    "Vodafone": "Vodafone",
    "WE": "WE",
}

# Etisalat هو اسم الشركة في قاعدة البيانات،
# بينما اللون موجود في COMPANY_COLORS تحت e& Egypt.
PROVIDER_COLORS = {
    "Etisalat": COMPANY_COLORS["e& Egypt"],
    "Orange": COMPANY_COLORS["Orange"],
    "Vodafone": COMPANY_COLORS["Vodafone"],
    "WE": COMPANY_COLORS["WE"],
}


def render_sentiment():

    st.markdown(
        '<div class="hero-badge">تحليل آراء وتجارب العملاء</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<h1 class="hero-title">نبض العملاء وتحليل الآراء</h1>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<p class="hero-subtitle">استكشف آراء مستخدمي شركات الاتصالات في مصر '
        'وتوزيع المشاعر الإيجابية والسلبية والمحايدة بناءً على تقييمات العملاء.</p>',
        unsafe_allow_html=True,
    )

    # جلب البيانات الفعلية من PostgreSQL
    try:
        sentiment_df = get_sentiment_summary()

    except Exception as e:
        st.error(f"حدث خطأ أثناء تحميل بيانات تحليل المشاعر: {e}")
        return

    if sentiment_df.empty:
        st.info("لا توجد بيانات Sentiment متاحة حاليًا.")
        return

    # ========================================================
    # 1. SENTIMENT DISTRIBUTION CHART
    # ========================================================

    with st.container(border=True):

        st.markdown("#### مقارنة توزيع المشاعر بين شركات الاتصالات")

        fig = go.Figure()

        for sentiment in ["positive", "neutral", "negative"]:

            sentiment_data = sentiment_df[
                sentiment_df["sentiment"] == sentiment
            ]

            fig.add_trace(
                go.Bar(
                    name=SENTIMENT_LABELS[sentiment],
                    x=sentiment_data["provider_name"],
                    y=sentiment_data["percentage"].astype(float),
                    marker_color=SENTIMENT_COLORS[sentiment],
                    text=[
                        f"{value:.2f}%"
                        for value in sentiment_data["percentage"].astype(float)
                    ],
                    textposition="auto",
                )
            )

        fig.update_layout(
            barmode="group",
            height=360,
            yaxis=dict(
                range=[0, 100],
                title="النسبة المئوية (%)",
            ),
            xaxis=dict(title="شركة الاتصالات"),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="center",
                x=0.5,
            ),
            margin=dict(l=10, r=10, t=30, b=10),
        )

        st.plotly_chart(fig, use_container_width=True)

    # ========================================================
    # 2. CUSTOMER REVIEWS
    # ========================================================

    st.markdown("### 💬 آراء العملاء الفعلية")

    c1, c2 = st.columns(2)

    with c1:
        f_provider = st.selectbox(
            "اختر الشركة",
            ["الكل"] + list(PROVIDER_DISPLAY_NAMES.keys()),
        )

    with c2:
        f_sent = st.selectbox(
            "نوع التقييم",
            ["الكل", "إيجابي", "محايد", "سلبي"],
        )

    # تحويل اختيار المستخدم إلى القيمة المخزنة في قاعدة البيانات
    sentiment_filter = {
        "الكل": "All",
        "إيجابي": "positive",
        "محايد": "neutral",
        "سلبي": "negative",
    }

    provider_filter = "All" if f_provider == "الكل" else f_provider

    selected_sentiment = sentiment_filter[f_sent]

    try:
        reviews_df = get_sentiment_reviews(
            provider=provider_filter,
            sentiment=selected_sentiment,
            limit=100,
        )

    except Exception as e:
        st.error(f"حدث خطأ أثناء تحميل آراء العملاء: {e}")
        return

    if reviews_df.empty:
        st.info("مفيش تعليقات مطابقة للفلتر ده حاليًا.")
        return

    st.caption(f"عرض {len(reviews_df)} مراجعة من أحدث التعليقات المتاحة.")

    # ========================================================
    # 3. REVIEW CARDS
    # ========================================================

    review_cards = []

    for _, review in reviews_df.iterrows():

        provider = review["provider_name"]
        sentiment = review["sentiment"]

        comp_color = PROVIDER_COLORS.get(provider, "#64748B")

        sentiment_label = SENTIMENT_LABELS.get(sentiment, sentiment)

        sent_bg = {
            "positive": "#ECFDF5",
            "neutral": "#FFFBEB",
            "negative": "#FEF2F2",
        }.get(sentiment, "#F1F5F9")

        sent_color = {
            "positive": "#047857",
            "neutral": "#B45309",
            "negative": "#B91C1C",
        }.get(sentiment, "#334155")

        rating = int(review["score"]) if review["score"] is not None else 0
        rating = max(0, min(rating, 5))

        stars = "★" * rating + "☆" * (5 - rating)

        provider = html.escape(str(provider))
        review_text = html.escape(str(review["content"] or "لا يوجد نص للمراجعة."))

        review_date = review["review_date"]

        date_text = (
            review_date.strftime("%Y-%m-%d")
            if review_date is not None
            else ""
        )

        review_cards.append(f"""
            <div class="ts-card" style="padding:16px; border-right:4px solid {comp_color}; margin-bottom:12px;">

                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">

                    <div>
                        <span style="background:{comp_color}; color:white; padding:2px 10px; border-radius:999px; font-size:0.78rem; font-weight:700;">
                            {provider}
                        </span>
                    </div>

                    <div>
                        <span style="color:#F59E0B; margin-left:10px; font-size:0.95rem;">
                            {stars}
                        </span>

                        <span style="background:{sent_bg}; color:{sent_color}; padding:3px 10px; border-radius:999px; font-size:0.78rem; font-weight:800;">
                            {sentiment_label}
                        </span>
                    </div>

                </div>

                <div style="color:#1E293B; font-size:0.95rem; line-height:1.6;">
                    "{review_text}"
                </div>

                <div style="color:#94A3B8; font-size:0.75rem; margin-top:10px;">
                    تاريخ المراجعة: {date_text}
                </div>

            </div>
        """)

    # عرض جميع المراجعات مرة واحدة
    st.html("\n".join(review_cards))