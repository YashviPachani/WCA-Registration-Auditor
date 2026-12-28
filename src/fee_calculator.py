import pandas as pd


def calculate_expected_fee(num_events: int, fee_config: dict) -> int:
    """Calculate expected fee using organizer-provided fee configuration."""
    return int(fee_config.get(num_events, 0))


def verify_payment(matched_df, fee_config):
    """Check payments for participants present in both WCA and Form."""

    both = matched_df[
        ~matched_df["missing_in_wca"] &
        ~matched_df["missing_in_form"]
    ].copy()

    results = []

    for _, row in both.iterrows():
        num_events = (
            len(row["events_form"])
            if isinstance(row["events_form"], list)
            else 0
        )

        expected = calculate_expected_fee(num_events, fee_config)
        paid = row.get("amount_paid")

        if pd.isna(paid):
            status = "UNKNOWN"
        else:
            diff = int(paid) - expected

            if diff == 0:
                status = "VERIFIED"
            elif diff < 0:
                status = f"UNDERPAID by ₹{abs(diff)}"
            else:
                status = f"OVERPAID by ₹{diff}"

        results.append({
            "name": row["name"],
            "wca_id": row["wca_id"],
            "events": num_events,
            "expected": expected,
            "paid": paid,
            "status": status,
        })

    return pd.DataFrame(results)