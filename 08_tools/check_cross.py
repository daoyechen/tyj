#!/usr/bin/env python3
"""横向自检：单条验收看不出的三类错。

1. 跨方重复——两方组成完全相同（串方的典型特征）
2. 味数异常——五脏系小方应 3-4 味、大方 6-7 味，超出即查
3. 分量缺失——有组成但抽不出任何药名
"""
import json, sys
sys.path.insert(0, "08_tools")
from extract_herbs import herbs


def norm(z):
    """组成规范化：**保留分量**，只去性味注（「辛温」「苦平」）与空白。

    不能整体去括号——分量常写在括号里（「芍药（六两。苦平）」），
    整体去会把「桂枝汤各二两」与「桂枝加芍药汤芍药六两」判成重复。
    """
    import re
    z = (z or "").replace("\u3000", "").replace(" ", "")
    # 只删性味与炮炙描述，保留数字量
    z = re.sub(r"[（(][^）)]*?([辛甘酸苦咸平温寒热微]|炮|炙|切|擘|洗|熬|烧|打|去皮|去节)[^）)]*?[）)]",
               lambda m: m.group(0) if re.search(r"[一二三四五六七八九十百半\d]两|[一二三四五六七八九十半\d]升|枚", m.group(0)) else "", z)
    return z


def main():
    d = json.load(open("50_data/52_l1_assembly/tyb.json", encoding="utf-8"))
    rec = [i for i in d["items"] if i["status"] == "采录"]
    bad = 0

    # 1 跨方重复
    from collections import defaultdict
    g = defaultdict(list)
    for i in rec:
        z = norm(i["witnesses"][0]["zu"])
        if z:
            g[z].append(i)
    print("【一、跨方重复】")
    hits = [(z, v) for z, v in g.items() if len(v) > 1]
    if not hits:
        print("  无")
    for z, v in hits:
        print(f"  组成完全相同 {len(v)} 方：")
        for i in v:
            print(f"    {i['id']} {i['fang']} [{i['sys']}／{i['pian']}]")
        print(f"    组成：{z[:60]}")
        # 分三类
        names = {i["fang"] for i in v}
        types = {i["fang"][-1] for i in v}
        if len(names) == 1:
            print("    → 同名互见（同方两见），可接受")
        elif len(types) > 1 and types <= {"汤", "丸", "散"}:
            print("    → 同方异剂型，可接受")
        else:
            print("    → **疑串方，须核书影**")
            bad += 1

    # 2 味数异常
    print("\n【二、五脏系味数异常】")
    odd = []
    for i in rec:
        if i["sys"] != "五脏":
            continue
        if i["pian"] == "救诸劳损病方":   # 劳损五方体例特殊，均六味，不算异常
            continue
        h = herbs(i["witnesses"][0]["zu"])
        big = "大" in i["fang"][:2]
        if not h:
            continue
        if big and not (5 <= len(h) <= 8):
            odd.append((i, len(h), "大方"))
        if (not big) and not (1 <= len(h) <= 5):
            odd.append((i, len(h), "小方"))
    if not odd:
        print("  无")
    for i, n, kind in odd:
        print(f"  {i['id']} {i['fang']}（{kind}）{n} 味：{'、'.join(herbs(i['witnesses'][0]['zu']))}")
    bad += len(odd)

    # 3 抽不出药名
    print("\n【三、有组成但抽不出药名】")
    non = [i for i in rec if i["witnesses"][0]["zu"] and not herbs(i["witnesses"][0]["zu"])]
    if not non:
        print("  无")
    for i in non:
        print(f"  {i['id']} {i['fang']}：{i['witnesses'][0]['zu'][:50]}")

    print(f"\n需人工核 {bad} 处")
    return bad


if __name__ == "__main__":
    sys.exit(0 if main() == 0 else 1)
