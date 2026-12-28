
import re
import pandas as pd

from src.wca_auth import fetch_authorized_wcif


def extract_competition_id(value):
    value = value.strip()

    if "/competitions/" in value:
        match = re.search(
            r"/competitions/([A-Za-z0-9_-]+)",
            value
        )

        if not match:
            raise ValueError(
                "Could not extract competition ID from URL."
            )

        return match.group(1)

    if not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError(
            "Enter a valid WCA competition ID or URL."
        )

    return value


def fetch_wca_registrations(competition_input, access_token):
    """
    Fetch competition registrations using an authorized WCA account.
    Includes participant emails when WCA makes them available.
    """

    competition_id = extract_competition_id(competition_input)

    wcif = fetch_authorized_wcif(
        competition_id,
        access_token
    )

    if "persons" not in wcif or "events" not in wcif:
        raise ValueError(
            "The returned WCIF is missing persons or events data."
        )

    event_codes = [
        event["id"]
        for event in wcif["events"]
    ]

    rows = []

    for person in wcif["persons"]:
        registration = person.get("registration")

        # Ignore people who are not registered.
        if not registration:
            continue

        row = {
            "WCA ID": person.get("wcaId"),
            "Name": person.get("name"),
            "Email": person.get("email"),
        }

        registered_events = registration.get(
            "eventIds", []
        )

        for event_code in event_codes:
            row[event_code] = (
                1 if event_code in registered_events else 0
            )

        rows.append(row)

    if not rows:
        raise ValueError(
            "No registered participants were found."
        )

    return pd.DataFrame(rows)
