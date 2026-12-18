"""按成绩事后筛选，仅用于探索。"""
import csv
import argparse
from pathlib import Path
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('src')
parser.add_argument('dest')
parser.add_argument('gap',type=int)
parser.add_argument('order',nargs='+')
parser.add_argument('--proportional',action='store_true',help='严格保持各类别比例')
parser.add_argument('--within-group',action='store_true',help='各类均须保留并满足排序')
args=parser.parse_args()
src,dest,gap,order=args.src,args.dest,args.gap,args.order
with open(src, encoding='utf-8-sig') as f:
    head, *rows = csv.reader(f)
names = [v[:-2] for v in head[3::2]]
n = len(rows)
if (gap < 0 or not n or len(set(order)) != len(order) or len(order)<2
        or len(set(names)) != len(names) or not set(order)<=set(names)
        or head[3:] != [m+t for m in names for t in ('成功','步数')]
        or any(len(r)!=len(head) or not all(r[1:3]) for r in rows)
        or len({tuple(r[1:3]) for r in rows})!=n):
    raise ValueError('请核对题号、方法、列名、间隔与重复项')
values = np.array([r[3:] for r in rows], dtype=int)
a, steps = values[:,::2].T, values[:,1::2].T
if not np.isin(a,[0,1]).all() or (steps<0).any():
    raise ValueError('成绩或步数异常')
diff = np.diff(a[[names.index(m) for m in order]],axis=0)
constraints = [LinearConstraint(diff,gap,np.inf), LinearConstraint(np.ones(n),1,np.inf)]
def solve(cost):
    z = milp(cost,integrality=1,bounds=Bounds(0,1),constraints=constraints,
             options={'mip_rel_gap':0})
    if z.status==2:
        return None
    if not z.success:
        raise RuntimeError(z.message)
    return z.x>.5

# 各层保留率与总体保留率完全相等，整数交叉相乘避免四舍五入。
groups = sorted({r[1] for r in rows})
layers = {g:np.array([r[1]==g for r in rows],dtype=int) for g in groups}
if args.within_group:
    for layer in layers.values():
        constraints.extend([LinearConstraint(layer,1,np.inf),LinearConstraint(diff*layer,gap,np.inf)])
if args.proportional:
    for layer in list(layers.values())[:-1]:
        constraints.append(LinearConstraint(n*layer-int(layer.sum()),0,0))
mask = solve(-np.ones(n))
if mask is None:
    sys.exit('所选条件下没有非空解，未放宽条件')
size = int(mask.sum())
constraints.append(LinearConstraint(np.ones(n),size,size))
mask = solve(np.arange(n)/n)
assert mask.sum()==size and (diff@mask>=gap).all()
counts = [(g,int(v.sum()),int(v@mask)) for g,v in layers.items()]
if args.proportional and any(kept*n!=total*size for _,total,kept in counts):
    raise ValueError('分组比例核验失败')
out = Path(dest)
out.mkdir(parents=True,exist_ok=False)
with (out/'逐题.csv').open('w',encoding='utf-8-sig') as f:
    w=csv.writer(f)
    w.writerow(['按成绩事后筛选，仅供探索',*head[1:]])
    for keep,r in zip(mask,rows):
        w.writerow(['保留' if keep else '排除',*r[1:]])
with (out/'汇总.csv').open('w',encoding='utf-8-sig') as f:
    w=csv.writer(f)
    w.writerow(['按成绩事后筛选','方法','成功数','成功率','平均步数','成功题平均步数','指定顺序','最小成功数差','要求等比例','要求层内排序'])
    for tag,sel in [('全量',np.ones(n,bool)),('保留',mask),('排除',~mask)]:
        for m,x,y in zip(names,a[:,sel],steps[:,sel]):
            w.writerow([tag,m,f'{x.sum()}/{len(x)}',f'{x.mean():.2%}' if len(x) else '—',
                        f'{y.mean():.2f}' if len(x) else '—',
                        f'{y[x==1].mean():.2f}' if x.sum() else '—',' → '.join(order),gap,'是' if args.proportional else '否','是' if args.within_group else '否'])

with (out/'类别核验.csv').open('w',encoding='utf-8-sig') as f:
    w=csv.writer(f)
    w.writerow(['按成绩事后筛选的类别','原题数','保留','排除','原占比','保留后占比','层内保留率',*names,'层内满足指定排序'])
    for g,total,kept in counts:
        scores = a[:,mask & layers[g].astype(bool)].sum(axis=1)
        meets = all(v>=gap for v in np.diff(scores[[names.index(m) for m in order]]))
        if args.within_group and (not kept or not meets):
            raise ValueError('层内排序核验失败')
        w.writerow([g,total,kept,total-kept,f'{total}/{n}',f'{kept}/{size}',f'{kept}/{total}',*scores,'未保留' if not kept else '是' if meets else '否'])
