"""Conservative, local extraction of common retail policy statements."""
import re
from pathlib import Path

from pypdf import PdfReader


def read_upload(upload):
    suffix = Path(upload.filename or "").suffix.lower()
    if suffix == ".pdf":
        try:
            reader = PdfReader(upload.stream)
            if reader.is_encrypted or len(reader.pages) > 20:
                raise ValueError
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as exc:
            raise ValueError("Choose a readable, unencrypted PDF of up to 20 pages.") from exc
    elif suffix in (".txt", ".md"):
        try:
            text = upload.read().decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("Save the text file as UTF-8 and try again.") from exc
    else:
        raise ValueError("Choose a TXT, Markdown or text-based PDF file.")
    if not text.strip() or "\x00" in text:
        raise ValueError("No readable text found. For scanned pages, export the text first.")
    return text


RULES = [
    ("return_window_days", r"(?:return window|return period):\s*(\d{1,6})\s*days?", None),
    ("return_window_days", r"(?:return policy|returns):\s*(?:within )?(\d{1,6})\s*days?", None),
    ("receipt_required", r"receipt required:\s*(yes|no)", None),
    ("unused_only", r"unused (?:items )?only:\s*(yes|no)", None),
    ("final_sale_excluded", r"(?:exclude final[- ]sale returns|final[- ]sale excluded):\s*(yes|no)", None),
    ("return_window_days", r"(?:we accept returns|returns?(?: are accepted)?|items (?:may|can) be returned) within (\d{1,6}) days?(?: of purchase)?", None),
    ("return_window_days", r"(\d{1,6})[- ]day return window", None),
    ("receipt_required", r"(?:a |the )?receipt (?:is )?required(?: for returns)?", "yes"),
    ("receipt_required", r"(?:no receipt (?:is )?required|(?:a )?receipt (?:is )?not required)", "no"),
    ("unused_only", r"(?:items must be unused|unused items only|only unused items (?:may|can) be returned)", "yes"),
    ("final_sale_excluded", r"(?:no final[- ]sale returns|final[- ]sale items (?:cannot be returned|are non[- ]returnable))", "yes"),
    ("method", r"(?:refund method:\s*|refunds (?:go|are issued) to (?:the )?)(.+)", None),
    ("estimate", r"(?:shipping(?: estimate)?:\s*|shipping (?:takes|in) )(.+)", None),
    ("schedule", r"(?:store hours|hours):\s*(.+)", None),
]


# Keep section text intact when a single number or toggle would lose exceptions.
SECTION_FIELDS = {
    "returns and exchanges": "return_details",
    "shipping and delivery": "estimate",
    "order cancellations": "cancellations",
    "defective items and warranty": "warranty",
    "payments and financing": "payments",
    "store pickup": "pickup",
    "store hours and customer support": "hours_support",
    "refunds": "refund_details",
}


def section_suggestions(text):
    sections = {}
    active = None
    for line in text.splitlines():
        line = line.strip()
        heading = line.strip("# :").casefold()
        if heading in SECTION_FIELDS:
            active = SECTION_FIELDS[heading]
            sections.setdefault(active, [])
        elif active and line:
            sections[active].append(line)
    result = {}
    for field, lines in sections.items():
        passage = " ".join(lines)
        if field == "hours_support":
            parts = re.split(r"(?<=\.)\s+(?=Customer support\b)", passage, maxsplit=1, flags=re.I)
            for key, part in zip(("schedule", "support"), parts):
                if 0 < len(part) <= 500:
                    result[key] = (part, part)
        elif 0 < len(passage) <= 500:
            result[field] = (passage, passage)
    return result


def suggestions(text):
    found = {}
    for part in re.split(r"[\n;]|(?<=[.!?])\s+", text):
        line = part.replace("**", "").strip(" \t#*-•").rstrip(".")
        if len(line) > 500:
            continue
        for field, pattern, fixed in RULES:
            match = re.fullmatch(pattern, line, re.I)
            if match:
                value = fixed or match[1].strip()
                if field in ("receipt_required", "unused_only", "final_sale_excluded"):
                    value = value.lower()
                found.setdefault(field, {})[value] = line
    # Conflicting statements need manual entry.
    result = {key: next(iter(matches.items())) for key, matches in found.items() if len(matches) == 1}
    result.update(section_suggestions(text))
    return result
