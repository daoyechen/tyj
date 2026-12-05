#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查 50_data/52_l1_assembly/tyb.json 的结构约束。

只读，不改数据。退出码 0 合格，1 有错，2 文件读不了。

用法：
    python3 08_tools/check_tyb.py [路径]
"""

import json
import sys
from collections import Counter

REQUIRED = ["id", "fang", "alias", "sys", "pian", "attr", "status", "witnesses", "parallel", "note"]
SYS = {"五脏", "六经", "两系"}
ATTR = {"经法引文", "陶撰", "增订", "存疑"}
STATUS = {"候选", "采录", "退改中", "剔出"}
EVIDENCE = {"A", "B", "C"}

# 各篇应有的方数（据《辅行诀》底本篇目，见 01_skeleton/骨架结构/辅行诀_篇目结构.md）
PIAN_EXPECT_WZ = {
    "辨肝脏病证文并方": 4,
    "辨心脏病证文并方": 4,
    "又心胞病方": 4,
    "辨脾脏病证文并方": 4,
    "辨肺脏病证文并方": 4,
    "辨肾脏病证文并方": 4,
    "救诸病误治方": 5,
    "救诸劳损病方": 5,
    "外感天行病方": 12,
    "治中恶卒死方": 5,
}

# 六经系各篇应有方数（据《汤液经钩考》目录，见 01_skeleton/骨架结构/汤液经钩考_篇目结构.md）
PIAN_EXPECT_LJ = {
    "卷一·太阳病证论第一": 0, "卷一·阳明病证论第二": 0, "卷一·少阳病证论第三": 0,
    "卷一·太阴病证论第四": 0, "卷一·少阴病证论第五": 0, "卷一·厥阴病证论第六": 0,
    "卷二·病不可发汗证第七": 4, "卷二·病可发汗证第八": 11, "卷二·发汗以后证第九": 14,
    "卷三·病不可吐可吐吐后证第十": 2, "卷三·病不可下证第十一": 1, "卷三·病可下证第十二": 3,
    "卷三·发汗吐下后证第十三（附差后劳复阴阳易）": 19,
    "卷四·结胸痞第十四（附颈项强）": 13, "卷四·腹痛第十五（附宿食）": 5,
    "卷四·呕吐哕第十六": 5, "卷四·吐利第十七": 5, "卷四·下利第十八": 8,
    "卷五·下利便脓血第十九": 1, "卷五·火邪清血第二十": 3, "卷五·气上撞第二十一": 2,
    "卷五·心下悸第二十二": 4, "卷五·消渴第二十三": 2, "卷五·衄第二十四": 0,
    "卷五·如疟第二十五": 2, "卷五·热入血室第二十六": 0,
    "卷六·发狂喜忘瘀血第二十七": 4, "卷六·发黄第二十八": 3, "卷六·中湿第二十九": 6,
    "卷六·风水皮水黄汗肺胀第三十": 8, "卷六·中暍第三十一": 1,
    "卷六·刚痉柔痉项背强第三十二": 2, "卷六·咽痛第三十三": 6,
    "卷末·辨脉法": 0, "卷末·平脉法上": 0, "卷末·平脉法下": 0,
    "附录·辨中风伤寒温病": 0, "附录·论方药分量": 0, "跋·跋": 0,
}


def main(path="50_data/52_l1_assembly/tyb.json"):
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except Exception as e:  # noqa: BLE001
        print(f"[读不了] {path}: {e}")
        return 2

    items = doc.get("items") or []
    errors, warns = [], []

    if not items:
        errors.append("items 为空")

    # 1. 字段齐备与枚举值
    for it in items:
        tid = it.get("id") or "<无 id>"
        for k in REQUIRED:
            if k not in it:
                errors.append(f"{tid}: 缺字段 {k}")
        if it.get("sys") not in SYS:
            errors.append(f"{tid}: sys 非法 {it.get('sys')!r}")
        if it.get("attr") not in ATTR:
            errors.append(f"{tid}: attr 非法 {it.get('attr')!r}")
        if it.get("status") not in STATUS:
            errors.append(f"{tid}: status 非法 {it.get('status')!r}")

    # 2. id 连续且不重
    ids = [it.get("id") for it in items]
    dup = [k for k, v in Counter(ids).items() if v > 1]
    if dup:
        errors.append(f"重号: {dup}")
    nums = []
    for i in ids:
        if isinstance(i, str) and i.startswith("TYB-") and i[4:].isdigit():
            nums.append(int(i[4:]))
        else:
            errors.append(f"id 格式不对: {i!r}")
    if nums and nums != list(range(1, len(nums) + 1)):
        errors.append(f"id 不连续或乱序: 首 {nums[0]} 末 {nums[-1]} 共 {len(nums)}")

    # 3. 见证：有见证者四件须齐；无见证者须说明原因
    for it in items:
        tid = it.get("id")
        ws = it.get("witnesses") or []
        if not ws:
            fang = it.get("fang", "")
            note = it.get("note", "")
            if "占位" not in note and "未亲见" not in note:
                warns.append(f"{tid}: 无见证且 note 未说明（fang={fang!r}）")
            continue
        for w in ws:
            for k in ("ty", "base", "page", "text", "evidence"):
                if k not in w:
                    errors.append(f"{tid}: 见证缺 {k}")
            if w.get("evidence") not in EVIDENCE:
                errors.append(f"{tid}: 见证 evidence 非法 {w.get('evidence')!r}")
            if not w.get("page") and not w.get("line"):
                warns.append(f"{tid}: 见证无页无行，出处不完整")
            # 有正文者：分段三件须齐，且与 text 不矛盾
            parts = [w.get(k) or "" for k in ("zu", "jian", "zhu")]
            if any(parts) and not all(parts):
                miss = [k for k, v in zip(("zu", "jian", "zhu"), parts) if not v]
                warns.append(f"{tid}: 正文分段不全，缺 {miss}")
            if any(parts) and w.get("text"):
                joined = "／".join(v for v in parts if v)
                if joined != w.get("text"):
                    errors.append(f"{tid}: text 与 zu/jian/zhu 拼接不一致")

    # 4. 方名带问号/待核者，attr 必须是存疑
    for it in items:
        fang = it.get("fang", "")
        if ("？" in fang or fang == "方名待核") and it.get("attr") != "存疑":
            errors.append(f"{it.get('id')}: 方名未定（{fang}）但 attr={it.get('attr')}，应为「存疑」")

    # 5. 同篇同名方：真重复是错；互见条（专辑本注明「互见」「方见下篇」）合法
    same_pian = Counter((it.get("pian"), it.get("fang")) for it in items if it.get("fang") != "方名待核")
    for (pian, fang), n in same_pian.items():
        if n <= 1:
            continue
        group = [it for it in items if it.get("pian") == pian and it.get("fang") == fang]
        hujian = [it for it in group
                  if "互见" in (it.get("note") or "")
                  or any("互见" in (a or "") for a in it.get("alias") or [])]
        if not hujian:
            errors.append(f"同篇重名方: {pian} / {fang} 出现 {n} 次，且无「互见」标注")
        elif len(hujian) >= n:
            errors.append(f"同篇重名方: {pian} / {fang} 全部标为互见，至少须有一条正文")
        else:
            warns.append(f"同篇同名（含互见条）: {pian} / {fang} 共 {n} 条，其中互见 {len(hujian)} 条")

    # 6. 各篇方数（两系分开校）
    expect = dict(PIAN_EXPECT_WZ); expect.update(PIAN_EXPECT_LJ)
    got = Counter(it.get("pian") for it in items)
    for pian, want in expect.items():
        if got.get(pian, 0) != want:
            errors.append(f"篇「{pian}」应有 {want} 方，实有 {got.get(pian, 0)}")
    for pian in got:
        if pian not in expect:
            warns.append(f"未登记篇名: {pian}")

    # 7. 跨篇同名方（正常，但需知晓）
    cross = {k: v for k, v in Counter(it.get("fang") for it in items).items()
             if v > 1 and k != "方名待核"}

    # 8. 对外部坐标只引不改
    for it in items:
        for p in it.get("parallel") or []:
            if "project" not in p or "relation" not in p:
                errors.append(f"{it.get('id')}: parallel 缺 project/relation")
            if p.get("relation") in ("同源", "出自", "即"):
                errors.append(f"{it.get('id')}: parallel 用了禁用语「{p.get('relation')}」，只能是候选表述")

    # 报告
    print(f"文件: {path}")
    sysc = Counter(i.get("sys") for i in items)
    print(f"条数: {len(items)}  |  有见证: {sum(1 for i in items if i.get('witnesses'))}"
          f"  |  待补: {sum(1 for i in items if not i.get('witnesses'))}")
    print(f"按系: {dict(sysc)}")
    print(f"篇数: {len(got)}  |  跨篇同名: {cross or '无'}")
    if warns:
        print(f"\n提示 {len(warns)} 条：")
        for w in warns:
            print("  ~", w)
    if errors:
        print(f"\n错误 {len(errors)} 条：")
        for e in errors:
            print("  ✗", e)
        return 1
    print("\n结构检查通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "50_data/52_l1_assembly/tyb.json"))
