"""按完整组核对固定基准与两种方法的跨轮非严格递增关系。"""

import csv
import sys
from itertools import product


def compare(rows):
    groups, versions, times, configs = {}, {}, {}, set()
    for row in rows:
        method, run, case, score, config, version, finished = (
            row[k].strip()
            for k in "method round case score config version finished".split()
        )
        key = method, run
        if (
            method not in ("base", "rules", "memory")
            or score not in ("0", "1")
            or not all((run, case, config, version))
        ):
            raise ValueError("无效记录")
        configs.add(config)
        if versions.setdefault(method, version) != version or times.setdefault(
            key, int(finished)
        ) != int(finished):
            raise ValueError("同方法版本不一致或组完成时间不一致")
        group = groups.setdefault(key, {})
        if case in group:
            raise ValueError("重复题号")
        group[case] = int(score)
    bases = [k for k in groups if k[0] == "base"]
    if len(bases) != 1 or len(configs) != 1:
        raise ValueError("须固定一个基准和一份共同配置")
    base = bases[0]
    if any(g.keys() != groups[base].keys() for g in groups.values()):
        raise ValueError("题单不同或不完整")
    totals = {k: sum(g.values()) for k, g in groups.items()}
    pairs = [
        (max(times[base], times[a], times[b]), a, b)
        for a, b in product(totals, repeat=2)
        if a[0] == "rules"
        and b[0] == "memory"
        and totals[base] <= totals[a] <= totals[b]
    ]
    return len(groups[base]), totals, min(pairs, default=None)


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as f:
        n, totals, pair = compare(csv.DictReader(f))
    for k, v in totals.items():
        print(*k, f"{v}/{n}", f"{v / n:.2%}")
    for method in ("rules", "memory"):
        scores = [v / n for k, v in totals.items() if k[0] == method]
        if scores:
            print(
                method,
                f"均值 {sum(scores) / len(scores):.2%}，范围 {min(scores):.2%} 至 {max(scores):.2%}",
            )
    print("首次达标组合", pair if pair else "暂无", "按结果选轮，仅供探索性比较")
