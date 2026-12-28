
import streamlit as st

from src.wca_auth import (
    get_wca_authorization_url,
    exchange_code_for_token,
)

st.title("WCA OAuth Connection Test")

if "wca_access_token" not in st.session_state:
    st.session_state.wca_access_token = None

st.write("### 1. Authorize the application")

authorization_url = get_wca_authorization_url()

st.link_button("Connect to WCA", authorization_url)

st.write("### 2. Enter the authorization code")

code = st.text_input("Paste the code provided by WCA")

if st.button("Exchange Code for Token"):
    if not code.strip():
        st.error("Please enter the authorization code.")
    else:
        try:
            token = exchange_code_for_token(code)
            st.session_state.wca_access_token = token
            st.success("WCA authorization successful!")

        except Exception as error:
            st.error(f"Authorization failed: {error}")

if st.session_state.wca_access_token:
    st.success("You are connected to WCA.")
