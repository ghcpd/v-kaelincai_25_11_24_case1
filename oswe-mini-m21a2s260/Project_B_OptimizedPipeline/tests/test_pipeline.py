import os
import time
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(__file__))
SRC = os.path.join(ROOT, 'src', 'ingest.py')
DATA = os.path.join(ROOT, 'data')
os.makedirs(DATA, exist_ok=True)

def make_csv(path, nrows=50000):
    with open(path, 'w') as f:
        f.write('id,value\n')
        for i in range(nrows):
            f.write(f"{i%100},{i%100}.0\n")

def run_one(csv_path):
    t0 = time.time()
    p = subprocess.run(['python', SRC, csv_path], capture_output=True, text=True)
    return time.time()-t0, p.stdout, p.stderr

def run_test():
    csv_path = os.path.join(DATA, 'big.csv')
    if not os.path.exists(csv_path):
        print('generating csv...')
        make_csv(csv_path, nrows=50000)
    results = []
    with ThreadPoolExecutor(max_workers=4) as e:
        futures = [e.submit(run_one, csv_path) for _ in range(4)]
        for f in futures:
            results.append(f.result())
    os.makedirs(os.path.join(ROOT, 'results'), exist_ok=True)
    os.makedirs(os.path.join(ROOT, 'results'), exist_ok=True)
    with open(os.path.join(ROOT, 'results', 'optimized_metrics.json'), 'w') as fh:
        json.dump({'runs':[r[0] for r in results]}, fh, indent=2)
    print('done')

if __name__ == '__main__':
    run_test()
