"""lettering.py : 입장 화면 제목 '갤러리 머묾'의 글자 모양을 글꼴에서 뽑아 SVG 경로로 저장한다

글꼴 파일은 저장소에 넣지 않는다 -> 다시 만들 때는 내려받은 글꼴의 경로를 넘긴다.
    pip install fonttools
    python pipeline/title/lettering.py HSHwalgongGulim-Regular.otf 행복고흥M.ttf
결과: frontend/src/components/titleShapes.js
"""
import json
import sys
from pathlib import Path

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

OUTPUT = Path(__file__).resolve().parents[2] / 'frontend/src/components/titleShapes.js'


def contours(font_path, text):
    """글꼴과 글자를 받아 외곽선 조각들의 SVG 경로 목록을 돌려준다 (글자는 왼쪽부터 이어 놓는다)"""
    font = TTFont(font_path)
    glyphs, names = font.getGlyphSet(), font.getBestCmap()
    paths, x = [], 0
    for char in text:
        glyph = glyphs[names[ord(char)]]
        record = DecomposingRecordingPen(glyphs)
        glyph.draw(record)
        pen = None
        for operator, points in record.value:
            if operator == 'moveTo':
                svg = SVGPathPen(glyphs, ntos=lambda n: str(round(n)))
                pen = TransformPen(svg, (1, 0, 0, -1, x, 0))   # 글꼴은 위가 +y, SVG 는 아래가 +y
            getattr(pen, operator)(*points)
            if operator in ('closePath', 'endPath'):
                paths.append(svg.getCommands())
        x += glyph.width
    return paths


if __name__ == '__main__':
    gallery = ''.join(contours(sys.argv[1], '갤러리'))   # 한 덩어리로 보인다 -> 경로도 하나
    meomum = contours(sys.argv[2], '머묾')               # 획마다 드러낸다 -> 떨어진 조각별로 나눈다
    OUTPUT.write_text(
        '// titleShapes.js\n\n'
        '// 입장 화면 제목의 글자 모양 (pipeline/title/lettering.py 가 만든 파일이라 직접 고치지 않는다)\n'
        '// 갤러리: HS활공굴림 보통, 머묾: 행복고흥 M\n\n'
        f"export const GALLERY = '{gallery}'\n\n"
        f'export const MEOMUM = {json.dumps(meomum, indent=2)}\n'.replace('"', "'"),
        encoding='utf-8', newline='\n')
    print(f'[저장] {OUTPUT.name}: 갤러리 {len(gallery)}자, 머묾 조각 {len(meomum)}개')
