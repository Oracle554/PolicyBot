"""Local class-demo policy editor."""
import hmac
import secrets

from flask import Blueprint, abort, redirect, render_template, request, session, url_for

from policy_import import read_upload, suggestions
import database

owner = Blueprint("owner", __name__)
# Setting, user-facing label, storage topic, input type
FIELDS = {
    "return_window_days": ("Return window (days)", "returns", "days"),
    "receipt_required": ("Receipt required", "returns", "bool"),
    "unused_only": ("Unused items only", "return_conditions", "bool"),
    "final_sale_excluded": ("Exclude final-sale returns", "return_conditions", "bool"),
    "return_details": ("Detailed returns and exchanges", "returns", "text"),
    "refund_details": ("Detailed refunds", "refund", "text"),
    "cancellations": ("Order cancellations", "orders", "text"),
    "warranty": ("Defects and warranty", "service", "text"),
    "payments": ("Accepted payments", "service", "text"),
    "pickup": ("Store pickup", "service", "text"),
    "support": ("Customer support", "service", "text"),
    "method": ("Refund method", "refund", "text"),
    "estimate": ("Shipping estimate", "shipping", "text"),
    "schedule": ("Store hours", "hours", "text"),
}


@owner.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    request.max_content_length = 2 * 1024 * 1024
    stores = database.get_businesses()
    source = request.form if request.method == "POST" else request.args
    selected = source.get("business", str(stores[0][0]) if stores else "")
    store = next((row for row in stores if str(row[0]) == selected), None)
    if stores and not store:
        abort(404)
    token = session.setdefault("editor_token", secrets.token_hex(24))
    fields = {}
    if store:
        for row in database.get_policies(store[0]):
            settings = row["settings"]
            if isinstance(settings, dict):
                fields.setdefault(row["policy_type"], {}).update(settings)
    values = {}
    topics = {}
    for key, (_, topic, _) in FIELDS.items():
        # The chatbot prefers a value in returns over return_conditions.
        if topic == "return_conditions" and key in fields.get("returns", {}):
            topic = "returns"
        topics[key] = topic
        values[key] = fields.get(topic, {}).get(key)

    proposed = {}
    error = None
    if request.method == "POST":
        if not store or not hmac.compare_digest(token.encode(), source.get("token", "").encode()):
            abort(400)
        if source.get("action") == "preview":
            upload = request.files.get("document")
            try:
                if not upload:
                    raise ValueError("Select a policy file.")
                proposed = suggestions(read_upload(upload))
            except ValueError as exc:
                error = str(exc)
            return render_template("dashboard.html", stores=stores, store=store, fields=FIELDS,
                                   values=values, proposed=proposed, preview=True, token=token,
                                   error=error), 400 if error else 200
        key = source.get("field", "")
        if key not in FIELDS:
            abort(400)
        label, _, kind = FIELDS[key]
        raw = source.get("value", "").strip()
        value = raw
        if kind == "bool":
            if raw not in ("yes", "no"):
                error = f"Choose Yes or No for {label}."
            value = raw == "yes"
        elif kind == "days":
            if not raw.isascii() or not raw.isdecimal() or len(raw) > 6:
                error = "Enter a whole number of days from 0 to 999999."
            else:
                value = int(raw)
        elif not raw or len(raw) > 500:
            error = f"Enter 1 to 500 characters for {label}."
        if not error:
            database.save_policy_field(store[0], topics[key], key, value)
            return redirect(url_for(".dashboard", business=selected, saved=key), code=303)
    return render_template("dashboard.html", stores=stores, store=store, fields=FIELDS,
                           values=values, saved=request.args.get("saved"), token=token,
                           error=error), 400 if error else 200

