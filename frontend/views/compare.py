import streamlit as st
import plotly.graph_objects as go

from services.db_service import get_provider_profiles, COMPANY_COLORS


def render_compare():

    st.markdown(
        '<div class="hero-badge">المقارنة المباشرة ورؤية السوق (VS Mode)</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<h1 class="hero-title">مقارنة الشركات والمعيار الدولي</h1>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<p class="hero-subtitle">اختار أي شركتين عشان تقارن بينهم وجهًا لوجه في مؤشرات الأداء وتجربة المستخدم.</p>',
        unsafe_allow_html=True
    )

    profiles = get_provider_profiles()
    companies = list(profiles.keys())

    # Company selection
    with st.container(border=True):

        c1, c_vs, c2 = st.columns([2, 0.5, 2])

        with c1:
            comp_a = st.selectbox(
                "الشركة الأولى",
                companies,
                index=0
            )

        with c_vs:
            st.markdown(
                """
                <div style='text-align:center; font-size:1.5rem;
                font-weight:900; color:#171A53; padding-top:26px;'>
                    VS
                </div>
                """,
                unsafe_allow_html=True
            )

        with c2:
            default_b = 2 if len(companies) > 2 else 1

            comp_b = st.selectbox(
                "الشركة الثانية",
                companies,
                index=default_b
            )

    pa = profiles[comp_a]
    pb = profiles[comp_b]

    ca = COMPANY_COLORS[comp_a]
    cb = COMPANY_COLORS[comp_b]

    # 1. Radar Chart and Metrics
    col_radar, col_metrics = st.columns([1.3, 1], gap="large")

    with col_radar:

        with st.container(border=True):

            st.markdown(f"#### مقارنة شاملة: {comp_a} ضد {comp_b}")

            axes = [
                "جودة الشبكة",
                "السعر",
                "جودة الإنترنت",
                "خدمة العملاء",
                "التطبيق"
            ]

            score_keys = [
                "network",
                "price",
                "offers",
                "service",
                "app"
            ]

            vals_a = [pa["scores"][key] for key in score_keys]
            vals_b = [pb["scores"][key] for key in score_keys]

            fig = go.Figure()

            fig.add_trace(
                go.Scatterpolar(
                    r=vals_a + [vals_a[0]],
                    theta=axes + [axes[0]],
                    fill="toself",
                    name=comp_a,
                    line_color=ca,
                    opacity=0.65
                )
            )

            fig.add_trace(
                go.Scatterpolar(
                    r=vals_b + [vals_b[0]],
                    theta=axes + [axes[0]],
                    fill="toself",
                    name=comp_b,
                    line_color=cb,
                    opacity=0.65
                )
            )

            fig.update_layout(
                polar=dict(
                    radialaxis=dict(
                        visible=True,
                        range=[0, 100]
                    )
                ),
                height=360,
                paper_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=30, r=30, t=20, b=20),
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=-0.15,
                    xanchor="center",
                    x=0.5
                )
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    with col_metrics:

        st.markdown("#### مقارنة المؤشرات الأساسية")

        metrics = [
            (
                "التقييم العام",
                f"{pa['overall_rating']}/5" if pa["overall_rating"] is not None else "غير متاح",
                f"{pb['overall_rating']}/5" if pb["overall_rating"] is not None else "غير متاح"
            ),
            (
                "عدد الباقات المرصودة",
                f"{pa['total_offers']} باقة",
                f"{pb['total_offers']} باقة"
            ),
            (
                "متوسط سعر الجيجا",
                f"{pa['avg_price_gb']} ج.م" if pa["avg_price_gb"] is not None else "غير متاح",
                f"{pb['avg_price_gb']} ج.م" if pb["avg_price_gb"] is not None else "غير متاح"
            ),
            (
                "المشاعر الإيجابية",
                f"{pa['positive_sentiment']}%" if pa["positive_sentiment"] is not None else "غير متاح",
                f"{pb['positive_sentiment']}%" if pb["positive_sentiment"] is not None else "غير متاح"
            ),
            (
                "عدد المشاركين في الاستبيان",
                f"{pa['survey_responses']} مشارك",
                f"{pb['survey_responses']} مشارك"
            )
        ]

        for label, va, vb in metrics:

            st.html(
            f"""
            <div class="ts-card"
                style="padding:12px 16px; margin-bottom:10px;">

                <div style="text-align:center; font-size:0.82rem;
                            color:#64748B; font-weight:700;
                            margin-bottom:6px;">
                    {label}
                </div>

                <div style="display:flex; justify-content:space-between;
                            align-items:center; gap:8px;">

                    <span style="font-weight:800; color:{ca}; font-size:1rem;">
                        {comp_a}: {va}
                    </span>

                    <span style="font-weight:800; color:{cb}; font-size:1rem;">
                        {comp_b}: {vb}
                    </span>

                </div>
            </div>
            """
            )

    # 2. Data coverage and methodology
    st.markdown("### 📊 مصادر البيانات ومنهجية المقارنة")

    b1, b2, b3 = st.columns(3)

    information = [
        (
            "تحليل مشاعر المستخدمين",
            "تقييمات ومراجعات تطبيقات شركات الاتصالات من Google Play."
        ),
        (
            "تقييم تجربة المستخدم",
            "استبيان مكوّن من 129 استجابة موزعة على الشركات الأربع."
        ),
        (
            "تحليل العروض والباقات",
            "306 عرض وباقة مجمّعة من المواقع الرسمية للشركات."
        )
    ]

    for col, (title, description) in zip([b1, b2, b3], information):
        with col:
            st.html(
            f"""
            <div class="ts-card" style="padding:16px; min-height:130px;">

                <div style="font-weight:800; color:#171A53; margin-bottom:8px;">
                    {title}
                </div>

                <div style="font-size:0.85rem; color:#64748B;">
                    {description}
                </div>

            </div>
            """
        )
    # 3. Data transparency
    st.html(
    """
    <div style="margin-top:24px; padding:14px 20px;
                background:#FFFFFF; border:1px solid #E2E8F0;
                border-radius:12px; font-size:0.82rem;
                color:#64748B; text-align:center;">

        <b>شفافية البيانات (TeleScope.ai):</b>

        تعتمد المقارنة على البيانات المتاحة في مستودع البيانات
        (Data Warehouse). تم تحويل تقييمات الاستبيان من مقياس
        5 درجات إلى مقياس 100 في الرسم الراداري.

        لا تتوفر حاليًا بيانات دولية موثقة تسمح بإجراء مقارنة
        عادلة مع معايير الأسواق العالمية.

        المنصة مستقلة وليست تابعة لأي شركة اتصالات.

    </div>
    """
)