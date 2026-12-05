#!/usr/bin/env python3
"""从组成字段抽药名。只做机械抽取，不做药名规范化（桂枝/桂心、术/白术不合并）。"""
import json, re, sys

# 分量字：只用来找药名与分量的分界，不从药名中剥字
NUM = "一二三四五六七八九十百千两半斤升合枚个分铢把握等钱匕许如"
# 可从药名末尾剥掉的字（炮炙法），但必须先确认剥完仍是完整药名
TRIM = "炙炮熬煨炒洗劈擘切碎打去节去皮汗出各"
# 多字炮炙/修治语，粘在药名后的成串剥
PHRASES = ["刮去皮弦", "刮去皮", "熬黑研如泥", "熬黑", "研如泥", "烧赤", "烧存性",
           "打去壳", "去壳", "去皮尖", "去皮", "去节", "去心", "去芦", "洗去腥",
           "烧", "炒", "熬", "炮", "炙", "研", "杵", "捣", "锉", "咀"]
STOP = {"上", "右", "方", "味"}


# 方后加减语的特征句式：「于X汤中加Y」「即于前方中加Y」「X汤中加Y」
REL = re.compile(r"^(?:即)?于?[\u4e00-\u9fa5\u2460-\u2473]{0,8}?(?:汤|散|丸|方)?中?[，,]?加([\u4e00-\u9fa5]{2,6}?)(?=[一二三四五六七八九十百半两斤升合枚个分铢各，,\s]|$)")
# 辅料／溶剂，不是药味
EXCLUDE = {"烧热汤", "热汤", "井泉水", "泉水", "甘澜水", "麻沸汤", "白酨浆", "苦酒",
           "清酒", "酢浆", "法醋", "醋", "蜜", "白蜜", "水"}


def herbs_tail(s: str):
    """相对方后面的完整组成（「…即是。葛根（四两）麻黄（三两）…」）。"""
    return _herbs_body(s)


def herbs(zu: str):
    if not zu:
        return []
    return _herbs_body(zu)


def _herbs_body(zu: str):
    rel = REL.match(zu.strip())
    if rel:
        # 同一条里若还给了完整组成（如葛根加半夏汤），以完整组成为准
        rest = zu[rel.end():]
        tail = herbs_tail(rest) if rest else []
        return tail if len(tail) > 1 else [rel.group(1)]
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
        for ph in PHRASES:              # 先剥多字炮炙语
            if h.endswith(ph) and len(h) - len(ph) >= 2:
                h = h[: -len(ph)]
        for _ in range(2):              # 再剥单字，剥完须 >=2
            h2 = re.sub(r"[%s]+$" % TRIM, "", h)
            if h2 == h or len(h2) < 2:
                break
            h = h2
        if h and len(h)>=2 and h not in STOP and "方" not in h and h not in EXCLUDE:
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
