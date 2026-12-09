#!/usr/bin/env python3
"""对校 CSV 自检器（十列篇目对校表）。

用法：
    python3 check_collate_csv.py 对校_T1001.csv --range-gk 1-47 --range-ys 4-69

退出码：0 全过；1 有 P1 必改；2 参数/文件问题；3 仅 P2 提示。
"""
import argparse, csv, re, sys, os
from collections import Counter

COLS = ["序号","层级","项名","钩考位置","钩考文字","排印本位置","排印本文字","判定","差异说明","存疑"]
LEVELS = {"卷","篇","方"}
VERDICTS = {"同","异","缺"}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--range-gk", default="", help="钩考页码范围 a-b")
    ap.add_argument("--range-ys", default="", help="排印本 PDF 页范围 a-b")
    a = ap.parse_args()

    if not os.path.exists(a.path):
        print(f"✗ 文件不存在：{a.path}"); return 2
    raw = open(a.path, "rb").read()
    if not raw.startswith(b"\xef\xbb\xbf"):
        print("✗ P1 必改：缺 UTF-8 BOM"); return 1

    rows = list(csv.reader(raw.decode("utf-8-sig").splitlines()))
    if not rows:
        print("✗ P1 必改：空文件"); return 1
    head, data = rows[0], [r for r in rows[1:] if any(c.strip() for c in r)]

    p1, p2 = [], []

    if head != COLS:
        p1.append(f"表头不符。应为 {COLS}，实为 {head}")
    for i, r in enumerate(data, 2):
        loc = f"第{i}行"
        if len(r) != 10:
            p1.append(f"{loc} 列数 {len(r)}，应为 10"); continue
        rec = dict(zip(COLS, r))
        if rec["层级"] not in LEVELS:
            p1.append(f"{loc} 层级「{rec['层级']}」不在 卷/篇/方 内")
        v = rec["判定"]
        if v not in VERDICTS:
            p1.append(f"{loc} 判定「{v}」不在 同/异/缺 内")
        if v in ("异","缺") and rec["差异说明"].strip() in ("", "—", "-"):
            p1.append(f"{loc} 判定为「{v}」但差异说明为空")
        if not rec["存疑"].strip():
            p1.append(f"{loc} 存疑列空（无疑问也要写「无」）")
        if not re.fullmatch(r"\d+", rec["序号"].strip()):
            p2.append(f"{loc} 序号非数字：「{rec['序号']}」")
        for col, key, spec in (("钩考位置","range_gk",a.range_gk), ("排印本位置","range_ys",a.range_ys)):
            if not spec: continue
            if v == "缺" and not rec[col].strip():
                continue   # 缺的一方位置可空，写「（无）」也行
            m = re.search(r"p?(\d+)", rec[col])
            if not m:
                if "无" in rec[col] or v == "缺":
                    continue
                p1.append(f"{loc} {col} 无页码：「{rec[col]}」"); continue
            lo, hi = (int(x) for x in spec.split("-"))
            n = int(m.group(1))
            if not (lo <= n <= hi):
                p1.append(f"{loc} {col} = p{n}，超出本包范围 {lo}-{hi}")
        if not rec["项名"].strip():
            p1.append(f"{loc} 项名为空")

    # 抄重：同层级同项名同判定
    keys = Counter((r[1], r[2], r[7]) for r in data if len(r) == 10)
    for k, c in keys.items():
        if c > 1:
            p2.append(f"抄重嫌疑：层级「{k[0]}」项名「{k[1]}」判定「{k[2]}」出现 {c} 次")
    # 缺项不写说明
    if data:
        miss = [r for r in data if len(r) == 10 and r[7] == "缺" and not any(k in r[8] for k in ("缺","无","未","没有"))]
        if miss:
            p2.append(f"{len(miss)} 行判定「缺」，差异说明里没写明哪边缺")

    print(f"文件 {a.path}")
    print(f"数据行 {len(data)}：卷 {sum(1 for r in data if len(r)==10 and r[1]=='卷')}、"
          f"篇 {sum(1 for r in data if len(r)==10 and r[1]=='篇')}、"
          f"方 {sum(1 for r in data if len(r)==10 and r[1]=='方')}")
    if data:
        print("判定分布：", dict(Counter(r[7] for r in data if len(r) == 10)))
    print()
    if p1:
        print(f"✗ P1 必改 {len(p1)} 项：")
        for x in p1[:25]: print("   ", x)
        if len(p1) > 25: print(f"    ……另有 {len(p1)-25} 项")
    for x in p2[:10]:
        print("△ P2 提示：", x)
    if not p1 and not p2:
        print("✓ 全部通过"); return 0
    if p1:
        return 1
    print("△ 仅 P2 提示，可交"); return 3

if __name__ == "__main__":
    sys.exit(main())
