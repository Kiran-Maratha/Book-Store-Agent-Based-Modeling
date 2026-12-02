from flask import Flask
from flask_restful import reqparse, abort, Api, Resource
import numpy as np
import firebase_script

app = Flask(__name__)
api = Api(app)

compute_forcing_terms = {
    'customer1': {'forcing_term': '0.9', 'PB': '0.8', 'PC': '0.2', 'BL': '0.8', 'BT':'0.2', 'PM': '0.5', 'RQ': '0.5', 'IC': '0.5', 'RP': '0.5', 'PS': '0.5', 'WF': '0.5'},
    'customer2': {'forcing_term': '0.1', 'PB': '0.8', 'PC': '0.2', 'BL': '0.8', 'BT':'0.2', 'PM': '0.5', 'RQ': '0.5', 'IC': '0.5', 'RP': '0.5', 'PS': '0.5', 'WF': '0.5'},
}
firebase_script.add_if_missing(compute_forcing_terms)
compute_forcing_terms.update(firebase_script.load_all())

def abort_if_customer_doesnt_exist(customer_id):
    if customer_id not in compute_forcing_terms:
        abort(404, message="Forcing term for {} doesn't exist".format(customer_id))

parser = reqparse.RequestParser()
parser.add_argument('forcing_term')

class ForcingTerm(Resource):
    def get(self, customer_id):
        abort_if_customer_doesnt_exist(customer_id)
        return compute_forcing_terms[customer_id]

    def delete(self, customer_id): 
        abort_if_customer_doesnt_exist(customer_id)
        del compute_forcing_terms[customer_id]
        firebase_script.delete(customer_id)
        return '', 204

    def put(self, customer_id):
        args = parser.parse_args()
        forcing_term = {'forcing_term': args['forcing_term']}
        compute_forcing_terms[customer_id]['forcing_term'] = args['forcing_term']
        firebase_script.save(customer_id, compute_forcing_terms[customer_id])
        return forcing_term, 201

class ForcingTermList(Resource):
    def get(self):
        return compute_forcing_terms

    def post(self):
        dl_parser = reqparse.RequestParser()
        for name in ['PM', 'RQ', 'IC', 'RP', 'PS', 'WF']:
            dl_parser.add_argument(name, type=float, required=True, help=name + ' must be a float value')
        args = dl_parser.parse_args()

        max_id = 0
        for key in compute_forcing_terms.keys():
            if key.startswith('customer'):
                try:
                    num = int(key.lstrip('customer'))
                    max_id = max(max_id, num)
                except ValueError:
                    continue
        customer_id = f'customer{max_id + 1}'

        dt = 0.6
        eta = 0.8
        array_length = 800
        alpha_param = 0.5
        beta_param = 0.5
        omega_param = 0.5
        phi_param = 0.5
        mu_param = 0.5

        BL = np.zeros(array_length)
        BT = np.zeros(array_length)
        PB = np.zeros(array_length)
        PC = np.zeros(array_length)
        S = np.zeros(array_length)
        forcing_term = np.zeros(array_length)

        BL[0] = (alpha_param * args['PM'] + (1 - alpha_param) * args['RQ']) * (1 - args['IC'])
        BT[0] = beta_param * args['RP'] + (1 - beta_param) * (omega_param * args['PS'] + (1 - omega_param) * args['WF'])
        PB[0] = phi_param * BL[0] + (1 - phi_param) * BT[0]
        PC[0] = (1 - (mu_param * BL[0] + (1 - mu_param) * BT[0])) * args['IC']
        S[0] = PB[0] * (1 - PC[0])
        forcing_term[0] = 0.1

        for t in range(1, array_length):
            BL[t] = (alpha_param * args['PM'] + (1 - alpha_param) * args['RQ']) * (1 - args['IC'])
            BT[t] = beta_param * args['RP'] + (1 - beta_param) * (omega_param * args['PS'] + (1 - omega_param) * args['WF'])
            PB[t] = phi_param * BL[t] + (1 - phi_param) * BT[t]
            PC[t] = (1 - (mu_param * BL[t] + (1 - mu_param) * BT[t])) * args['IC']
            S[t] = PB[t] * (1 - PC[t])
            forcing_term[t] = forcing_term[t-1] + eta * (S[t-1] - forcing_term[t-1]) * dt

        compute_forcing_terms[customer_id] = {
            'forcing_term': str(forcing_term[-1]),
            'PM': args['PM'], 'RQ': args['RQ'], 'IC': args['IC'],
            'RP': args['RP'], 'PS': args['PS'], 'WF': args['WF'],
            'BL': float(BL[-1]), 'BT': float(BT[-1]),
            'PB': float(PB[-1]), 'PC': float(PC[-1]),
        }
        firebase_script.save(customer_id, compute_forcing_terms[customer_id])
        return {customer_id: {'forcing_term': float(forcing_term[-1]), 'BL': float(BL[-1]), 'BT': float(BT[-1]), 'PB': float(PB[-1]), 'PC': float(PC[-1])}}, 201

api.add_resource(ForcingTermList, '/forcing_terms')
api.add_resource(ForcingTerm, '/forcing_terms/<customer_id>')

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)