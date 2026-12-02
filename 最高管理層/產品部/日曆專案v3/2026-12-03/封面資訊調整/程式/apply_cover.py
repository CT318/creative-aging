# -*- coding: utf-8 -*-
"""把 CEO 定案的封面（12-03：I14）套進正式檔。
輸出（覆蓋）：2026-12-01/日曆版面設計/輸出/老印刷/全月預覽/00_封面.png、正式頁面/00_封面.pdf／.png、五頁總覽.png
之後再跑 2026-12-01/素材切割線/程式/build_final.py 重出印刷與切割檔。
注意：2026-12-01 的 build_month.py 若重跑會用舊封面覆蓋，跑完要再執行本檔。
"""
import shutil
import sys

import cover_variants as CV
from PIL import Image

KEY = 'I15'   # 12-03 CEO 最終：I14 拿掉細線、上方三項下移 2 mm
B = CV.B
OUT = CV.SRC.parent / '輸出' / '老印刷' / '全月預覽'
FORMAL = OUT / '正式頁面'


def main():
    tmp = B.BUILD / 'cover_formal_tmp'; tmp.mkdir(exist_ok=True)
    html = CV.VARIANTS[KEY]
    B.render(dict(name='cover_formal'), out_dir=tmp, html_fn=lambda v: html)
    shutil.copyfile(tmp / 'cover_formal.pdf', FORMAL / '00_封面.pdf')
    shutil.copyfile(tmp / 'cover_formal_預覽.png', OUT / '00_封面.png')
    import fitz
    d = fitz.open(FORMAL / '00_封面.pdf'); d[0].get_pixmap(dpi=300).save(str(FORMAL / '00_封面.png')); d.close()
    shutil.rmtree(tmp, ignore_errors=True)
    files = ['00_封面.png', '01_第一週.png', '02_第二週.png', '03_第三週.png', '04_第四週.png']
    ims = [Image.open(OUT / f) for f in files]
    w, h = ims[0].size; sw, sh = w // 2, h // 2; gap = 30
    sheet = Image.new('RGB', (sw * 2 + gap * 3, sh * 3 + gap * 4), (215, 210, 200))
    pos = [(gap, gap)] + [(gap + (i % 2) * (sw + gap), gap + (1 + i // 2) * (sh + gap)) for i in range(4)]
    for im, p in zip(ims, pos):
        sheet.paste(im.resize((sw, sh), Image.LANCZOS), p)
    sheet.save(OUT / '五頁總覽.png', dpi=(150, 150))
    print('cover applied:', KEY)


if __name__ == '__main__':
    main()
