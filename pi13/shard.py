import tempfile
from dataclasses import asdict
from pi13.writer import *
from pi13 import writer


def reject(fn):
    try:
        fn()
    except (ValueError,FileExistsError):
        return
    raise AssertionError("accepted invalid input")


def run():
    with tempfile.TemporaryDirectory() as root:
        base=Path(root)
        row=dict(config=asdict(Scenario(900001)),split='fixture',group='disposable')
        target=check(row,base)
        try:
            episode(row,base,True)
        except InterruptedError:
            require(not target.exists(),'early publication')
            target.with_suffix('.partial').rename(target.with_suffix('.aborted'))
        a=episode(row,base)
        require(a==audit(row,base) and a['terminal']['success'],'record')
        reject(lambda:episode(row,base))
        reject(lambda:check(dict(row,split='train'),BASE))
        reject(lambda:capacity(CAP,RESERVE+1,1))
        reject(lambda:capacity(0,RESERVE,1))
        (target/'steps.gz').write_bytes(b'corrupt')
        reject(lambda:audit(row,base))
        b=episode(row,base/'repeat')
        require(a['hash']==b['hash'],'replay')
        bad=dict(row,config=asdict(Scenario(900002,bias=3)))
        fail=episode(bad,base)
        require(fail==audit(bad,base) and fail['events'] and not fail['terminal']['success'],'failure')
        result=dict(writer=digest(Path(writer.__file__)),success=a,failed=fail,repeat=b['hash'])
        with (OUT/'shard.json').open('x') as f:
            json.dump(result,f)
        print(a['attempts'],fail['terminal']['reason'])


if __name__=='__main__':
    run()
