#!/usr/bin/env python3
"""两系方文对照：五脏系 51 方 × 六经系 134 方。

判定三条硬指标，**不看方名相似度、不看整串文本相似度**：
  1. 药名集合（去炮炙、去分量）—— 主指标
  2. 主治症状词集合 —— 辅指标
  3. 煎法特征词 —— 辅指标

为什么不用 difflib 整串比：同一首方在两系的症状表述用词不同，整串相似度只有
0.34（小阳旦汤 vs 桂枝汤，实为同方）。字符级相似度对「同义不同词」无效，
必须拆成症状单元比。

输出一律标「候选」，不判同源（AGENTS 二.3）。
"""
import json, csv, re, sys
sys.path.insert(0, "08_tools")
from extract_herbs import herbs
from resolve_relative import BASE
from extract_measures import measures

# 药名归一化（据 T0301／T0302 回传，承接人判定，见 _herb_norm.json）
try:
    NORM = json.load(open("50_data/52_l1_assembly/_herb_norm.json", encoding="utf-8"))
except Exception:
    NORM = {}


def norm_herbs(hs):
    return [NORM.get(h, h) for h in hs]

# 症状词表：两系表述差异大，取最小可辨单元
SYMPTOMS = [
    "发热", "恶寒", "恶风", "汗出", "自汗", "无汗", "不汗出", "头痛", "头项强痛",
    "身疼", "身疼痛", "身体疼", "骨节疼", "腰痛", "肢节烦疼",
    "喘", "咳", "干呕", "呕", "吐", "下利", "利", "小便不利", "小便数", "小便自利",
    "口渴", "渴", "欲饮水", "烦躁", "烦", "心悸", "心中悸", "心下悸",
    "腹满", "腹胀", "腹中痛", "腹痛", "少腹满", "胸胁", "胸满", "胁下",
    "谵语", "不眠", "不得卧", "厥", "手足冷", "四肢冷", "脉浮", "脉沉", "脉紧",
    "脉微", "脉洪大", "脉迟", "脉数", "脉弦", "脉弱", "脉促", "脉结",
    "潮热", "往来寒热", "寒热", "面赤", "目眩", "眩", "冒", "鼻鸣", "咽干", "咽痛",
]
# 煎法特征
METHOD = ["先煮", "去上沫", "去滓", "温服", "顿服", "分温", "日三服", "日二服", "日再服",
          "夜一服", "啜粥", "热粥", "温覆", "取微似汗", "烊", "内饴", "鸡子黄", "苦酒",
          "白酨浆", "清酒", "蜜和", "丸如", "杵为散", "方寸匕", "煮取", "煎取"]


def hits(text, vocab):
    t = text or ""
    return {w for w in vocab if w in t}


def jaccard(x, y):
    x, y = set(x or ()), set(y or ())
    if not x or not y:
        return 0.0
    return len(x & y) / len(x | y)


def main():
    d = json.load(open("50_data/52_l1_assembly/tyb.json", encoding="utf-8"))
    rec = [i for i in d["items"] if i["status"] == "采录"]
    wz = [i for i in rec if i["sys"] == "五脏"]
    lj = [i for i in rec if i["sys"] == "六经"]

    by = {i["id"]: i for i in rec}

    def full_herbs(i):
        """相对方先解析成完整组成，再参与比对。"""
        if i["id"] in BASE:
            base, add = BASE[i["id"]]
            return herbs(by[base]["witnesses"][0]["zu"]) + add
        return herbs(i["witnesses"][0]["zu"])

    def info(i):
        w = i["witnesses"][0]
        return {"id": i["id"], "fang": i["fang"], "pian": i["pian"], "page": w.get("page", ""),
                "herbs": norm_herbs(full_herbs(i)),
                "sym": hits(w.get("zhu", ""), SYMPTOMS),
                "mth": hits(w.get("jian", ""), METHOD),
                "ms": measures(w.get("jian", "")),
                "zu": w.get("zu", ""), "zhu": w.get("zhu", ""), "jian": w.get("jian", "")}

    A = [info(i) for i in wz]
    B = [info(i) for i in lj]
    rows = []
    for a in A:
        cands = []
        for b in B:
            jh = jaccard(a["herbs"], b["herbs"])
            js = jaccard(a["sym"], b["sym"])
            jm = jaccard(a["mth"], b["mth"])
            # 分量四要素：水、煮取、每服、日服，逐项比对
            ma, mb = a["ms"], b["ms"]
            # 用原始量字符串比（能区分「一升」与「一升二合」）
            def mv(m, k):
                if k == "煮取":
                    return m.get("煮取_raw")
                return m.get(k)
            keys = ["水", "煮取", "每服", "日服"]
            both = [(mv(ma, k), mv(mb, k)) for k in keys if mv(ma, k) is not None and mv(mb, k) is not None]
            ms_match = sum(1 for x, y in both if x == y)
            ms_total = len(both)
            ms_rate = ms_match / ms_total if ms_total else None
            if jh >= 0.6:                      # 药名为主：至少六成重合
                cands.append((jh, js, jm, ms_rate, ms_match, ms_total, b))
        cands.sort(key=lambda t: (-t[0], -(t[3] or 0), -t[1], -t[2]))
        for jh, js, jm, ms_rate, ms_match, ms_total, b in cands[:2]:
            same_name = (a["fang"] == b["fang"])
            msr = -1 if ms_rate is None else ms_rate
            if jh >= 0.99 and msr >= 0.99:
                lvl = "甲·药名全同＋分量全同（铁证候选）"
            elif jh >= 0.99 and msr >= 0.5:
                lvl = "乙·药名全同＋分量过半同"
            elif jh >= 0.99:
                lvl = "丙·药名全同，分量不同或缺失"
            elif jh >= 0.8:
                lvl = "丁·药名八成以上，非同一方"
            else:
                lvl = "戊·仅药名部分重合"
            rows.append({
                "五脏_id": a["id"], "五脏_方": a["fang"], "五脏_篇": a["pian"], "五脏_页": a["page"],
                "五脏_药": "、".join(a["herbs"]), "五脏_症": "、".join(sorted(a["sym"])),
                "六经_id": b["id"], "六经_方": b["fang"], "六经_篇": b["pian"], "六经_页": b["page"],
                "六经_药": "、".join(b["herbs"]), "六经_症": "、".join(sorted(b["sym"])),
                "药名": f"{jh:.2f}", "症状": f"{js:.2f}", "煎法": f"{jm:.2f}",
                "分量同": (f"{ms_match}/{ms_total}" if ms_total else "无从比"),
                "分量明细": (f'水{a["ms"]["水"] or "-"}/{b["ms"]["水"] or "-"} '
                           f'煮{a["ms"].get("煮取_raw") or "-"}/{b["ms"].get("煮取_raw") or "-"} '
                           f'服{a["ms"]["每服"] or "-"}/{b["ms"]["每服"] or "-"} '
                           f'日{a["ms"]["日服"] or "-"}/{b["ms"]["日服"] or "-"}'),
                "同名": "是" if same_name else "否", "判定": lvl,
            })
    rows.sort(key=lambda r: (-float(r["药名"]), -float(r["症状"])))
    out = "50_data/52_l1_assembly/23_对照_两系方文.csv"
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(f"候选对 {len(rows)} 条 → {out}\n")
    from collections import Counter
    for k, v in sorted(Counter(r["判定"] for r in rows).items()):
        print(f"  {k}: {v}")
    print("\n=== 甲等：药名全同＋分量全同 ===")
    for r in rows:
        if r["判定"].startswith("甲"):
            print(f'  {r["五脏_方"]:14s} × {r["六经_方"]:16s} 药{r["药名"]} 症{r["症状"]} 煎{r["煎法"]} 同名{r["同名"]}')
    print("\n=== 乙等：药名全同＋分量过半 ===")
    for r in rows:
        if r["判定"].startswith("乙"):
            print(f'  {r["五脏_方"]:14s} × {r["六经_方"]:16s} 药{r["药名"]} 症{r["症状"]} 同名{r["同名"]}')


if __name__ == "__main__":
    main()
