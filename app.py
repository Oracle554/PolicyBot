import secrets

from owner import owner
from flask import Flask, abort, jsonify, render_template, request

from database import get_businesses, get_policies
from engine import answer

app = Flask(__name__)
app.secret_key = secrets.token_bytes(32)
app.register_blueprint(owner)


@app.get("/")
def home():
    return render_template("index.html", businesses=get_businesses(), selected=request.args.get("business", type=int))


@app.get("/storefront")
@app.get("/storefront/<int:business>")
def storefront(business=None):
    stores = get_businesses()
    store = next((row for row in stores if business is None or row[0] == business), None)
    if store is None:
        abort(404)
    return render_template("storefront.html", store=store, stores=stores)


@app.get("/widget/<int:business>")
def widget(business):
    store = next((row for row in get_businesses() if row[0] == business), None)
    if store is None:
        abort(404)
    return render_template("index.html", widget=store)


@app.post("/api/chat")
@app.post("/widget/<int:business>/chat")
def chat(business=None):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Send a JSON object."), 400
    if business is None:
        business = data.get("business_id")
    question = data.get("question")
    facts = data.get("facts", {})
    if type(business) is not int or not isinstance(question, str) or not question.strip() or not isinstance(facts, dict):
        return jsonify(error="Select a business and enter a question. Facts must be an object."), 400
    if business not in {row[0] for row in get_businesses()}:
        return jsonify(error="Unknown business."), 404
    return jsonify(answer(get_policies(business), question, facts))


if __name__ == "__main__":
    app.run()


