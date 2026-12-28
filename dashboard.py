import json
import os
import pandas as pd
import streamlit as st

from src.wca_auth import get_wca_authorization_url, exchange_code_for_token
from src.wca_reader import fetch_wca_registrations
from src.google_sheets_reader import fetch_google_sheet
from src.data_loader import prepare_wca_dataframe, prepare_form_dataframe
from src.matcher import match_competitors
from src.validator import find_missing_in_wca, find_missing_in_form, find_event_mismatches
from src.payment_verifier import verify_all_screenshots
from src.fee_calculator import calculate_expected_fee

FEE_CONFIG_PATH = "data/fee_config.json"


def load_fee_config():
    if os.path.exists(FEE_CONFIG_PATH):
        with open(FEE_CONFIG_PATH, "r") as f:
            return {int(k): int(v) for k, v in json.load(f).get("fees", {}).items()}
    return {}


def save_fee_config(fees):
    os.makedirs("data", exist_ok=True)
    with open(FEE_CONFIG_PATH, "w") as f:
        json.dump({"fees": {str(k): v for k, v in fees.items()}}, f, indent=4)


st.set_page_config(page_title="WCA Registration Auditor", page_icon="🎲", layout="wide")
st.title("🎲 WCA Registration Auditor")

# Session state
for key, default in {
    "wca_access_token": None, "wca_raw": None, "form_raw": None,
    "matched_df": None, "missing_wca": None, "missing_form": None,
    "event_mismatches": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

st.header("1. Connect data sources")
wca_col, form_col = st.columns(2)

with wca_col:
    st.subheader("WCA competition")
    competition_input = st.text_input(
        "WCA Competition ID or URL", placeholder="ExampleCompetition2026"
    )

    if st.session_state.wca_access_token:
        st.success("WCA account connected")
        if st.button("Disconnect WCA"):
            st.session_state.wca_access_token = None
            st.session_state.wca_raw = None
            st.session_state.matched_df = None
            st.rerun()
    else:
        try:
            st.link_button("Connect to WCA", get_wca_authorization_url())
        except Exception as e:
            st.error(f"Could not create WCA authorization link: {e}")

        auth_code = st.text_input("WCA authorization code", type="password")
        if st.button("Complete WCA connection"):
            if not auth_code.strip():
                st.error("Enter the authorization code.")
            else:
                try:
                    st.session_state.wca_access_token = exchange_code_for_token(auth_code)
                    st.success("Connected to WCA.")
                    st.rerun()
                except Exception as e:
                    st.error(f"WCA authorization failed: {e}")

    if st.button("Fetch WCA registrations", disabled=not bool(st.session_state.wca_access_token)):
        if not competition_input.strip():
            st.error("Enter a competition ID or URL.")
        else:
            try:
                with st.spinner("Fetching WCA registrations..."):
                    st.session_state.wca_raw = fetch_wca_registrations(
                        competition_input, st.session_state.wca_access_token
                    )
                st.session_state.matched_df = None
                st.success(f"Fetched {len(st.session_state.wca_raw)} registrations.")
                if "Email" in st.session_state.wca_raw.columns:
                    count = st.session_state.wca_raw["Email"].notna().sum()
                    st.caption(f"Emails available: {count}/{len(st.session_state.wca_raw)}")
            except Exception as e:
                st.error(f"Could not fetch WCA registrations: {e}")

    if st.session_state.wca_raw is not None:
        st.caption(f"WCA data loaded: {len(st.session_state.wca_raw)} participants")

with form_col:
    st.subheader("Google Form responses")
    sheet_url = st.text_input(
        "Google Sheets URL",
        placeholder="https://docs.google.com/spreadsheets/d/..."
    )
    st.caption("Share the sheet with your service-account email as Viewer.")
    if st.button("Fetch Google Form responses"):
        if not sheet_url.strip():
            st.error("Paste your Google Sheets URL.")
        else:
            try:
                with st.spinner("Fetching Google Form responses..."):
                    st.session_state.form_raw = fetch_google_sheet(sheet_url)
                st.session_state.matched_df = None
                st.success(f"Fetched {len(st.session_state.form_raw)} responses.")
            except Exception as e:
                st.error(f"Could not fetch Google Sheets: {e}")
    if st.session_state.form_raw is not None:
        st.caption(f"Google Form data loaded: {len(st.session_state.form_raw)} responses")

if st.session_state.wca_raw is not None:
    with st.expander("Preview WCA registrations"):
        st.dataframe(st.session_state.wca_raw, use_container_width=True)
if st.session_state.form_raw is not None:
    with st.expander("Preview Google Form responses"):
        st.write(st.session_state.form_raw.columns.tolist())
        st.dataframe(st.session_state.form_raw.head(10), use_container_width=True)

st.divider()
st.header("2. Competition fee configuration")
if "fee_config" not in st.session_state:
    st.session_state.fee_config = load_fee_config()
fee_config = st.session_state.fee_config
num_tiers = st.number_input(
    "Maximum number of events", min_value=1, max_value=20,
    value=max(fee_config.keys(), default=12), step=1
)
with st.form("fee_configuration_form"):
    st.subheader("Enter registration fees")
    updated_fees = {
        n: st.number_input(
            f"Fee for {n} event(s) (₹)", min_value=0,
            value=int(fee_config.get(n, 0)), step=50, key=f"fee_input_{n}"
        )
        for n in range(1, int(num_tiers) + 1)
    }
    if st.form_submit_button("Save Fee Configuration"):
        if any(v <= 0 for v in updated_fees.values()):
            st.error("Enter a fee greater than zero for every tier.")
        else:
            save_fee_config(updated_fees)
            st.session_state.fee_config = updated_fees
            st.success("Fee configuration saved.")

st.divider()
st.header("3. Run registration audit")
ready = st.session_state.wca_raw is not None and st.session_state.form_raw is not None
if not ready:
    st.info("Fetch both data sources before running the audit.")

if st.button("Run registration audit", disabled=not ready):
    try:
        with st.spinner("Preparing data and matching participants..."):
            wca_df = prepare_wca_dataframe(st.session_state.wca_raw.copy())
            form_df = prepare_form_dataframe(st.session_state.form_raw.copy())
            matched = match_competitors(wca_df, form_df)
            st.session_state.matched_df = matched
            st.session_state.missing_wca = find_missing_in_wca(matched)
            st.session_state.missing_form = find_missing_in_form(matched)
            st.session_state.event_mismatches = find_event_mismatches(matched)
        st.success("Registration audit completed.")
    except Exception as e:
        st.error(f"Could not complete the audit: {e}")

matched_df = st.session_state.matched_df
if matched_df is not None:
    missing_wca = st.session_state.missing_wca
    missing_form = st.session_state.missing_form
    mismatches = st.session_state.event_mismatches

    st.header("4. Audit results")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Matched records", len(matched_df))
    c2.metric("Missing in WCA", len(missing_wca))
    c3.metric("Missing in Form", len(missing_form))
    c4.metric("Event mismatches", len(mismatches))

    t1, t2, t3 = st.tabs(["Matched Data", "Missing Registrations", "Event Mismatches"])
    with t1:
        st.dataframe(matched_df, use_container_width=True)
    with t2:
        st.subheader("Missing in WCA")
        st.dataframe(missing_wca, use_container_width=True)
        st.subheader("Missing in Form")
        st.dataframe(missing_form, use_container_width=True)
    with t3:
        st.dataframe(mismatches, use_container_width=True)

    st.header("5. 💰 Payment verification")
    st.caption("Uses your existing screenshot verification and caching pipeline.")
    if st.button("🔍 Verify Payment Screenshots"):
        fee_config = st.session_state.fee_config
        if not fee_config:
            st.error("Save the competition fee configuration first.")
        else:
            verify_df = matched_df[
                ~matched_df["missing_in_wca"] & ~matched_df["missing_in_form"]
            ].copy()
            verify_df["expected_amount"] = verify_df["events_form"].apply(
                lambda events: calculate_expected_fee(len(events), fee_config)
                if isinstance(events, list) else 0
            )
            if verify_df.empty:
                st.warning("No fully matched participants to verify.")
            else:
                progress = st.progress(0)
                status = st.empty()

                def update_progress(current, total):
                    if total:
                        progress.progress(min(current / total, 1.0))
                    status.text(f"Processing {current}/{total}...")

                try:
                    results = verify_all_screenshots(
                        verify_df, progress_callback=update_progress
                    )
                    status.text("Payment verification completed.")
                    st.dataframe(pd.DataFrame(results), use_container_width=True)
                except Exception as e:
                    st.error(f"Payment verification failed: {e}")
