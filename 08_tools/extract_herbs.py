#!/usr/bin/env python3
"""从组成字段抽药名。只做机械抽取，不做药名规范化（桂枝/桂心、术/白术不合并）。"""
import json, re, sys

# 分量字：只用来找药名与分量的分界，不从药名中剥字
NUM = "一二三四五六七八九十百千两半斤升合枚个分铢把握等钱匕许如"
# 可从药名末尾剥掉的字（炮炙法），但必须先确认剥完仍是完整药名
TRIM = "炙炮熬煨炒洗劈擘切碎打去节去皮汗出各"
STOP = {"上", "右", "方", "味"}


def herbs(zu: str):
    if not zu:
        return []
    # 分隔符有全角空格、半角空格两种，都要切
    s = zu.replace("\u3000", "｜").replace(" ", "｜")
    s = re.sub(r"[（(][^）)]*[）)]", "", s)          # 去括号注（炮炙法、性味）
    parts = [p.strip() for p in re.split(r"｜|。|；|;", s) if p.strip()]
    out = []
    for p in parts:
        if not re.search(r"[\u4e00-\u9fa5]", p):
            continue
        if re.match(r"^(上|右)[一二三四五六七八九十]+味", p):
            continue                                  # 「右五味」不是药
        m = re.match(r"^([\u4e00-\u9fa5]{1,8}?)(?=[%s，,\s]|$)" % NUM, p)
        if not m:
            continue
        h = m.group(1)
        # 只剥炮炙尾字，且剥完长度须 >=2（「甘草炙」→甘草 可，「五味子」→不可）
        for _ in range(2):
            h2 = re.sub(r"[%s]+$" % TRIM, "", h)
            if h2 == h or len(h2) < 2:
                break
            h = h2
        if h and h not in STOP and "方" not in h:
            out.append(h)
    return out


def main():
    d = json.load(open("50_data/52_l1_assembly/tyb.json", encoding="utf-8"))
    ok = [i for i in d["items"] if i["status"] == "采录"]
    rows = []
    bad = []
    for i in ok:
        zu = i["witnesses"][0]["zu"] if i["witnesses"] else ""
        h = herbs(zu)
        if not h:
            bad.append((i["id"], i["fang"], zu[:40]))
        rows.append((i["id"], i["sys"], i["fang"], "、".join(h), len(h)))
    print(f"采录 {len(ok)}，抽出药名 {len(ok)-len(bad)}，抽不出 {len(bad)}")
    for b in bad:
        print("  抽不出:", b[0], b[1], "|", b[2] or "(空)")
    return rows


if __name__ == "__main__":
    main()
