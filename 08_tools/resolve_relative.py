#!/usr/bin/env python3
"""解析「于前方中加×即是」类相对方，合成完整组成后再参与比对。

三类分法：
  A 相对方：能指到具体基础方（「前方」「××汤中」），可解析
  B 索引方：指向别篇（「方见下篇」「见后吐利门」），本处无组成，不解析
  C 独方：自具组成但抽取失败（如「妇人里裈…烧灰」），人工标注
"""
import json, re, sys
sys.path.insert(0, "08_tools")
from extract_herbs import herbs

# 人工认定的基础方（据原文语义，不据方名猜）
BASE = {
    "TYB-058": ("TYB-057", ["吴茱萸", "生姜"]),      # 当归四逆汤 + 吴茱萸、生姜
    "TYB-069": ("TYB-056", ["附子"]),                # 桂枝汤 + 附子
    "TYB-098": ("TYB-052", ["甘草"]),                # 栀子汤 + 甘草
    "TYB-099": ("TYB-052", ["生姜"]),                # 栀子汤 + 生姜
    "TYB-121": ("TYB-120", ["大黄"]),                # 桂枝加芍药汤 + 大黄
    "TYB-141": ("TYB-081", ["人参"]),                # 四逆汤 + 人参
}
INDEX = {"TYB-072", "TYB-073", "TYB-076", "TYB-127"}   # 索引方，本处无组成
SOLO = {"TYB-105", "TYB-172", "TYB-089"}               # 独方或空


def main():
    d = json.load(open("50_data/52_l1_assembly/tyb.json", encoding="utf-8"))
    by = {i["id"]: i for i in d["items"]}
    out = []
    for tid, (base, add) in BASE.items():
        it, bt = by[tid], by[base]
        bh = herbs(bt["witnesses"][0]["zu"])
        full = bh + add
        out.append({"id": tid, "fang": it["fang"], "kind": "相对方·已解析",
                    "base": f'{base} {bt["fang"]}', "base_herbs": "、".join(bh),
                    "add": "、".join(add), "full_herbs": "、".join(full), "n": len(full)})
        print(f'{tid} {it["fang"]:22s} = {bt["fang"]}({len(bh)}味) + {"、".join(add)} → {len(full)}味')
    for tid in INDEX:
        it = by[tid]
        print(f'{tid} {it["fang"]:22s} 索引方，本处无组成，不解析')
    for tid in SOLO:
        it = by[tid]
        print(f'{tid} {it["fang"]:22s} 独方，原方无组成或抽取失败')
    json.dump(out, open("50_data/52_l1_assembly/_relative_resolved.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"\n已解析 {len(out)} 条")


if __name__ == "__main__":
    main()
