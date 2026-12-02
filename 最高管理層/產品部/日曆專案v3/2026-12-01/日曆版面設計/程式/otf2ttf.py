# -*- coding: utf-8 -*-
"""把思源宋體／源流明體的 OTF（CFF 外框）轉成 TTF（TrueType 外框），放在 build/ttf/。

原因：Chrome 輸出 PDF 時，CFF 外框的中文字會被嵌成 Type3（Affinity 開啟後無法當文字編輯）；
TrueType 外框則會嵌成正常的 CID 字型，文字保持可編輯。字型名稱不變，授權同 OFL。
"""
from pathlib import Path
from fontTools.ttLib import TTFont, newTable
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / '字體'
DST = HERE / 'build' / 'ttf'
# 要轉換的字型（字體資料夾內的 OTF 檔名，不含副檔名）
FILES = ['NotoSerifTC-Regular', 'NotoSerifTC-Medium', 'NotoSerifTC-SemiBold', 'NotoSerifTC-Black',
         'GenRyuMin2TC-R', 'GenRyuMin2TC-M', 'GenRyuMin2TC-SB', 'GenRyuMin2TC-H']  # 後四個：老印刷版用源流明體


def convert(src, dst):
    font = TTFont(src)
    gs = font.getGlyphSet()
    glyf = newTable('glyf')
    glyf.glyphOrder = font.getGlyphOrder()
    glyf.glyphs = {}
    for name in glyf.glyphOrder:
        pen = TTGlyphPen(gs)
        gs[name].draw(Cu2QuPen(pen, 1.0, reverse_direction=True))
        glyf.glyphs[name] = pen.glyph()
    font['glyf'] = glyf
    font['loca'] = newTable('loca')
    del font['CFF ']
    if 'VORG' in font:
        del font['VORG']
    maxp = font['maxp']
    maxp.tableVersion = 0x00010000
    for a in ('maxZones', 'maxTwilightPoints', 'maxStorage', 'maxFunctionDefs', 'maxInstructionDefs',
              'maxStackElements', 'maxSizeOfInstructions', 'maxComponentElements'):
        setattr(maxp, a, 0)
    maxp.maxZones = 1
    font['head'].indexToLocFormat = 1
    font['head'].glyphDataFormat = 0
    font['post'].formatType = 3.0
    font.sfntVersion = '\x00\x01\x00\x00'
    font.save(dst)


def main():
    DST.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        dst = DST / f'{name}.ttf'
        if dst.exists():
            continue
        convert(SRC / f'{name}.otf', dst)
        print('ok', dst.name)


if __name__ == '__main__':
    main()
