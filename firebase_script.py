import firebase_admin
import json
from firebase_admin import credentials, firestore
import os

APIKEY = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "serviceAccountKey.json")
COLLECTION = "customer"

def get_credentials():
    raw_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
    if raw_json:
        return credentials.Certificate(json.loads(raw_json))

    if os.path.exists(APIKEY):
        return credentials.Certificate(APIKEY)

    raise RuntimeError(
        "Firebase credentials not found. Set FIREBASE_CREDENTIALS_JSON, "
        "configure [firebase] in Streamlit secrets, or provide serviceAccountKey.json."
    )

if not firebase_admin._apps:
    firebase_admin.initialize_app(get_credentials())

_col = firestore.client().collection(COLLECTION)

def load_all(retry=None, timeout=15):
    customers = {}
    for d in _col.stream():
        customers[d.id] = d.to_dict()
    return customers

def save(customer_id, data):
    _col.document(customer_id).set(data)

def delete(customer_id):
    _col.document(customer_id).delete()

def add_if_missing(data):
    existing = load_all()
    for customer_id, data in data.items():
        if customer_id not in existing:
            save(customer_id, data)

def delete_all():
    print('----Warning----')
    user_input = input('are you sure? yes/no: ').strip().lower()
    if user_input == 'yes':
        count = 0
        for row in _col.list_documents():
            row.delete()
            count += 1
    print(f'{count} row deleted')
    return count