import os
import json
import tempfile
import subprocess
import time


def test_grpc_processor_unit():
    # generate a quick CSV
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.csv')
    tmp.write(b'id,timestamp,value,dimensions\n1,123456,3.14,{"a": 1}\n')
    tmp.close()
    # start grpc server
    p = subprocess.Popen(['python', 'src/processor_grpc.py', '--port', '50051', '--db', tmp.name + '.db'])
    time.sleep(1)
    try:
        # send via client
        res = subprocess.run(['python', 'src/client_grpc.py', tmp.name], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert res.returncode == 0
    finally:
        p.terminate()
*** End Patch
