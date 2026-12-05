import streamlit as st
from src.ai.assistant.assistant import TelecomAssistant


def get_assistant():
    if "telecom_assistant" not in st.session_state:
        st.session_state.telecom_assistant = TelecomAssistant()

    return st.session_state.telecom_assistant


def send_message(user_message: str):
    assistant = get_assistant()
    return assistant.chat(user_message)