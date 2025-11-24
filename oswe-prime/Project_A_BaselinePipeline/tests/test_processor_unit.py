import os
import json
import tempfile
from src import processor


def test_processor_reads_and_inserts():
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.csv')
    tmp.write(b'id,timestamp,value,dimensions\n1,123456,3.14,{"a": 1}\n')
    tmp.close()
    # call main as module
    import subprocess
    res = subprocess.run(['python', 'src/processor.py', tmp.name])
    assert res.returncode == 0
    out_file = tmp.name + '.out.json'
    assert os.path.exists(out_file)
    metrics = json.load(open(out_file))
    assert metrics['insert_count'] >= 1
