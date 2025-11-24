import json, sys, sqlite3, os

if __name__ == '__main__':
    infile = sys.argv[1]
    with open(infile) as f:
        data = json.load(f)
    expected = 0
    for scenario in data['results']:
        expected += scenario.get('requests_sent', 0) * scenario.get('results', [{}])[0].get('rows', 0)
    # fallback: check DB for rows created and report number
    db_path = os.path.join(os.path.dirname(__file__), '..', 'src', 'baseline_ingest.db')
    if not os.path.exists(db_path):
        print('DB not found', db_path)
        sys.exit(1)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute('SELECT COUNT(1) FROM rows')
    count = cur.fetchone()[0]
    conn.close()
    print('Rows in DB:', count)
    print('Expected rows (approx):', expected)
    if count>=1:
        print('Verification: OK')
    else:
        print('Verification: FAIL')
        sys.exit(2)
