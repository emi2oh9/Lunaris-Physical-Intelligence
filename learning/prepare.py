from pi13.writer import *
from concurrent.futures import ProcessPoolExecutor
from learning.features import project
import numpy as np

DEST=ROOT/'results/pi20'


def convert(meta):
    key=str(meta['id'])
    row=ROWS[key]
    require(row['split'] in ('train','validation') and meta['terminal']['success'] and not meta['events'],key)
    file=check(row,BASE)/'steps.gz'
    require(digest(file)==meta['hash'],key)
    data=np.empty((2232,43),dtype=np.float64)
    with gzip.open(file) as stream:
        for j,line in enumerate(stream):
            if j%5==0 and j<11160:
                data[j//5,:36]=project(json.loads(line)[0],row['config'])
            if j%5==1:
                data[j//5,36:]=json.loads(line)[5]
    require(j==11160 and np.isfinite(data).all(),key)
    np.save(DEST/row['split']/(key+'.npy'),data)


if __name__=='__main__':
    manifest=BASE/'manifest.json'
    require(digest(manifest)==json.loads((OUT/'audit.json').read_text())['manifest'],'manifest')
    for split in ('train','validation'):
        (DEST/split).mkdir(exist_ok=True)
    rows=[m for m in json.loads(manifest.read_text()) if m['split'] in ('train','validation')]
    with ProcessPoolExecutor(8) as pool:
        for _ in pool.map(convert,rows): pass
    print(len(rows))
