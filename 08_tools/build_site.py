#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""编译 90_out/index.html：汤液经对照读本。

数据来源（只读）：
  50_data/52_l1_assembly/10_已录方文.csv   方、组成、煎法、主治
  50_data/52_l1_assembly/25_方名索引.csv   方名/篇/页/药数
  50_data/52_l1_assembly/26_篇名表.csv     篇序与页界
  50_data/52_l1_assembly/24_异文表.csv     异文
  50_data/52_l1_assembly/22_对照_两系方名.csv
  50_data/52_l1_assembly/23_对照_两系方文.csv
  50_data/52_l1_assembly/28_对照_十二神方五书.csv
  50_data/52_l1_assembly/29_药名归一.csv
  50_data/51_notes/注疏_汤{6,7,8}汇总.csv  注疏

用法：python3 08_tools/build_site.py
输出：90_out/index.html（单文件，数据内嵌，无外部依赖）
"""
import csv, json, os, re, html
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L1 = os.path.join(ROOT, '50_data/52_l1_assembly')
L2 = os.path.join(ROOT, '50_data/51_notes')
OUT = os.path.join(ROOT, '90_out/index.html')


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def main():
    fang_rows = read_csv(os.path.join(L1, '10_已录方文.csv'))
    idx_rows = read_csv(os.path.join(L1, '25_方名索引.csv'))
    pian_rows = read_csv(os.path.join(L1, '26_篇名表.csv'))
    yiwen = read_csv(os.path.join(L1, '24_异文表.csv'))
    cmp_name = read_csv(os.path.join(L1, '22_对照_两系方名.csv'))
    cmp_text = read_csv(os.path.join(L1, '23_对照_两系方文.csv'))
    shen = read_csv(os.path.join(L1, '28_对照_十二神方五书.csv'))
    herbs = read_csv(os.path.join(L1, '29_药名归一.csv'))

    notes = []
    for n in ('6', '7', '8', '9'):
        for r in read_csv(os.path.join(L2, f'注疏_汤{n}汇总.csv')):
            notes.append({
                'page': r.get('印刷页', ''), 'type': r.get('类型', ''),
                'sec': r.get('篇／方', ''), 'text': r.get('原文', ''),
                'kw': r.get('关键词', ''), 'doubt': r.get('存疑', ''),
                'book': r.get('书', ''), 'pack': r.get('包号', ''),
            })

    # 注疏按「篇」归一：去括号注、去「候」字差异
    def norm_pian(x):
        x = re.sub(r'（[^）]*）|\([^)]*\)', '', x or '')
        x = x.replace('候', '')
        x = re.sub(r'^卷[一二三四五六七八九十]+[·．.]', '', x)   # 去卷前缀
        x = re.sub(r'[、，,．.·\s]', '', x)                      # 去标点
        return x.strip()

    for n in notes:
        n['pianKey'] = norm_pian(n['sec'].split('／')[0])

    # 方：以 10_已录方文 为骨架
    pian_order = {r['篇名']: i for i, r in enumerate(pian_rows)}
    pian_meta = {r['篇名']: r for r in pian_rows}
    idx_by_name = {}
    for r in idx_rows:
        idx_by_name.setdefault((r['方名'], r['篇']), r)

    fangs = []
    for r in fang_rows:
        fangs.append({
            'id': r['id'], 'sys': r['sys'], 'name': r['fang'], 'pian': r['pian'],
            'page': r['page'], 'zu': r['zu'], 'jian': r['jian'], 'zhu': r['zhu'],
            'bz': r['bz'], 'note': r['note'],
        })
    fangs.sort(key=lambda x: (pian_order.get(x['pian'], 999), x['page'], x['name']))

    # 篇 → 方
    pian_list = []
    seen = []
    for f in fangs:
        if f['pian'] not in seen:
            seen.append(f['pian'])
    for p in seen:
        fl = [f for f in fangs if f['pian'] == p]
        meta = pian_meta.get(p, {})
        pian_list.append({
            'name': p, 'key': norm_pian(p), 'sys': fl[0]['sys'], 'count': len(fl),
            'start': meta.get('起始页', ''), 'end': meta.get('终了页', ''),
        })

    data = {
        'fangs': fangs, 'pians': pian_list, 'notes': notes,
        'yiwen': [{'id': r['方id'], 'fang': r['方名'], 'page': r['印刷页'],
                   'no': r['校注号'], 'char': r['被校字'], 'a': r['甲本'], 'b': r['乙本'],
                   'how': r['底本处置'], 'text': r['原文校注'], 'doubt': r['存疑']}
                  for r in yiwen],
        'cmp_name': cmp_name, 'cmp_text': cmp_text, 'shen': shen, 'herbs': herbs,
    }

    tpl = open(os.path.join(ROOT, '08_tools/site_template.html'), encoding='utf-8').read()
    out = tpl.replace('/*__DATA__*/', json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(out)
    print(f'写出 {OUT}  {os.path.getsize(OUT)/1024:.0f} KB；方 {len(fangs)}、篇 {len(pian_list)}、注疏 {len(notes)}、异文 {len(yiwen)}')


if __name__ == '__main__':
    main()
