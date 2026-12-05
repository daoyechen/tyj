#!/usr/bin/env python3
"""从煎法抽分量四要素：水几升、煮取几升、每服几何、日几服。

这四项是判同方最硬的佐证——药名相同、分量不同，仍可能不是同一方
（可能是不同传本加减）；分量也相同，才叫铁证。
"""
import re

CN = {"一":1,"二":2,"三":3,"四":4,"五":5,"六":6,"七":7,"八":8,"九":9,"十":10,
      "十一":11,"十二":12,"半":0.5}


def _num(s):
    """把「十二」「七」「半」转成数。"""
    if not s:
        return None
    s = s.strip()
    if s in CN:
        return CN[s]
    m = re.fullmatch(r"([一二三四五六七八九十]+)(?:升|合|分)?", s)
    if m:
        t = m.group(1)
        if t in CN:
            return CN[t]
        if t.startswith("十"):
            return 10 + CN.get(t[1:], 0)
        if "十" in t:
            a, b = t.split("十", 1)
            return CN.get(a, 1) * 10 + (CN.get(b, 0) if b else 0)
    if s.isdigit():
        return int(s)
    return None


def measures(jian: str) -> dict:
    out = {"水": None, "煮取": None, "煮取_raw": None, "每服": None, "日服": None, "raw": jian or ""}
    if not jian:
        return out
    t = jian
    m = re.search(r"以水([一二三四五六七八九十百\d]+)升", t)
    if m:
        out["水"] = _num(m.group(1))
    # 「煮取一升二合」「煮取二升半」都是复合量，要连后缀一起收
    m = re.search(r"(?:煮取|煎取)([一二三四五六七八九十半\d]+)升([一二三四五六七八九十半]+合)?", t)
    if m:
        out["煮取"] = _num(m.group(1))
        out["煮取_raw"] = m.group(1) + "升" + (m.group(2) or "")
    m2 = re.search(r"(?:煮取|煎取)([一二三四五六七八九十]+)合", t)
    if m2 and out["煮取"] is None:
        out["煮取"] = _num(m2.group(1))
        out["煮取_raw"] = m2.group(1) + "合"
    m = re.search(r"温服([一二三四五六七八九十半\d]+)(升|合)", t) or re.search(r"服([一二三四五六七八九十半\d]+)(升|合)", t)
    if m:
        v = _num(m.group(1))
        out["每服"] = f"{v}{m.group(2)}"
    m = re.search(r"日([一二三四五六七八九十两\d]+)服", t) or re.search(r"日([一二三四五六七八九十])(?:夜一)?服", t)
    if m:
        out["日服"] = _num(m.group(1))
    return out


def main():
    import json
    d = json.load(open("50_data/52_l1_assembly/tyb.json", encoding="utf-8"))
    rec = [i for i in d["items"] if i["status"] == "采录"]
    got = 0
    for i in rec:
        mm = measures(i["witnesses"][0].get("jian", ""))
        if mm["水"] or mm["煮取"] or mm["每服"]:
            got += 1
    print(f"采录 {len(rec)}，能抽出分量的 {got}（{got/len(rec)*100:.0f}%）")
    for tid in ["TYB-035", "TYB-056", "TYB-015", "TYB-104"]:
        i = next(x for x in rec if x["id"] == tid)
        mm = measures(i["witnesses"][0]["jian"])
        print(f'  {tid} {i["fang"]:12s} 水{mm["水"]} 煮取{mm["煮取"]} 每服{mm["每服"]} 日{mm["日服"]}服')


if __name__ == "__main__":
    main()
