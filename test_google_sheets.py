
import streamlit as st

from src.google_sheets_reader import fetch_google_sheet

st.title("Google Sheets Connection Test")

sheet_url = st.text_input(
    "Paste your Google Form Responses Sheet URL",
    placeholder="https://docs.google.com/spreadsheets/d/..."
)

if st.button("Fetch Google Form Responses"):

    if not sheet_url.strip():
        st.error("Please enter a Google Sheets URL.")

    else:
        try:
            df = fetch_google_sheet(sheet_url)

            st.success(
                f"Successfully fetched {len(df)} responses!"
            )

            st.write("Columns detected:")
            st.write(df.columns.tolist())

            st.dataframe(df, use_container_width=True)

        except Exception as error:
            st.error(f"Could not fetch Google Sheets: {error}")
