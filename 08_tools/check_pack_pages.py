#!/usr/bin/env python3
"""打包前自检：每个包内图文件的页脚数字是否等于文件名页码。

一条命令跑全部包，任一页不符即报错退出。
用法：python3 08_tools/check_pack_pages.py 30_dispatch/34_汤2
"""
import sys, os, re, subprocess, tempfile

def footer_digits(png):
    """裁底部 6% 区域，识别其中的阿拉伯数字串。"""
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as t:
        tmp = t.name
    subprocess.run(["magick", png, "-gravity", "South", "-crop", "100%x6%+0+0",
                    "+repage", "-resize", "300%", "-colorspace", "Gray", tmp], check=True)
    best = ""
    try:
        for psm in ("6", "7", "11"):
            r = subprocess.run(["tesseract", tmp, "stdout", "--psm", psm,
                                "-c", "tessedit_char_whitelist=0123456789"],
                               capture_output=True, text=True)
            got = re.sub(r"\D", "", r.stdout)
            if got:
                best = got if not best else best
                if got.isdigit() and len(got) <= 3:
                    return got
        return best
    finally:
        os.unlink(tmp)

def main(root):
    bad = []
    total = 0
    for d in sorted(os.listdir(root)):
        pdir = os.path.join(root, d, "图")
        if not os.path.isdir(pdir):
            continue
        for f in sorted(os.listdir(pdir)):
            m = re.match(r"印刷页(\d{3})\.png$", f)
            if not m:
                continue
            total += 1
            want = m.group(1).lstrip("0")   # 页脚印的是 49，不是 049
            got = footer_digits(os.path.join(pdir, f))
            if got != want:
                bad.append((d, f, want, got))
    print(f"检查 {total} 页")
    if bad:
        print(f"✗ {len(bad)} 页页脚不符：")
        for d, f, w, g in bad[:20]:
            print(f"  {d}/{f} 期望 {w} 实得 {g or '(空)'}")
        return 1
    print("✓ 全部页脚与文件名一致")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "30_dispatch/34_汤2"))
