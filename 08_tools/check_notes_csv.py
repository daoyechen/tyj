#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""注疏摘录交付件自检：交付_<包号>.csv 的机械约束。

只读，不改文件。纯标准库，Python >= 3.8。

用法：
    python3 check_notes_csv.py 交付_T0701.csv
    python3 check_notes_csv.py 交付_T0701.csv --range 1-32 --book 汤液经钩考
    python3 check_notes_csv.py 交付_T0701.csv --no-range

退出码：
    0  全部通过
    1  有 P1（必改）
    3  有 P2 提示，无 P1
    2  文件读不了 / 参数错

P1 = 改不改会影响验收判定的（列不对、枚举越界、页码不在范围内、存疑空、无 BOM）
P2 = 精度与体例提示（同页同类型重复原文、原文含换行、篇／方写了页码）
"""

import argparse
import csv
import io
import os
import re
import sys

COLS = ["印刷页", "类型", "篇／方", "原文", "关键词", "存疑"]
COLS7 = ["印刷页", "类型", "篇／方", "原文", "简体", "关键词", "存疑"]  # 双记：原文＋简体
TYPES = {"A考订", "B训释"}
KEYWORDS = {"错简", "改属", "条属", "补脱", "改字", "篇旨",
            "命名", "字音", "字义", "字形", "名物", "通假"}
P1, P2 = [], []


def p1(msg):
    P1.append(msg)


def p2(msg):
    P2.append(msg)


def parse_range(s):
    """'1-32' / '33-48' / '160-179,191' → set of int。"""
    out = set()
    for part in str(s).replace("，", ",").split(","):
        part = part.strip()
        if not part:
            continue
        m = re.fullmatch(r"(\d+)\s*[-–~]\s*(\d+)", part)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if a > b:
                raise ValueError(f"页码区间倒置：{part}")
            out.update(range(a, b + 1))
        elif part.isdigit():
            out.add(int(part))
        else:
            raise ValueError(f"看不懂的区间写法：{part}")
    return out


def read_bytes(path):
    with open(path, "rb") as fh:
        return fh.read()


def main():
    ap = argparse.ArgumentParser(description="注疏摘录交付件自检")
    ap.add_argument("csv", help="交付_<包号>.csv 路径")
    ap.add_argument("--range", dest="rng", default="",
                    help="本包页范围，如 1-32；给了就查页码是否越界")
    ap.add_argument("--book", default="",
                    help="印刷页列必须带的书名；不填则不查书名（换书时不填，别沿用旧书名）")
    ap.add_argument("--no-range", action="store_true", help="不查页范围")
    ap.add_argument("--allow-empty", action="store_true", help="允许空表")
    a = ap.parse_args()

    if not os.path.isfile(a.csv):
        print(f"读不了文件：{a.csv}")
        return 2

    raw = read_bytes(a.csv)
    print(f"文件 {a.csv}  {len(raw)} 字节")

    # ---- 编码：必须 UTF-8 带 BOM
    if not raw.startswith(b"\xef\xbb\xbf"):
        p1("无 UTF-8 BOM。Excel 双击会中文乱码，须存成「UTF-8 带 BOM」")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            print("✗ 不是 UTF-8，无法继续解析")
            return 1
    else:
        text = raw[3:].decode("utf-8", "replace")

    # ---- 表头
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        p1("空文件")
        return report(a)

    head = [h.strip() for h in rows[0]]
    if head not in (COLS, COLS7):
        p1(f"表头不符。应为 {COLS} 或 {COLS7}，实为 {head}")
    dual = (head == COLS7)
    COLS_U = COLS7 if dual else COLS

    body = [r for r in rows[1:] if any((c or "").strip() for c in r)]
    if not body and not a.allow_empty:
        p1("空表（只有表头，没有数据行）")
        return report(a)

    rng = None
    if a.rng and not a.no_range:
        try:
            rng = parse_range(a.rng)
        except ValueError as e:
            print(f"参数错：{e}")
            return 2

    seen = {}
    for i, r in enumerate(body, start=2):
        if len(r) != len(COLS_U):
            p1(f"第{i}行 列数 {len(r)}，应为 {len(COLS_U)}")
            continue
        c = [x.strip() for x in r]
        if dual:
            page, typ, where, text_c, simp, kw, doubt = c
            if not simp:
                p2(f"第{i}行 简体列空（双记形态须填检索键，填不出写「转写待核」）")
        else:
            page, typ, where, text_c, kw, doubt = c; simp = None
        loc = f"第{i}行"

        # 类型
        if typ not in TYPES:
            p1(f"{loc} 类型「{typ}」非法，只能 A考订／B训释")

        # 关键词：单个或 ＋ 连两个，都在表内
        if not kw:
            p1(f"{loc} 关键词空")
        else:
            parts = re.split(r"\s*[＋+]\s*", kw)
            if len(parts) > 2:
                p1(f"{loc} 关键词「{kw}」连了 {len(parts)} 个，最多两个")
            for k in parts:
                if k not in KEYWORDS:
                    p1(f"{loc} 关键词「{k}」不在 12 词表内（不许自造）")

        # 印刷页：带书名 + 取页号
        m = re.search(r"p\s*(\d+)", page)
        if not page:
            p1(f"{loc} 印刷页空")
        elif not re.search(r"[\u4e00-\u9fff]", page):
            p1(f"{loc} 印刷页「{page}」没带书名，无法判断是哪本书")
        elif a.book and a.book not in page:
            p2(f"{loc} 印刷页「{page}」未含「{a.book}」，确认没写错书")
        if m and rng is not None:
            n = int(m.group(1))
            if n not in rng:
                p1(f"{loc} 页码 p{n} 不在本包范围（{a.rng}）")

        # 原文
        if not text_c:
            p1(f"{loc} 原文空")
        elif "\n" in text_c or "\r" in text_c:
            p2(f"{loc} 原文含换行，一条应为一行")

        # 存疑：不许空，可写「无」
        if not doubt:
            p1(f"{loc} 存疑空。没有就写「无」，空着分不清是没存疑还是忘了填")

        # 篇／方 不该写页码
        if re.search(r"\bp\s*\d{2,3}\b", where):
            p2(f"{loc} 篇／方列里写了页码「{where}」，该列只写卷·篇／方")

        # 同页同类型同原文重复
        key = (page, typ, text_c)
        if text_c:
            if key in seen:
                p2(f"{loc} 与第{seen[key]}行 印刷页+类型+原文完全相同（抄重？）")
            else:
                seen[key] = i

    nA = sum(1 for r in body if len(r) == len(COLS_U) and r[1].strip() == "A考订")
    nB = sum(1 for r in body if len(r) == len(COLS_U) and r[1].strip() == "B训释")
    print(f"数据行 {len(body)} 条：A考订 {nA}、B训释 {nB}")
    return report(a)


def report(a):
    print()
    if P1:
        print(f"✗ P1 必改 {len(P1)} 项：")
        for x in P1[:40]:
            print("   ", x)
        if len(P1) > 40:
            print(f"    ……另有 {len(P1) - 40} 项")
    if P2:
        print(f"? P2 提示 {len(P2)} 项（不影响验收判定）：")
        for x in P2[:15]:
            print("   ", x)
    if not P1 and not P2:
        print("✓ 全部通过")
        return 0
    if P1:
        return 1
    print("✓ 无 P1，可以交件")
    return 3


if __name__ == "__main__":
    sys.exit(main())
