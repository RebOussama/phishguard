import json
import urllib.request

API = 'http://127.0.0.1:8000'
HEADERS = {'Content-Type':'application/json','X-API-KEY':'dev-key-123'}

def post(path, payload):
    url = API + path
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers=HEADERS, method='POST')
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.read().decode('utf-8')

def get(path):
    url = API + path
    req = urllib.request.Request(url, headers={'X-API-KEY':'dev-key-123'})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.read().decode('utf-8')

if __name__ == '__main__':
    print('Testing /predict...')
    feature_names = [
        "having_IP_Address","URL_Length","Shortining_Service","having_At_Symbol",
        "double_slash_redirecting","Prefix_Suffix","having_Sub_Domain","SSLfinal_State",
        "Domain_registeration_length","Favicon","port","HTTPS_token","Request_URL",
        "URL_of_Anchor","Links_in_tags","SFH","Submitting_to_email","Abnormal_URL",
        "Redirect","age_of_domain","DNSRecord","web_traffic","Page_Rank","Google_Index",
        "Links_pointing_to_page","Statistical_report",
    ]
    features = {name: 0 for name in feature_names}
    try:
        r = post('/predict', {'features': features, 'model': 'xgboost', 'threshold': 0.5})
        print('Predict response:', r)
    except Exception as e:
        print('Predict failed:', e)

    print('\nTesting /batch...')
    try:
        batch_items = [{'features': features, 'model':'xgboost'} for _ in range(2)]
        r = post('/batch', {'items': batch_items})
        print('Batch response:', r)
    except Exception as e:
        print('Batch failed:', e)

    print('\nTesting /metrics...')
    try:
        r = get('/metrics')
        print('Metrics response:', r)
    except Exception as e:
        print('Metrics failed:', e)
