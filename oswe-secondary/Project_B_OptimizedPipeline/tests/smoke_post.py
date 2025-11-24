import requests, json
s='id,value,nested\n'
for i in range(200):
    s += '{},value_{},{}\n'.format(i,i,json.dumps({'a':i}))
resp = requests.post('http://localhost:50051/stream_ingest', data=s, headers={'Content-Type':'text/csv'}, timeout=30)
print('status', resp.status_code)
print(resp.text[:400])
