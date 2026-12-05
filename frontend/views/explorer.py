import streamlit as st
import pandas as pd
from services.db_service import get_offers_df, COMPANY_COLORS

def render_explorer():
    st.markdown('<div class="hero-badge">قاعدة بيانات العروض الموحّدة (306 باقة)</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="hero-title">مستكشف ومقارنة الباقات</h1>', unsafe_allow_html=True)
    st.markdown('<p class="hero-subtitle">فلتر الباقات حسب ميزانيتك، وعلّم على باقتين أو 3 عشان تقارن بينهم جنب بعض.</p>', unsafe_allow_html=True)

    df = get_offers_df()

    # شريط الفلاتر الأفقي
    with st.container(border=True):
        f1, f2, f3, f4 = st.columns(4)
        with f1:
            providers = st.multiselect("الشركة", options=sorted(df["provider"].dropna().unique().tolist()), default=sorted(df["provider"].dropna().unique().tolist()))
        with f2:
            offer_types = st.multiselect("نوع الباقة", options=df["type"].unique().tolist(), default=df["type"].unique().tolist())
        with f3:
            max_price_value = int(df["price"].dropna().max())
            min_price_value = int(df["price"].dropna().min())
            max_price = st.slider("أقصى سعر (ج.م)", min_value=min_price_value, max_value=max_price_value, value=max_price_value, step=10)
        with f4:
            available_quotas = df["quota_gb"].dropna()

            max_gb = (int(available_quotas.max() // 5 * 5) if not available_quotas.empty else 5)

            min_gb = st.slider("أقل سعة (GB)", min_value=0, max_value=max_gb, value=0, step=5)

            filtered = df[
                (df["provider"].isin(providers)) &
                (df["type"].isin(offer_types)) &
                (df["price"] <= max_price) &
                (df["quota_gb"].isna() | (df["quota_gb"] >= min_gb))
            ].reset_index(drop=True)

    # حفظ الباقات المختارة للمقارنة
    if "compare_ids" not in st.session_state:
        st.session_state["compare_ids"] = []

    st.markdown(f"**عدد الباقات المطابقة:** {len(filtered)} باقة")

    if filtered.empty:
        st.info("مفيش باقات مطابقة للفلاتر دي، جرّب توسّع الميزانية أو تغيّر نوع الباقة.")
        return

    # عرض الباقات في شبكة من 3 أعمدة
    cols = st.columns(3, gap="medium")
    for idx, row in filtered.iterrows():
        color = COMPANY_COLORS.get("e& Egypt" if row["provider"] == "Etisalat" else "WE" if row["provider"] == "We" else row["provider"], "#888888")
        speed_txt = f"{int(row['speed_mbps'])} Mbps" if pd.notna(row["speed_mbps"]) else "سرعة الشبكة"

        with cols[idx % 3]:
            st.markdown(
                f"""
                <div class="ts-card" style="border-top: 4px solid {color}; margin-bottom: 8px; padding: 16px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                        <span style="background:{color}; color:white; padding:2px 10px; border-radius:999px; font-size:0.78rem; font-weight:700;">
                            {row['provider']}
                        </span>
                        <span style="color:#64748B; font-size:0.8rem;">{row['type']}</span>
                    </div>
                    <div style="font-size:1.1rem; font-weight:800; color:#171A53; margin-bottom:10px;">{row['title']}</div>
                    <div style="display:flex; justify-content:space-between; background:#F8FAFC; padding:8px 10px; border-radius:10px; font-size:0.85rem;">
                        <div><span style="color:#64748B;">السعر:</span> <b>{row['price']} ج.م</b></div>
                        <div><span style="color:#64748B;">السعة:</span> <b>{row['quota_gb']} GB</b></div>
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-top:8px; font-size:0.8rem; color:#475569;">
                        <span>سعر الجيجا: <b style="color:#0EA5E9;">{row['price_per_gb']} ج.م</b></span>
                        <span>السرعة: <b>{speed_txt}</b></span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            is_checked = row["id"] in st.session_state["compare_ids"]
            checked = st.checkbox("أضف للمقارنة", value=is_checked, key=f"cmp_{row['id']}")
            if checked and row["id"] not in st.session_state["compare_ids"]:
                if len(st.session_state["compare_ids"]) < 3:
                    st.session_state["compare_ids"].append(row["id"])
                    st.rerun()
                else:
                    st.warning("الحد الأقصى للمقارنة 3 باقات في نفس الوقت.")
            elif not checked and row["id"] in st.session_state["compare_ids"]:
                st.session_state["compare_ids"].remove(row["id"])
                st.rerun()

    # جدول المقارنة Side-by-Side
    if len(st.session_state["compare_ids"]) >= 2:
        st.markdown("---")
        st.markdown("### ⚖️ مقارنة الباقات المختارة (Side-by-Side)")
        cmp_df = df[df["id"].isin(st.session_state["compare_ids"])].copy()
        cmp_display = cmp_df[["provider", "title", "type", "price", "quota_gb", "price_per_gb", "validity"]].rename(
            columns={
                "provider": "الشركة",
                "title": "اسم الباقة",
                "type": "النوع",
                "price": "السعر (ج.م)",
                "quota_gb": "السعة (GB)",
                "price_per_gb": "سعر الجيجا (ج.م)",
                "validity": "الصلاحية (يوم)",
            }
        )
        st.dataframe(cmp_display, use_container_width=True, hide_index=True)

        if st.button("🗑️ مسح اختيارات المقارنة"):
            st.session_state["compare_ids"] = []
            st.rerun()