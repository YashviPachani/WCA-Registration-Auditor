from pathlib import Path
import csv

from src.payment_verifier import read_amount_from_screenshot


IMAGE_DIR = Path("images/amount_test")
GROUND_TRUTH_FILE = Path("images/amount_test.csv")


def load_ground_truth():

    ground_truth = {}

    with open(GROUND_TRUTH_FILE, "r", newline="", encoding="utf-8") as f:

        reader = csv.DictReader(f)

        for row in reader:
            filename = row["filename"].strip()
            expected_amount = int(row["expected_amount"])

            ground_truth[filename] = expected_amount

    return ground_truth


def main():

    ground_truth = load_ground_truth()

    total = 0
    correct = 0

    print("\n========================================")
    print("       OCR AMOUNT DETECTION TEST")
    print("========================================")

    for filename, expected_amount in ground_truth.items():

        image_path = IMAGE_DIR / filename

        if not image_path.exists():
            print(f"SKIP | Image not found: {filename}")
            continue

        total += 1

        # IMPORTANT:
        # Do NOT provide expected_amount.
        # We want to test pure OCR detection.
        result = read_amount_from_screenshot(
            str(image_path)
        )

        detected = result.get("amount")
        confidence = result.get("confidence")
        notes = result.get("notes")

        if detected == expected_amount:
            correct += 1
            status = "PASS"
        else:
            status = "FAIL"

        print(
            f"{status:4} | "
            f"Expected: Rs.{expected_amount:<4} | "
            f"Detected: {str(detected):<7} | "
            f"Confidence: {confidence:<4} | "
            f"{filename}"
        )

        if notes:
            print(f"       Notes: {notes}")

    incorrect = total - correct

    print("\n========================================")
    print("                 SUMMARY")
    print("========================================")

    print(f"Total images : {total}")
    print(f"Correct      : {correct}")
    print(f"Incorrect    : {incorrect}")

    if total > 0:
        print(f"Accuracy     : {correct / total * 100:.2f}%")

    print("========================================")


if __name__ == "__main__":
    main()