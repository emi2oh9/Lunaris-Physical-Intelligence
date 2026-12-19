"""Replay your own 36-element observations on stdin. A JSON vector per line."""
from learning.rollout import worker,ask
import sys,json

if __name__=='__main__':
    proc=worker()
    try:
        ask(proc,sys.argv[1])
        for line in sys.stdin:
            x=json.loads(line)
            if type(x)!=list or len(x)!=36:
                raise ValueError('36 inputs required')
            print(json.dumps(ask(proc,x)),flush=True)
    finally:
        proc.stdin.close()
        proc.wait()
