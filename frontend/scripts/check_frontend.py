import urllib.request

url='http://localhost:3000/'
with urllib.request.urlopen(url, timeout=10) as resp:
    print('Status:', resp.status)
    text = resp.read(300).decode('utf-8', errors='ignore')
    print('First bytes:\n', text)
