"""验证非均衡分组的严格比例、不可行情况和全集解。"""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path


def check(groups, gap, expected, flags=('--proportional',)):
    with tempfile.TemporaryDirectory() as t:
        src, out = Path(t)/'底表.csv', Path(t)/'结果'
        with src.open('w',encoding='utf-8-sig') as f:
            w=csv.writer(f)
            w.writerow(['标记','类别','题号','甲成功','甲步数','乙成功','乙步数'])
            for g,n in enumerate(groups):
                for i in range(n):
                    w.writerow(['',g,i,int(i>0),1,int(i==0),1])
        task=subprocess.run([sys.executable,Path(__file__).with_name('audit.py'),
                             src,out,str(gap),'甲','乙',*flags],capture_output=True,text=True)
        if expected is None:
            assert task.returncode and '没有非空解' in task.stderr and not out.exists()
        else:
            assert task.returncode==0,task.stderr
            with (out/'类别核验.csv').open(encoding='utf-8-sig') as f:
                assert [int(r['保留']) for r in csv.DictReader(f)]==expected


if __name__=='__main__':
    check([6,4,2],0,[3,2,1])
    check([6,4,2],1,None)
    check([3,2],0,None)
    check([1,1],1,[1,1])
    check([3,2],0,[3,1],())
    check([3,2],0,[2,2],('--within-group',))
    check([6,4,2],0,None,('--within-group','--proportional'))
