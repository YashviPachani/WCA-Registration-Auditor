
import streamlit as st

from src.wca_auth import (
    get_wca_authorization_url,
    exchange_code_for_token,
)
from src.wca_reader import fetch_wca_registrations


st.set_page_config(
    page_title="WCA Registration Test",
    page_icon="🎲"
)

st.title("WCA Registration Fetch Test")

if "wca_access_token" not in st.session_state:
    st.session_state.wca_access_token = None


# Step 1: Connect to WCA
st.subheader("1. Connect to WCA")

st.link_button(
    "Authorize with WCA",
    get_wca_authorization_url()
)

code = st.text_input(
    "Enter the WCA authorization code"
)

if st.button("Connect"):
    if not code.strip():
        st.error("Enter the authorization code first.")
    else:
        try:
            token = exchange_code_for_token(code)
            st.session_state.wca_access_token = token
            st.success("Successfully connected to WCA!")

        except Exception as error:
            st.error(f"Connection failed: {error}")


# Step 2: Fetch registrations
st.subheader("2. Fetch competition registrations")

competition = st.text_input(
    "WCA Competition ID or URL",
    placeholder="Example: YourCompetition2026"
)

if st.button("Fetch Registrations"):
    if not st.session_state.wca_access_token:
        st.error("Connect to WCA first.")

    elif not competition.strip():
        st.error("Enter a competition ID or URL.")

    else:
        try:
            df = fetch_wca_registrations(
                competition,
                st.session_state.wca_access_token
            )

            st.success(
                f"Fetched {len(df)} registered participants!"
            )

            email_count = df["Email"].notna().sum()

            st.write(
                f"Participant emails available: "
                f"{email_count} / {len(df)}"
            )

            st.dataframe(df, use_container_width=True)

        except Exception as error:
            st.error(f"Could not fetch registrations: {error}")
