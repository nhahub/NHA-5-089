import streamlit as st
from services.assistant_service import send_message


def render_assistant():
    st.title("TeleScope AI")
    st.caption("مساعدك الذكي لفهم عروض شركات الاتصالات وتحليل آراء العملاء.")

    # Initialize chat history
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    # Display previous messages
    for message in st.session_state.chat_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Chat input
    user_message = st.chat_input("اسأل TeleScope AI...")

    if user_message:
        st.session_state.chat_messages.append({"role": "user", "content": user_message})

        with st.chat_message("user"):
            st.markdown(user_message)

        with st.chat_message("assistant"):
            with st.spinner("TeleScope AI بيفكر..."):
                try:
                    response = send_message(user_message)
                    st.markdown(response)

                    st.session_state.chat_messages.append({ "role": "assistant", "content": response})

                except Exception as e:
                    st.error(f"حصل خطأ أثناء معالجة السؤال: {e}")