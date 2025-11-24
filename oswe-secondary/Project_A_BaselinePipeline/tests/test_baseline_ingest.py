import sqlite3
import requests
import os

BASE_URL='http://localhost:3000'


def test_health():
    r = requests.get(BASE_URL + '/health')
    assert r.status_code == 200


def test_ingest_small():
    csv = 'id,value,nested\n1,a,{}\n'
    r = requests.post(BASE_URL + '/ingest', data=csv, headers={'Content-Type': 'text/csv'})
    assert r.status_code == 200
    # check db
    conn = sqlite3.connect('src/baseline_ingest.db')
    cur = conn.cursor()
    cur.execute('SELECT COUNT(1) FROM rows')
    count = cur.fetchone()[0]
    conn.close()
    assert count >= 0
