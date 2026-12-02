import firebase_admin
from firebase_admin import credentials, firestore

APIKEY = ''
COLLECTION = 'customer'

firebase_admin.initialize_app(credentials.Certificate(KEY_FILE))
_col = firestore.client().collection(COLLECTION)

def load_all():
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