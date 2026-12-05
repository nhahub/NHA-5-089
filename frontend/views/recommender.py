import streamlit as st
from services.db_service import COMPANY_COLORS
from services.recommender_service import recommend_offers

RANK_OPTIONS = [1, 2, 3, 4, 5]
RANK_LABELS = {
    1: "1 - الأهم (أولوية قصوى)",
    2: "2 - مهم جدًا",
    3: "3 - مهم",
    4: "4 - أقل أهمية",
    5: "5 - الأقل أهمية",
}

def render_recommender():
    st.markdown('<div class="hero-badge">محرك التوصية الهجين (Weighted Ranking + NLP Embeddings)</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="hero-title">أنهي شركة اتصالات وباقة أنسب ليك؟</h1>', unsafe_allow_html=True)
    st.markdown('<p class="hero-subtitle">حدد احتياجاتك الأساسية ورتّب أولوياتك من 1 إلى 5 (يمكنك إعطاء أكثر من عامل نفس المركز)، وهنرشحلك أفضل 3 باقات مع شرح واضح.</p>', unsafe_allow_html=True)

    with st.container(border=True):
        col_basic, col_priorities = st.columns([1, 1.25], gap="large")

        # القسم 1: الاحتياجات الأساسية
        with col_basic:
            st.markdown("### 1. احتياجاتك الأساسية")
            st.caption("الشروط الأساسية للباقة (Hard Constraints)")

            max_budget = st.slider("الميزانية الشهرية القصوى (ج.م / شهر)", 50, 1000, 250, step=10)
            service_type = st.radio("نوع الخدمة المطلوبة", ["الكل", "فليكس / كنترول", "إنترنت موبايل", "إنترنت منزلي DSL"], horizontal=True)
            selected_companies = st.multiselect("الشركات المطلوبة", options=["Vodafone", "WE", "Orange", "Etisalat"], placeholder="كل الشركات", help="اختار شركة واحدة أو أكثر. اترك الاختيار فارغًا لعرض كل الشركات.")
            min_gb = st.slider("أقل سعة إنترنت مطلوبة (GB)", 0, 250, 15, step=5)

        # القسم 2: ترتيب الأولويات من 1 إلى 5
        with col_priorities:
            st.markdown("### 2. ترتيب أولوياتك من 1 إلى 5")
            st.caption("رتّب أهمية كل عامل من 1 (الأهم) إلى 5 (الأقل أهمية). يمكنك تكرار نفس المركز.")

            factors = [
                ("network", "📡 جودة الشبكة والتغطية", 0),
                ("price", "💰 السعر الاقتصادي", 0),
                ("offers", "🎁 تنوع العروض والباقات", 1),
                ("service", "🎧 خدمة العملاء", 2),
                ("app", "📱 تجربة التطبيق", 3),
            ]

            ranks = {}
            for key, label, default_idx in factors:
                c1, c2, c3 = st.columns([2.2, 2.2, 0.8])
                with c1:
                    st.markdown(f"<div style='padding-top:8px; font-weight:700;'>{label}</div>", unsafe_allow_html=True)
                with c2:
                    r_val = st.selectbox(
                        label,
                        options=RANK_OPTIONS,
                        index=default_idx,
                        format_func=lambda x: RANK_LABELS[x],
                        key=f"rank_{key}",
                        label_visibility="collapsed",
                    )
                    ranks[key] = r_val
                with c3:
                    weight = 6 - r_val
                    st.markdown(
                        f"<div style='padding-top:8px; text-align:center; font-weight:800; color:#171A53;'>{weight}/5</div>",
                        unsafe_allow_html=True,
                    )

            user_text = st.text_area(
                "اوصف احتياجك بالعامية أو الإنجليزي (اختياري)",
                placeholder="مثال: عايز شبكة قوية للإنترنت وميزانيتي حوالي 250 جنيه وخدمة عملاء كويسة...",
                height=75,
            )

        submit = st.button("✨ اعرض أنسب الترشيحات", use_container_width=True)

    # تشغيل التوصيات عند الضغط على الزر فقط
        if submit:
            results, relaxed = recommend_offers(
                max_budget,
                service_type,
                min_gb,
                ranks,
                user_text,
                selected_companies
            )

            st.session_state["recommendation_results"] = results
            st.session_state["recommendation_relaxed"] = relaxed

        # الاحتفاظ بالنتائج أثناء Streamlit reruns
        results = st.session_state.get("recommendation_results", [])
        relaxed = st.session_state.get("recommendation_relaxed", False)

    st.markdown("### 🏆 أفضل 3 ترشيحات ليك")
    if relaxed:
        st.warning("مفيش باقة مطابقة لكل الشروط بالظبط، فجبنالك أقرب 3 باقات متاحة لاحتياجاتك.")

    cols = st.columns(3, gap="medium")
    for idx, item in enumerate(results):
        color = COMPANY_COLORS.get(item["provider"], "#171A53")
        reasons_html = "".join([f"<li style='margin-bottom:6px;'>{r}</li>" for r in item["reasons"]])
        quota_display = (f"{item['quota_gb']} GB" if item["quota_gb"] is not None else "غير محدد")
        price_per_gb_display = ( f"{item['price_per_gb']} ج.م" if item["price_per_gb"] is not None else "غير متاح")

        card_html = f"""
        <div class="ts-card" style="border-top: 4px solid {color}; height: 100%;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                <span style="background:{color}; color:white; padding:3px 12px; border-radius:999px; font-size:0.8rem; font-weight:700;">
                    {item['provider']}
                </span>
                <span style="background:#ECFDF5; color:#047857; padding:4px 10px; border-radius:999px; font-size:0.85rem; font-weight:800;">
                    {item['match_pct']}% تطابق
                </span>
            </div>
            <h3 style="margin:0 0 4px 0; color:#171A53; font-size:1.2rem; font-weight:800;">{item['title']}</h3>
            <div style="color:#64748B; font-size:0.85rem; margin-bottom:14px;">{item['type']} • صلاحية {item['validity']} يوم</div>
            <div style="display:flex; justify-content:space-between; background:#F8FAFC; padding:10px 12px; border-radius:10px; margin-bottom:14px;">
                <div><div style="font-size:0.75rem; color:#64748B;">السعر</div><div style="font-weight:800; color:#0F172A;">{item['price']} ج.م</div></div>
                <div><div style="font-size:0.75rem; color:#64748B;">السعة</div><div style="font-weight:800; color:#0F172A;">{quota_display}</div></div>
                <div><div style="font-size:0.75rem; color:#64748B;">سعر الجيجا</div><div style="font-weight:800; color:#0EA5E9;">{price_per_gb_display}</div></div>
            </div>
            <div style="font-weight:700; font-size:0.88rem; color:#171A53; margin-bottom:6px;">ليه رشحنا الباقة دي؟</div>
            <ul style="padding-right:18px; margin:0; font-size:0.84rem; color:#334155; line-height:1.5;">
                {reasons_html}
            </ul>
        </div>
        """
        with cols[idx]:
            st.markdown(card_html, unsafe_allow_html=True)