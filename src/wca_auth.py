
import requests
import streamlit as st
from urllib.parse import urlencode

WCA_BASE_URL = "https://www.worldcubeassociation.org"
TOKEN_URL = f"{WCA_BASE_URL}/oauth/token"


def get_wca_authorization_url():
    """Build the URL where the organizer authorizes the application."""

    client_id = st.secrets["wca"]["client_id"]
    redirect_uri = st.secrets["wca"]["redirect_uri"]

    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "public manage_competitions",
    }

    return f"{WCA_BASE_URL}/oauth/authorize?{urlencode(params)}"


def exchange_code_for_token(authorization_code):
    """Exchange the authorization code for an access token."""

    response = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "client_id": st.secrets["wca"]["client_id"],
            "client_secret": st.secrets["wca"]["client_secret"],
            "code": authorization_code.strip(),
            "redirect_uri": st.secrets["wca"]["redirect_uri"],
        },
        timeout=30,
    )

    response.raise_for_status()
    token_data = response.json()

    if "access_token" not in token_data:
        raise ValueError("WCA did not return an access token.")

    return token_data["access_token"]


def fetch_authorized_wcif(competition_id, access_token):
    """Fetch private competition WCIF using the OAuth access token."""

    url = (
        f"{WCA_BASE_URL}/api/v0/competitions/"
        f"{competition_id}/wcif"
    )

    response = requests.get(
        url,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=30,
    )

    if response.status_code == 403:
        raise PermissionError(
            "WCA denied access. Check that your account is a "
            "competition manager and that the required permissions "
            "were granted."
        )

    if response.status_code == 404:
        raise ValueError("Competition not found.")

    response.raise_for_status()
    return response.json()
