"""Answer questions from one business's stored policy rows."""
import re
from datetime import date, timedelta

UNKNOWN = "This store has no saved answer for that question."
FIELDS = {
    "purchase_date": "What was the purchase date?",
    "receipt": "Do you have the receipt?",
    "unused": "Is the item unused?",
    "final_sale": "Was it marked final sale?",
}


def answer(rows, question, facts, today=None):
    today = today or date.today()
    q = question.lower().replace("’", "'")
    policies = {}
    for row in rows:
        settings = row["settings"]
        if isinstance(settings, dict):
            policies.setdefault(row["policy_type"], {}).update(settings)

    # Qualified policies take precedence over simplified eligibility rules.
    for pattern, topic, field in [
        (r"\b(pickup|pick up)\b", "service", "pickup"),
        (r"\b(cancel\w*)\b", "orders", "cancellations"),
        (r"\b(warranty|damaged|defective|incorrect delivery)\b", "service", "warranty"),
        (r"\b(support|customer service)\b", "service", "support"),
        (r"\b(returns?|exchanges?|restocking|final sale)\b", "returns", "return_details"),
        (r"\brefunds?\b", "refund", "refund_details"),
        (r"\b(payments?|paypal|cash|financing|credit cards?|visa|apple pay)\b", "service", "payments"),
    ]:
        detail = policies.get(topic, {}).get(field)
        if detail and re.search(pattern, q):
            return {"answer": detail}

    for pattern, topic, field in [
        (r"\b(refund|refunds)\b", "refund", "method"),
        (r"\b(ship|shipping|delivery)\b", "shipping", "estimate"),
        (r"\b(hours|open|close|opening|closing)\b", "hours", "schedule"),
    ]:
        if re.search(pattern, q) and not re.search(r"\breturns?\b", q):
            detail = policies.get(topic, {}).get(field)
            return {"answer": f"Saved {topic} policy: {detail}." if detail else UNKNOWN}

    if not re.search(r"\breturns?\b", q):
        return {"answer": UNKNOWN}
    rules = {**policies.get("return_conditions", {}), **policies.get("returns", {})}
    window = rules.get("return_window_days")
    if type(window) is not int or window < 0:
        return {"answer": UNKNOWN}
    summary = [f"The return window is {window} days from purchase."]
    checks = []
    for rule, field, required, description in [
        ("receipt_required", "receipt", True, "A receipt is required."),
        ("unused_only", "unused", True, "The item must be unused."),
        ("final_sale_excluded", "final_sale", False, "Final-sale items are excluded."),
    ]:
        if rules.get(rule) is True:
            checks.append((field, required, description))
            summary.append(description)
    if re.search(r"\b(policy|window|rules)\b", q) and not facts and not re.search(r"\b(my|bought|purchased)\b", q):
        return {"answer": " ".join(summary)}

    details = dict(facts)
    for field, negative, positive in [
        ("receipt", r"(?:no|without (?:a |the )?|lost (?:my |the )?|don't have (?:a |the )?)\s*receipt", r"(?:with|have) (?:my |a |the )?receipt"),
        ("unused", r"\b(?:used|worn)\b", r"\b(?:unused|unworn|never used|not used|never worn|not worn)\b"),
        ("final_sale", r"\b(?:not (?:a |marked )?|non[- ])final[- ]sale\b", r"\bfinal[- ]sale\b"),
    ]:
        if field in details:
            continue
        if field == "unused" and re.search(positive, q):
            details[field] = True
        elif re.search(negative, q):
            details[field] = False
        elif re.search(positive, q):
            details[field] = True

    purchase = details.get("purchase_date")
    if not purchase:
        match = re.search(r"\b\d{4}-\d{2}-\d{2}\b", q)
        elapsed = re.search(r"\b(\d{1,5}) days? ago\b", q)
        if match:
            purchase = match.group()
        elif elapsed:
            purchase = (today - timedelta(days=int(elapsed[1]))).isoformat()
    if purchase:
        try:
            age = (today - date.fromisoformat(purchase)).days
        except (TypeError, ValueError):
            age = -1
        if age < 0:
            return {"answer": "Enter a valid purchase date on or before today.", "needed": ["purchase_date"]}
        if age > window:
            return {"answer": f"Outside the {window}-day return window ({age} days since purchase)."}
    missing = [] if purchase else ["purchase_date"]
    for field, expected, reason in checks:
        if type(details.get(field)) is not bool:
            missing.append(field)
        elif details[field] != expected:
            return {"answer": f"This return is ineligible. {reason}"}
    if missing:
        return {"answer": " ".join(FIELDS[key] for key in missing), "needed": missing}
    if any(type(rules.get(key)) is not bool for key in ("receipt_required", "unused_only", "final_sale_excluded")):
        return {"answer": "The saved return conditions are incomplete. Please confirm eligibility with the store."}
    return {"answer": "This return is eligible under the store's saved policy."}
