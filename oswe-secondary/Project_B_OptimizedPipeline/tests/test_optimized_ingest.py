import sqlite3
import requests
import os

BASE_URL='http://localhost:4000'


def test_health():
    r = requests.get(BASE_URL + '/health')
    assert r.status_code == 200


def test_ingest_small():
    csv = 'id,value,nested\n1,a,{}\n'
    r = requests.post(BASE_URL + '/ingest', data=csv, headers={'Content-Type': 'text/csv'})
    assert r.status_code == 200
    # as it's queued, we can't test DB synchronously here
    assert r.json().get('queued') == True
    # optionally check for event loop lag metric
    assert 'event_loop_lag_ms' in r.json()
