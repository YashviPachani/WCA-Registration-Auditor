
import re
from urllib.parse import urlparse, parse_qs

import pandas as pd

from google.oauth2 import service_account
from googleapiclient.discovery import build


CREDENTIALS_PATH = "credentials.json"

SCOPES = [
    "https://www.googleapis.com/auth/drive.readonly",
    "https://www.googleapis.com/auth/spreadsheets.readonly",
]


def extract_spreadsheet_details(url):
    """Extract spreadsheet ID and optional sheet tab ID from a URL."""

    match = re.search(
        r"/spreadsheets/d/([a-zA-Z0-9_-]+)",
        url
    )

    if not match:
        raise ValueError("Invalid Google Sheets URL.")

    spreadsheet_id = match.group(1)

    parsed_url = urlparse(url)
    fragment_params = parse_qs(parsed_url.fragment)

    gid = fragment_params.get("gid", [None])[0]

    return spreadsheet_id, gid


def get_sheets_service():
    """Create an authenticated Google Sheets API client."""

    credentials = service_account.Credentials.from_service_account_file(
        CREDENTIALS_PATH,
        scopes=SCOPES
    )

    return build(
        "sheets",
        "v4",
        credentials=credentials
    )


def fetch_google_sheet(sheet_url):
    """Fetch Google Form responses from a Google Sheet."""

    spreadsheet_id, gid = extract_spreadsheet_details(sheet_url)

    service = get_sheets_service()

    # Get spreadsheet metadata and available tabs.
    metadata = service.spreadsheets().get(
        spreadsheetId=spreadsheet_id
    ).execute()

    sheets = metadata.get("sheets", [])

    if not sheets:
        raise ValueError("No sheets found in this spreadsheet.")

    # Select the tab specified by gid, or the first tab by default.
    selected_sheet = None

    if gid is not None:
        for sheet in sheets:
            properties = sheet["properties"]

            if str(properties["sheetId"]) == str(gid):
                selected_sheet = properties["title"]
                break

        if selected_sheet is None:
            raise ValueError("The requested sheet tab was not found.")

    else:
        selected_sheet = sheets[0]["properties"]["title"]

    # Read all populated cells.
    result = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"'{selected_sheet}'"
    ).execute()

    values = result.get("values", [])

    if len(values) < 2:
        raise ValueError("The spreadsheet contains no response data.")

    # Normalize rows with different numbers of columns.
    headers = values[0]
    rows = values[1:]

    normalized_rows = [
        row + [""] * (len(headers) - len(row))
        for row in rows
    ]

    df = pd.DataFrame(
        normalized_rows,
        columns=headers
    )

    return df
