"""HB-EDU v3 2D drawings (A3, KS B ISO style title block) for the parts changed by the zoned layout (Issue #21).

New sheets are drawn here with matplotlib in true millimetres; the unchanged v2 part sheets are taken from
HB-EDU_v2_2D_DFM_drawings.pdf and stamped "v3 변경 없음". Output: HB-EDU_v3_2D_DFM_drawings.pdf

    python3 make_v3_drawings.py
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import patches as mp
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib import font_manager as fm

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'cad'))
import hbedu_v3_cad as V  # noqa: E402

for f in fm.findSystemFonts():
    if 'NotoSansCJK' in f and ('Regular' in f or 'Medium' in f or 'Bold' in f):
        fm.fontManager.addfont(f)
plt.rcParams['font.family'] = ['Noto Sans CJK KR', 'Noto Sans CJK JP', 'DejaVu Sans']
plt.rcParams['pdf.fonttype'] = 3      # Type 3 subsets embed the CJK glyphs in every viewer

W, H = 420.0, 297.0
LW_V, LW_T, LW_H = 0.7, 0.25, 0.35          # visible, thin (dims), hidden/centre (pt)
DATE = '2026-12-02'
TOTAL = 19


class Sheet:
    def __init__(self, no, title, sub, mat, finish, scale, qty, sheet_i):
        self.fig = plt.figure(figsize=(W / 25.4, H / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1]); ax = self.ax
        ax.set_xlim(0, W); ax.set_ylim(0, H); ax.set_aspect('equal'); ax.axis('off')
        self.no, self.title = no, title
        # frame with zone marks
        ax.add_patch(mp.Rectangle((5, 5), W - 10, H - 10, fill=False, lw=0.35))
        ax.add_patch(mp.Rectangle((10, 10), W - 20, H - 20, fill=False, lw=0.9))
        for i in range(8):
            x = 10 + (W - 20) * (i + .5) / 8
            for y in (7.5, H - 7.5): ax.text(x, y, str(i + 1), ha='center', va='center', fontsize=5)
        for j, c in enumerate('ABCDEF'):
            y = H - 10 - (H - 20) * (j + .5) / 6
            for x in (7.5, W - 7.5): ax.text(x, y, c, ha='center', va='center', fontsize=5)
        # title block 180 x 52 bottom-right
        x0, y0, bw = W - 10 - 180, 10, 180
        ax.add_patch(mp.Rectangle((x0, y0), bw, 52, fill=False, lw=0.9))
        ax.plot([x0, x0 + bw], [y0 + 34, y0 + 34], lw=.5, c='k'); ax.plot([x0 + 120, x0 + 120], [y0, y0 + 52], lw=.5, c='k')
        ax.text(x0 + 3, y0 + 46, title, fontsize=10.5, weight='bold', va='center')
        ax.text(x0 + 3, y0 + 39, sub, fontsize=5.8, va='center', color='#333')
        ax.text(x0 + 150, y0 + 46, no, fontsize=10.5, weight='bold', ha='center', va='center')
        ax.text(x0 + 150, y0 + 39, f'시트 {sheet_i} / {TOTAL}   개정 B', fontsize=5.8, ha='center', va='center')
        rows = [('프로젝트', 'HB-EDU v3 교육용 하이브리드 본더 (구역 분리)', '투상법', '3각법'),
                ('재질', mat, '척도', scale), ('표면처리', finish, '수량', str(qty)),
                ('일반공차', 'KS B ISO 2768-mK', '단위', 'mm'), ('설계', '[팀명]', '날짜', DATE)]
        for k, (a, b, c, d) in enumerate(rows):
            y = y0 + 34 - (k + 1) * 6.8
            ax.plot([x0, x0 + bw], [y, y], lw=.3, c='k')
            ax.plot([x0 + 22, x0 + 22], [y, y + 6.8], lw=.3, c='k'); ax.plot([x0 + 142, x0 + 142], [y, y + 6.8], lw=.3, c='k')
            ax.text(x0 + 11, y + 3.4, a, fontsize=5.2, ha='center', va='center')
            ax.text(x0 + 24, y + 3.4, b, fontsize=5.2, va='center')
            ax.text(x0 + 131, y + 3.4, c, fontsize=5.2, ha='center', va='center')
            ax.text(x0 + 161, y + 3.4, d, fontsize=5.2, ha='center', va='center')
        # third-angle symbol
        sx, sy = x0 - 40, 14
        ax.add_patch(mp.Polygon([(sx, sy + 3), (sx + 12, sy), (sx + 12, sy + 12), (sx, sy + 9)], closed=True, fill=False, lw=.4))
        ax.add_patch(mp.Circle((sx + 24, sy + 6), 6, fill=False, lw=.4)); ax.add_patch(mp.Circle((sx + 24, sy + 6), 3, fill=False, lw=.4))

    # ---------------------------------------------------------------- primitives (sheet mm)
    def rect(self, x, y, w, h, lw=LW_V, ls='-', fc='none', hatch=None, ec='k'):
        self.ax.add_patch(mp.Rectangle((x, y), w, h, fill=fc != 'none', fc=fc, ec=ec, lw=lw, ls=ls, hatch=hatch))

    def circ(self, x, y, r, lw=LW_V, ls='-', cross=False):
        self.ax.add_patch(mp.Circle((x, y), r, fill=False, lw=lw, ls=ls))
        if cross:
            e = r + 1.5
            self.ax.plot([x - e, x + e], [y, y], lw=LW_T, c='k', ls=(0, (6, 1.5, 1, 1.5)))
            self.ax.plot([x, x], [y - e, y + e], lw=LW_T, c='k', ls=(0, (6, 1.5, 1, 1.5)))

    def line(self, xs, ys, lw=LW_V, ls='-', c='k'):
        self.ax.plot(xs, ys, lw=lw, ls=ls, c=c)

    def centre(self, xs, ys):
        self.ax.plot(xs, ys, lw=LW_T, c='k', ls=(0, (8, 1.5, 1.5, 1.5)))

    def text(self, x, y, s, size=6, **kw):
        self.ax.text(x, y, s, fontsize=size, **kw)

    def label(self, x, y, s):
        self.ax.text(x, y, s, fontsize=7.5, weight='bold', ha='center', va='top')

    def dim(self, p1, p2, off, txt, horiz=True, size=5.6):
        """Linear dimension between p1 and p2 (sheet mm), dimension line offset by `off`."""
        (x1, y1), (x2, y2) = p1, p2
        ax = self.ax
        if horiz:
            yd = (y1 if off > 0 else y1) + off if abs(y1 - y2) < 1e-6 else max(y1, y2) + off if off > 0 else min(y1, y2) + off
            for x, y in ((x1, y1), (x2, y2)):
                ax.plot([x, x], [y + (1 if off > 0 else -1), yd + (1.5 if off > 0 else -1.5)], lw=LW_T, c='k')
            ax.annotate('', (x1, yd), (x2, yd), arrowprops=dict(arrowstyle='<|-|>', lw=LW_T, mutation_scale=4, shrinkA=0, shrinkB=0, color='k'))
            ax.text((x1 + x2) / 2, yd + .8, txt, fontsize=size, ha='center', va='bottom')
        else:
            xd = (max(x1, x2) + off) if off > 0 else (min(x1, x2) + off)
            for x, y in ((x1, y1), (x2, y2)):
                ax.plot([x + (1 if off > 0 else -1), xd + (1.5 if off > 0 else -1.5)], [y, y], lw=LW_T, c='k')
            ax.annotate('', (xd, y1), (xd, y2), arrowprops=dict(arrowstyle='<|-|>', lw=LW_T, mutation_scale=4, shrinkA=0, shrinkB=0, color='k'))
            ax.text(xd - .8 if off < 0 else xd + .8, (y1 + y2) / 2, txt, fontsize=size, rotation=90, ha='right' if off < 0 else 'left', va='center')

    def leader(self, p, q, txt, size=5.6):
        self.ax.annotate(txt, p, q, fontsize=size, arrowprops=dict(arrowstyle='-|>', lw=LW_T, mutation_scale=4, color='k'),
                         ha='left', va='center')

    def gdt(self, x, y, sym, tol, datum=None):
        cells = [sym, tol] + ([datum] if datum else [])
        ws = [6, 10, 6][:len(cells)]; cx = x
        for c, w in zip(cells, ws):
            self.rect(cx, y, w, 5, lw=LW_T); self.text(cx + w / 2, y + 2.5, c, 5.5, ha='center', va='center'); cx += w

    def datum(self, x, y, name, down=True):
        self.ax.add_patch(mp.Polygon([(x - 1.6, y), (x + 1.6, y), (x, y + (-2.4 if down else 2.4))], closed=True, fc='k', ec='k', lw=.2))
        yy = y + (-2.4 if down else 2.4)
        self.line([x, x], [yy, yy + (-5 if down else 5)], LW_T)
        by = yy + (-10 if down else 5)
        self.rect(x - 2.5, by, 5, 5, lw=LW_T); self.text(x, by + 2.5, name, 5.5, ha='center', va='center')

    def notes(self, items, x=240, y=110):
        self.text(x, y, '주기(NOTES)', 7, weight='bold', va='top')
        for i, s in enumerate(items):
            self.text(x, y - 6 - i * 4.4, f'{i + 1}. {s}', 5.4, va='top')

    def table(self, x, y, cols, widths, rows, size=5.2, rh=4.6):
        tw = sum(widths)
        for r, row in enumerate([cols] + rows):
            yy = y - (r + 1) * rh
            self.rect(x, yy, tw, rh, lw=LW_T, fc='#eeeeee' if r == 0 else 'none')
            cx = x
            for c, w in zip(row, widths):
                self.text(cx + 1.2, yy + rh / 2, str(c), size, va='center', weight='bold' if r == 0 else 'normal'); cx += w
            cx = x
            for w in widths[:-1]:
                cx += w; self.line([cx, cx], [yy, yy + rh], LW_T)

    def save(self, pdf):
        pdf.savefig(self.fig); plt.close(self.fig)


def part(name):
    for a, n, k, p, m, g in V.PARTS:
        if n == name:
            return k, p, m
    raise KeyError(name)


def box_xy(name):
    k, p, m = part(name); c, s = p['center'], p['size']
    return c[0] - s[0] / 2, c[1] - s[1] / 2, s[0], s[1], c[2] - s[2] / 2, s[2]


# ================================================================ sheets
def sheet_ga(pdf, i):
    S = Sheet('HB3-000', '전체 조립도 (v3, 구역 분리)', 'General arrangement - zoned layout, lot-qualification bench',
              '—', '—', '1:8', 1, i)
    sc = 1 / 8.0
    # plan view origin
    ox, oy = 100, 212
    T = lambda x, y: (ox + x * sc, oy + y * sc)
    zones = [('정밀 구역 (후면)', -360, -80, 720, 340, '#e8f1ff'), ('공정 구역 (전면)', -360, -260, 720, 180, '#fff3e6')]
    for nm, x, y, w, h, fc in zones:
        a = T(x, y); S.rect(*a, w * sc, h * sc, lw=0, fc=fc)
        S.text(a[0] + 1.5, a[1] + h * sc - 2, nm, 5.2, va='top', color='#555')
    for a, n, k, p, m, g in V.PARTS:
        if g in ('witness',) or n.startswith(('Isolator', 'Profile_Top', 'Profile_Bottom', 'HEPA', 'FFU', 'Ionizer', 'PC_Panel_Back', 'Signal')):
            continue
        if n in ('Granite_Base_900x540x50',):
            x0, y0, w, h, *_ = box_xy(n); S.rect(*T(x0, y0), w * sc, h * sc, lw=.9); continue
        if k == 'box':
            x0, y0, w, h, z0, d = box_xy(n)
            if abs(p['R'][0, 0] - 1) > 1e-6:
                continue
            S.rect(*T(x0, y0), w * sc, h * sc, lw=.35 if z0 < 120 else .25, ls='-' if g not in ('gantry', 'carriage', 'head', 'gripper') else (0, (3, 1.5)))
        elif k in ('cyl', 'tube') and abs(p['axis'][2]) > .9:
            S.circ(*T(p['base'][0], p['base'][1]), (p['ro'] if k == 'tube' else p['r']) * sc, lw=.35)
    S.label(ox, oy + 345 * sc + 12, '평면도 (덮개·FFU 생략, 갠트리는 원점 위치 점선)')
    S.dim(T(-450, 270), T(450, 270), 6, '900')
    S.dim(T(450, -270), T(450, 270), 8, '540', horiz=False)
    balloons = [(1, 'particle', '다크필드 (건식)'), (2, 'plasma', '플라즈마 후드 (접지·배기)'), (3, 'rinse', '습식 모듈 (밀폐·배수)'),
                (4, 'stage', '정렬 스테이지'), (5, 'anneal', '어닐 챔버 + 열차폐벽'), (6, 'outbox', '위트니스 반출함 + 해치'),
                (7, 'tray', '다이 트레이 / 위트니스 슬롯')]
    for b, st, nm in balloons:
        x, y, _ = V.STATIONS[st]; px, py = T(x, y)
        bx, by = px + (12 if b in (4, 5) else -8), py + (16 if b in (4, 5) else -16 if b != 7 else 14)
        S.line([px, bx], [py, by], LW_T); S.ax.add_patch(mp.Circle((bx, by), 2.6, fc='white', ec='k', lw=.4)); S.text(bx, by, str(b), 5.5, ha='center', va='center')
    gx, gy = T(*V.GONIO_BENCH); S.ax.add_patch(mp.Circle((gx, gy - 5), 2.6, fc='white', ec='k', lw=.4)); S.text(gx, gy - 5, '8', 5.5, ha='center', va='center')
    S.line([gx, gx], [gy - 2.4, gy], LW_T)
    for nm, b in (('Plasma_Generator_Cabinet', 9), ('Plasma_Gas_Panel_MFC', 10), ('Exhaust_Blower', 11), ('DI_N2_Utility_Box', 12)):
        x0, y0, w, h, *_ = box_xy(nm); S.rect(*T(x0, y0), w * sc, h * sc, lw=.35, ls=(0, (2, 1)))
        cx, cy = T(x0 + w / 2, y0 + h / 2); S.ax.add_patch(mp.Circle((cx, cy), 2.6, fc='white', ec='k', lw=.4)); S.text(cx, cy, str(b), 5.5, ha='center', va='center')
    x0, y0, w, h, *_ = box_xy('Bench_Goniometer_Base'); S.rect(*T(x0, y0), w * sc, h * sc, lw=.35, ls=(0, (2, 1)))
    # front view (y projection) below
    fx, fz = 100, 58
    F = lambda x, z: (fx + x * sc, fz + z * sc)
    for a, n, k, p, m, g in V.PARTS:
        if g == 'witness' or n.startswith(('Isolator',)):
            continue
        if k == 'box' and abs(p['R'][0, 0] - 1) < 1e-6:
            x0, y0, w, h, z0, d = box_xy(n)
            if n.startswith(('PC_', 'Door', 'Witness_Hatch', 'Ionizer')):
                continue
            S.rect(*F(x0, z0), w * sc, d * sc, lw=.3 if n != 'Granite_Base_900x540x50' else .8)
        elif k == 'cyl' and abs(p['axis'][2]) > .9:
            b, h, r = p['base'], p['h'], p['r']; S.rect(*F(b[0] - r, b[2]), 2 * r * sc, h * sc, lw=.3)
    S.label(fx, fz + 600 * sc + 20, '정면도 (전면 도어·패널 생략)')
    S.dim(F(-400, 340), F(400, 340), 34, '빔 스팬 800 (기둥 중심)')
    S.dim(F(-450, -130), F(-450, 340 + 45), -10, '515', horiz=False)
    rows = [['1', '다크필드 파티클 검사', 'HB2-*', '변경 없음'], ['2', '플라즈마 노즐 + 접지 후드 140×110×86', 'HB3-310', '신규'],
            ['3', '습식 모듈 150×120×100 (PP)', 'HB3-320', '신규'], ['4', '정렬 스테이지·IR', 'HB2-*', '변경 없음'],
            ['5', '어닐 챔버·열차폐벽·수냉 재킷', 'HB3-810', '이동·신규'], ['6', '위트니스 반출함·도어 해치', 'HB3-330', '신규'],
            ['7', '다이 트레이 홀더', 'HB2-901', '위치 변경'], ['8', '탁상 접촉각 측정기 (장비 밖)', 'HB3-1000', '신규'],
            ['9', '플라즈마 전원 캐비닛 (장비 밖)', '구매품', '이동'], ['10', '가스 패널·MFC (장비 밖)', '구매품', '신규'],
            ['11', '배기 블로어 (장비 밖)', '구매품', '신규'], ['12', 'DI·N₂ 유틸리티 박스 (장비 밖)', '구매품', '신규'],
            ['—', '그라나이트 베이스 900×540×50', 'HB3-101', '확대'], ['—', '갠트리 기둥 / 빔 840×80×90', 'HB3-401/402', '변경'],
            ['—', '구역 칸막이 PC t6', 'HB3-130', '신규']]
    S.table(250, 282, ['번호', '품명', '도면', 'v3 변경'], [10, 82, 22, 18], rows)
    S.notes(['v3 구역 분리: y < -80 공정 구역(건식 → 플라즈마 → 습식), y > -80 정밀 구역(정렬·IR·어닐).',
             '물·플라즈마·열원은 서로 다른 칸에 두고, 플라즈마 전원·가스·배기·DI/N₂는 장비 밖에 둔다.',
             '접촉각은 파괴 측정이므로 제품 다이에서 재지 않는다. 로트 시작 때 위트니스 쿠폰을',
             '   같은 공정으로 처리해 반출함에 내리고, 탁상 측정기에서 재어 HMI에 입력한다 (≤ 10°).',
             '모든 이동 경로 충돌 검사 0쌍 (hardware/cad/hbedu_collision_check.py).'], x=250, y=96)
    S.save(pdf)


def sheet_base(pdf, i):
    S = Sheet('HB3-101', '그라나이트 베이스 (v3)', 'Granite base 900 × 540 × 50, through-holes for ducts and drain',
              '흑색 화강암 (Zimbabwe black)', '래핑 상면', '1:5', 1, i)
    sc = 1 / 5; ox, oy = 40, 160
    T = lambda x, y: (ox + (x + 450) * sc, oy + (y + 270) * sc)
    S.rect(*T(-450, -270), 900 * sc, 540 * sc)
    for x in (-400, 400):
        for y in (-230, 230):
            S.circ(*T(x, y), 2.5, lw=.35, cross=True)
        for y in range(-225, 226, 50):
            S.circ(*T(x, y), .7, lw=.3)
    holes = [('Plasma_Exhaust_Duct', 'Ø30 관통 (플라즈마 배기)'), ('Plasma_Gas_Line', 'Ø8 관통 (가스 라인)'),
             ('Wet_Drain', 'Ø22 관통 (습식 배수)'), ('Wet_Exhaust_Duct', 'Ø26 관통 (습식 배기)')]
    for k, (n, t) in enumerate(holes):
        _, p, _ = part(n); x, y = p['base'][:2]; r = p['r'] + 1
        S.circ(*T(x, y), r * sc, lw=.45, cross=True)
        S.leader(T(x, y), (ox + 192, oy + 96 - k * 8), t)
    for x in (-69, 69):
        S.rect(*T(x - 5, -42), 10 * sc, 224 * sc, lw=.25, ls=(0, (3, 1.5)))
    S.label(ox + 90, oy + 118, '평면도')
    S.dim(T(-450, 270), T(450, 270), 5, '900')
    S.dim(T(-450, -270), T(-450, 270), -6, '540', horiz=False)
    S.dim(T(-400, -270), T(400, -270), -6, '800 (Y 가이드 중심)')
    S.dim(T(400, -230), T(400, 230), 14, '460 (아이솔레이터)', horiz=False)
    # front
    fy = 120
    S.rect(ox, fy, 900 * sc, 50 * sc, hatch=None)
    S.dim((ox + 180, fy), (ox + 180, fy + 10), 8, '50', horiz=False)
    S.label(ox + 90, fy - 3, '정면도')
    S.gdt(ox + 120, fy + 14, '⏥', '0.005/100')
    S.datum(ox + 40, fy, 'A')
    S.notes(['재질 흑색 화강암, 상면 래핑 평면도 0.005 / 100 mm (A).',
             'Y 가이드 x = ±400, M6 인서트 10개 × 2열 피치 50 (에폭시 접착 부싱).',
             '관통 구멍 4개: 플라즈마 배기 Ø30, 가스 Ø8, 습식 배수 Ø22, 습식 배기 Ø26 — 수냉 코어 드릴.',
             '[DFM] 관통 구멍은 모두 공정 구역(y < -80) 안에 모아 정밀 구역 상면을 끊지 않는다.',
             '[DFM] v2 600 × 500에서 900 × 540으로 확대: 판재 표준 규격 1000 × 600에서 가공.',
             '아이솔레이터 4개 (±400, ±230), 하중 분배 확인: 총 질량 약 115 kg.'], x=240, y=118)
    S.save(pdf)


def sheet_pillar(pdf, i):
    S = Sheet('HB3-401', '갠트리 기둥 (v3)', 'Gantry pillar 40 × 60 × 273, side pocket 225 × 10',
              'Al 6061-T6', '흑색 아노다이징', '1:2', 2, i)
    sc = .5; ox, oy = 60, 70
    S.rect(ox, oy, 40 * sc, 273 * sc); S.rect(ox + 5 * sc, oy + 24 * sc, 30 * sc, 225 * sc, lw=LW_H, ls=(0, (3, 1.5)))
    S.dim((ox, oy + 273 * sc), (ox + 40 * sc, oy + 273 * sc), 6, '40')
    S.dim((ox, oy), (ox, oy + 273 * sc), -6, '273', horiz=False)
    S.label(ox + 10, oy - 4, 'A 정면도 (포켓 점선)')
    sx = 150
    S.rect(sx, oy, 60 * sc, 273 * sc)
    for y in (12, 261):
        for x in (15, 45):
            S.circ(sx + x * sc, oy + y * sc, 2.75 * sc, lw=.35, cross=True)
    S.dim((sx, oy + 273 * sc), (sx + 60 * sc, oy + 273 * sc), 6, '60')
    S.leader((sx + 15 * sc, oy + 261 * sc), (sx + 45, oy + 150), '4× M5 탭 깊이 12 (상·하면)')
    S.label(sx + 15, oy - 4, 'B 측면도')
    S.gdt(sx + 40, oy + 110, '⊥', '0.02', 'A'); S.datum(sx + 15, oy, 'A')
    S.notes(['v2 288에서 273으로 15 mm 단축 — 빔 높이 60 → 90에 맞춰 상면 높이 z 295 유지.',
             '측면 포켓 225 × 30 × 10 (v2 240): 질량 감소, 굽힘 강성 저하 3 % 미만.',
             '흔들림 고유진동수 161 Hz (요구 > 150 Hz), 정정 시간 0.20 s (calc_results.json).',
             '상·하면 A에 대한 직각도 0.02.'], x=240, y=150)
    S.save(pdf)


def sheet_beam(pdf, i):
    S = Sheet('HB3-402', '갠트리 빔 (v3)', 'Gantry beam 840 × 80 × 90, 6 rear pockets 105 × 70 × 40',
              'Al 6061-T6', '흑색 아노다이징', '1:4', 1, i)
    sc = .25; ox = 40
    oy = 215
    S.rect(ox, oy, 840 * sc, 80 * sc)
    for x in (12, 32, 808, 828):
        for y in (20, 60):
            S.circ(ox + x * sc, oy + y * sc, 3.3 * sc, lw=.35, cross=True)
    S.dim((ox, oy + 80 * sc), (ox + 840 * sc, oy + 80 * sc), 6, '840')
    S.dim((ox + 840 * sc, oy), (ox + 840 * sc, oy + 80 * sc), 6, '80', horiz=False)
    S.leader((ox + 828 * sc, oy + 60 * sc), (ox + 150, oy + 36), '8× Ø6.6 관통, CB Ø11 깊이 6.5 (기둥)')
    S.label(ox + 105, oy - 3, '평면도')
    fy = 150
    S.rect(ox, fy, 840 * sc, 90 * sc)
    for k in range(19):
        S.circ(ox + (60 + k * 40) * sc, fy + 66 * sc, .6, lw=.3)
    for k in range(18):
        S.circ(ox + (75 + k * 40) * sc, fy + 30 * sc, .6, lw=.3)
    S.dim((ox + 60 * sc, fy + 66 * sc), (ox + 780 * sc, fy + 66 * sc), 12, '18 × 40 = 720 (19× M4 깊이 8, X 가이드)')
    S.dim((ox + 75 * sc, fy + 30 * sc), (ox + 755 * sc, fy + 30 * sc), -14, '17 × 40 = 680 (18× M4 깊이 8, 리니어 모터)')
    S.dim((ox + 840 * sc, fy), (ox + 840 * sc, fy + 90 * sc), 6, '90', horiz=False)
    S.datum(ox + 100, fy, 'E')
    S.gdt(ox + 60, fy + 34, '⏥', '0.02'); S.gdt(ox + 120, fy + 34, '⊥', '0.02', 'E')
    S.label(ox + 105, fy - 18, '정면도 (전면 D)')
    by = 85
    S.rect(ox, by, 840 * sc, 90 * sc)
    for k in range(6):
        x = 52.5 + k * 125
        S.ax.add_patch(mp.FancyBboxPatch((ox + x * sc, by + 10 * sc), 105 * sc, 70 * sc, boxstyle='round,pad=0,rounding_size=1.5', fill=False, lw=LW_V))
    S.dim((ox + 52.5 * sc, by + 80 * sc), (ox + 157.5 * sc, by + 80 * sc), 6, '105')
    S.dim((ox + 157.5 * sc, by + 80 * sc), (ox + 177.5 * sc, by + 80 * sc), 6, '20')
    S.dim((ox + 840 * sc, by + 10 * sc), (ox + 840 * sc, by + 80 * sc), 6, '70', horiz=False)
    S.leader((ox + 740 * sc, by + 30 * sc), (ox + 150, by - 6), '6× 포켓 깊이 40, R6')
    S.label(ox + 105, by - 3, '배면도 (포켓)')
    S.notes(['스팬 524 → 800 mm로 늘어 단면을 50 × 60에서 80 × 90으로 키움 (Issue #21).',
             '정적 처짐 3.6 µm (요구 < 5 µm), 수직 / 수평 고유진동수 287 / 191 Hz (요구 > 150 Hz).',
             '정면(D) X 가이드 장착면 평면도 0.02, 하면 E에 대한 직각도 0.02.',
             '[DFM] 배면 포켓 6개 105 × 70 깊이 40, 리브 20, 모서리 R6 — 질량 11.6 kg.',
             '[DFM] 길이 840은 Al 평판 1000 규격에서 양끝 정삭 → 한 번 셋업.',
             'Y 리니어 모터 피크 추력 10.8 N/축 (선정 모터 피크 정격 이내, calc_results.json).'], x=262, y=140)
    S.save(pdf)


def sheet_partition(pdf, i):
    S = Sheet('HB3-130', '구역 칸막이', 'Bay partition 720 × 105 × 6, process bay / precision bay',
              'PC (대전방지, ESD)', '—', '1:4', 1, i)
    sc = .25; ox, oy = 50, 170
    S.rect(ox, oy, 720 * sc, 105 * sc)
    for x in (20, 360, 700):
        S.circ(ox + x * sc, oy + 8 * sc, 4.5 * sc, lw=.35, cross=True)
    gate_x = [(-30, 'plasma'), (150, 'rinse')]
    S.dim((ox, oy + 105 * sc), (ox + 720 * sc, oy + 105 * sc), 6, '720')
    S.dim((ox + 720 * sc, oy), (ox + 720 * sc, oy + 105 * sc), 6, '105', horiz=False)
    S.leader((ox + 360 * sc, oy + 8 * sc), (ox + 120, oy - 10), '3× Ø9 장공 10 (L 브래킷, 베이스 인서트)')
    S.label(ox + 90, oy - 18, '정면도 (전면에서 봄)')
    S.rect(ox, oy - 60, 720 * sc, 6 * sc * 2)
    S.label(ox + 90, oy - 64, '평면도 (두께 6, 2배 확대 표시)')
    S.notes(['칸막이 상단 z 105는 헤드의 이송 높이(z ≥ 120) 아래 — 헤드는 칸막이 위로만 넘어간다.',
             'FFU 하강 기류를 공정 구역과 정밀 구역으로 나눠, 습식·플라즈마 쪽 미스트와 오존이',
             '   정렬 스테이지로 넘어가지 않게 한다. 공정 구역은 바닥 배기로 음압 유지.',
             '재질 대전방지 PC t6, 표면저항 10⁶–10⁹ Ω.',
             '충돌 검사: 이송 경로 전부 칸막이와 간섭 0.'], x=240, y=118)
    S.save(pdf)


def sheet_hood(pdf, i):
    S = Sheet('HB3-310', '플라즈마 후드', 'Grounded plasma hood 140 × 110 × 86, top opening 100 × 56, exhaust Ø28',
              'Al 5052 판금 t4', '무처리 (접지 연속성)', '1:1', 1, i)
    sc = 1.0; ox, oy = 40, 120
    S.rect(ox, oy, 140, 110)
    S.rect(ox + 20, oy + 27, 100, 56, lw=LW_V)
    S.circ(ox + 70, oy + 55, 15, lw=LW_H, ls=(0, (3, 1.5)))
    S.circ(ox + 110, oy + 85, 14, lw=LW_H, ls=(0, (3, 1.5)))
    S.dim((ox, oy + 110), (ox + 140, oy + 110), 6, '140')
    S.dim((ox + 140, oy), (ox + 140, oy + 110), 6, '110', horiz=False)
    S.dim((ox + 20, oy + 27), (ox + 120, oy + 27), -8, '100 (개구)')
    S.dim((ox + 20, oy + 27), (ox + 20, oy + 83), -6, '56', horiz=False)
    S.leader((ox + 110, oy + 85), (ox + 150, oy + 100), 'Ø28 배기 덕트 (베이스 관통, 점선)')
    S.leader((ox + 70, oy + 55), (ox + 150, oy + 70), '노즐 Ø30 (HB2-*), 갭 4')
    S.label(ox + 70, oy - 3, '평면도')
    fx, fy = 220, 175
    S.rect(fx, fy, 140, 86 * .7, lw=LW_V)
    S.rect(fx + 20, fy + 86 * .7 - 3, 100, 3, fc='white', ec='white', lw=0)
    S.line([fx + 20, fx + 20], [fy + 86 * .7 - 3, fy + 86 * .7], LW_V); S.line([fx + 120, fx + 120], [fy + 86 * .7 - 3, fy + 86 * .7], LW_V)
    S.dim((fx + 140, fy), (fx + 140, fy + 86 * .7), 6, '86', horiz=False)
    S.text(fx + 70, fy + 20, '접지 러그 M5 (PE, 4 mm² 이하 아님)', 5.4, ha='center')
    S.label(fx + 70, fy - 3, '정면도 (0.7 축소)')
    S.notes(['플라즈마 노즐은 후드 안에만 두고, 헤드는 개구 100 × 56을 통해 다이만 넣는다 (z 66).',
             '후드 전체를 PE에 연속 접지 — 대기압 플라즈마의 RF 누설·정전기를 가둔다.',
             '배기 Ø28 → 장비 밖 블로어, 면속도 ≥ 0.5 m/s로 오존·NOx 포집. 배기 차압 스위치 → 인터록.',
             '재질 Al 5052 t4 판금 + 리벳, 개구 립 4면 굽힘. 내부 모서리 실링.',
             '플라즈마 전원·가스 패널은 장비 밖 (HB3-000 9·10번).'], x=240, y=118)
    S.save(pdf)


def sheet_wet(pdf, i):
    S = Sheet('HB3-320', '습식 모듈', 'Closed wet module 150 × 120 × 100: DI rinse cup, N₂ knife, drain Ø20, exhaust Ø24',
              'PP (폴리프로필렌) t4 용접', '—', '1:1', 1, i)
    ox, oy = 40, 120
    S.rect(ox, oy, 150, 120)
    S.rect(ox + 40, oy + 25, 70, 70)
    S.circ(ox + 75, oy + 60, 36, lw=LW_H, ls=(0, (3, 1.5))); S.circ(ox + 75, oy + 60, 33, lw=LW_H, ls=(0, (3, 1.5)))
    S.rect(ox + 50, oy + 79, 50, 6, lw=LW_H, ls=(0, (3, 1.5)))
    S.circ(ox + 75, oy + 30, 10, lw=LW_H, ls=(0, (3, 1.5))); S.circ(ox + 125, oy + 95, 12, lw=LW_H, ls=(0, (3, 1.5)))
    S.dim((ox, oy + 120), (ox + 150, oy + 120), 6, '150')
    S.dim((ox + 150, oy), (ox + 150, oy + 120), 6, '120', horiz=False)
    S.dim((ox + 40, oy + 25), (ox + 110, oy + 25), -8, '70 (개구)')
    S.dim((ox + 40, oy + 25), (ox + 40, oy + 95), -6, '70', horiz=False)
    S.leader((ox + 75, oy + 30), (ox + 160, oy + 20), 'Ø20 배수 → 장비 밖 회수 탱크')
    S.leader((ox + 125, oy + 95), (ox + 160, oy + 108), 'Ø24 배기 (미스트)')
    S.leader((ox + 75, oy + 82), (ox + 160, oy + 80), 'N₂ 에어나이프 50 × 6')
    S.label(ox + 75, oy - 3, '평면도 (린스 컵·나이프 점선)')
    fx, fy = 250, 175
    S.rect(fx, fy, 150 * .7, 100 * .7)
    S.dim((fx + 150 * .7, fy), (fx + 150 * .7, fy + 70), 6, '100', horiz=False)
    S.label(fx + 52, fy - 3, '정면도 (0.7 축소)')
    S.notes(['물은 이 상자 안에서만 쓴다: 헤드는 상면 개구 70 × 70으로 다이만 내려 DI 린스(z 58).',
             '바닥 경사 2°, 배수 Ø20 → 장비 밖 회수 탱크. 누수 센서 → HMI 경고·DI 밸브 차단.',
             '배기 Ø24로 미스트를 빼 공정 구역 음압 유지 — 정밀 구역으로 습기 유입 방지.',
             '재질 PP t4 용접 (DI·IPA 내성). 금속 부품 없음.',
             'DI·N₂ 공급은 장비 밖 유틸리티 박스 (HB3-000 12번).'], x=240, y=118)
    S.save(pdf)


def sheet_thermal(pdf, i):
    S = Sheet('HB3-810', '열차폐벽 · 수냉 재킷', 'Thermal shield wall 8 × 150 × 100, water jackets 6 × 120 × 36 (×2)',
              '벽: Al 6061 + 세라믹 단열 t3 / 재킷: Cu', '아노다이징 / 니켈 도금', '1:1', 1, i)
    ox, oy = 40, 130
    S.rect(ox, oy, 150, 100 * .9)
    S.rect(ox + 6, oy + 6, 138, 100 * .9 - 12, lw=LW_H, ls=(0, (3, 1.5)))
    S.dim((ox, oy + 90), (ox + 150, oy + 90), 6, '150')
    S.dim((ox + 150, oy), (ox + 150, oy + 90), 6, '100', horiz=False)
    S.label(ox + 75, oy - 3, '열차폐벽 측면도 (x = 140, 0.9 축소)')
    jx, jy = 230, 170
    S.rect(jx, jy, 120, 36)
    S.line([jx + 8, jx + 112, jx + 112, jx + 8, jx + 8, jx + 112], [jy + 8, jy + 8, jy + 18, jy + 18, jy + 28, jy + 28], LW_H, ls=(0, (3, 1.5)))
    S.circ(jx + 8, jy + 8, 2.5, lw=.35); S.circ(jx + 112, jy + 28, 2.5, lw=.35)
    S.dim((jx, jy + 36), (jx + 120, jy + 36), 6, '120')
    S.dim((jx + 120, jy), (jx + 120, jy + 36), 6, '36', horiz=False)
    S.leader((jx + 8, jy + 8), (jx + 20, jy - 12), 'G1/8 냉각수 입·출구, 사행 채널 Ø6')
    S.label(jx + 60, jy - 18, '수냉 재킷 측면도 (어닐 베이스 좌·우, 2개)')
    S.notes(['어닐 챔버를 정렬 스테이지에서 240 mm 떨어진 (240, 70)으로 옮기고, x = 140에 열차폐벽.',
             '수냉 재킷 2개 (0.5 L/min, 20 °C)로 베이스 외벽 < 35 °C 유지 → 스테이지 열 드리프트 < 0.03 µm.',
             '열차폐벽 내측 세라믹 단열 t3, 외측 Al. 높이 100은 헤드 이송 높이 z 120 아래.',
             '재킷 유량 스위치 → 인터록: 유량 없으면 히터 SSR 기동 금지 (E06 계열).'], x=240, y=118)
    S.save(pdf)


def sheet_outbox(pdf, i):
    S = Sheet('HB3-330', '위트니스 반출함 · 도어 해치', 'Witness out-box 44 × 34 × 8 with pad, door hatch 70 × 60',
              '반출함: Al 6061 / 패드: PEEK / 해치: PC', '흑색 아노다이징', '2:1', 1, i)
    sc = 2.0; ox, oy = 50, 160
    S.rect(ox, oy, 44 * sc, 34 * sc)
    S.rect(ox + 7 * sc, oy + 4 * sc, 30 * sc, 26 * sc)
    S.rect(ox + 12 * sc, oy + 7 * sc, 20 * sc, 20 * sc, lw=LW_H, ls=(0, (3, 1.5)))
    for x in (4, 40):
        S.circ(ox + x * sc, oy + 17 * sc, 1.7 * sc, lw=.35, cross=True)
    S.dim((ox, oy + 34 * sc), (ox + 44 * sc, oy + 34 * sc), 6, '44')
    S.dim((ox + 44 * sc, oy), (ox + 44 * sc, oy + 34 * sc), 6, '34', horiz=False)
    S.dim((ox + 7 * sc, oy), (ox + 37 * sc, oy), -8, '30 (PEEK 패드)')
    S.leader((ox + 22 * sc, oy + 17 * sc), (ox + 110, oy + 80), '위트니스 쿠폰 20 × 20 자리 (점선)')
    S.label(ox + 44, oy - 14, '반출함 평면도')
    hx, hy = 250, 160
    S.rect(hx, hy, 70, 60)
    S.rect(hx + 8, hy + 8, 54, 44)
    S.dim((hx, hy + 60), (hx + 70, hy + 60), 6, '70')
    S.dim((hx + 70, hy), (hx + 70, hy + 60), 6, '60', horiz=False)
    S.text(hx + 35, hy + 30, '자석 래치 + 리드 스위치', 5.4, ha='center')
    S.label(hx + 35, hy - 3, '전면 도어 해치 (1:1)')
    S.notes(['반출함 위치 (-268, -196): 전면 도어 해치 바로 안쪽, 공정 구역 맨 앞.',
             '작업자는 장비를 멈추지 않고 해치만 열어 쿠폰을 꺼낸다 — 해치 리드 스위치가 열리면',
             '   헤드는 반출함 반경 120 mm 밖에서만 움직인다 (부분 인터록, 메인 도어 E05와 별개).',
             '쿠폰은 제품 다이와 같은 재질·같은 공정 이력 (플라즈마 → 습식), 측정 후 폐기.',
             '그리퍼 링과의 최소 간극 4 mm (v3 충돌 검사로 확인).'], x=240, y=118)
    S.save(pdf)


def sheet_bench(pdf, i):
    S = Sheet('HB3-1000', '로트 검증 벤치 배치', 'Lot-qualification bench: goniometer and off-machine utilities',
              '—', '—', '1:8', 1, i)
    sc = 1 / 8; ox, oy = 110, 175
    T = lambda x, y: (ox + x * sc, oy + y * sc)
    x0, y0, w, h, *_ = box_xy('Granite_Base_900x540x50'); S.rect(*T(x0, y0), w * sc, h * sc, lw=.9)
    S.text(*T(0, 0), 'HB-EDU 본체\n(구역 분리)', size=6, ha='center', va='center')
    for nm, t in (('Plasma_Generator_Cabinet', '플라즈마 전원'), ('Plasma_Gas_Panel_MFC', '가스 패널 MFC'), ('Exhaust_Blower', '배기 블로어'),
                  ('DI_N2_Utility_Box', 'DI · N₂ 박스'), ('Bench_Goniometer_Base', '탁상 접촉각 측정기')):
        x0, y0, w, h, *_ = box_xy(nm); S.rect(*T(x0, y0), w * sc, h * sc, lw=.5, fc='#f3f3f3')
        cx, cy = T(x0 + w / 2, y0 + h / 2); S.text(cx, cy, t, 5, ha='center', va='center')
    hx, hy = T(-268, -270); S.ax.annotate('해치 → 쿠폰', (hx, hy - 1), (hx, hy - 16), fontsize=5.6, ha='center', arrowprops=dict(arrowstyle='-|>', lw=.4, color='k'))
    gx, gy = T(600, -180); S.ax.annotate('', (gx, gy + 1), (hx + 6, hy - 14), arrowprops=dict(arrowstyle='-|>', lw=.4, color='k', connectionstyle='arc3,rad=0.2'))
    S.label(ox, oy + 70, '배치 평면도')
    rows = [['1', '로트 시작: HMI에서 LOT QUAL 실행', '장비', '≈ 80 s'], ['2', '위트니스 쿠폰 픽업 → 플라즈마 → 습식', '장비', '자동'],
            ['3', '쿠폰을 반출함에 내림, HMI "측정 대기"', '장비', '자동'], ['4', '해치로 쿠폰 꺼내 측정기에 올림', '작업자', '≈ 20 s'],
            ['5', 'DI 2 µL 액적, 3점 평균 접촉각', '측정기', '≈ 20 s'], ['6', 'HMI 키패드에 값 입력 (≤ 10° 승인)', '작업자', '—'],
            ['7', '> 10°: E09 로트 보류, 다이 투입 차단', '시퀀서', '—']]
    S.table(250, 282, ['순서', '작업', '주체', '시간'], [10, 76, 16, 16], rows)
    S.notes(['접촉각은 물방울을 떨어뜨리는 파괴 측정이라 제품 다이에서 재지 않는다 (v2의 논리 오류 수정).',
             '측정기는 장비 밖 — 습기·물방울이 정밀 구역에 들어오지 않는다.',
             '쿠폰은 제품 다이와 같은 레시피로 처리되므로 "이 로트의 표면 처리가 정상"임을 대표한다.',
             '플라즈마·습식 조건을 바꾸면 (레시피 변경) LOT QUAL을 다시 해야 다이를 투입할 수 있다.',
             '측정값은 로트 기록 (run_log.json의 lot_contact_angle_deg)에 남는다.'], x=250, y=96)
    S.save(pdf)


# ================================================================ assemble
def main():
    from pypdf import PdfReader, PdfWriter
    import io
    new = HERE / '_v3_new.pdf'
    builders = [sheet_ga, sheet_base, sheet_partition, sheet_hood, sheet_wet, sheet_outbox, sheet_pillar, sheet_beam, sheet_thermal, sheet_bench]
    with PdfPages(new) as pdf:
        for k, b in enumerate(builders):
            b(pdf, k + 1)
    old = PdfReader(HERE / 'HB-EDU_v2_2D_DFM_drawings.pdf')
    keep = list(range(4, 13))         # v2 sheets 5..13 (part drawings unchanged in v3)
    w = PdfWriter()
    for p in PdfReader(new).pages:
        w.add_page(p)
    n0 = len(builders)
    for j, k in enumerate(keep):
        pg = old.pages[k]
        buf = io.BytesIO()
        fig = plt.figure(figsize=(W / 25.4, H / 25.4)); fig.patch.set_alpha(0)
        ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis('off'); ax.patch.set_alpha(0)
        ax.add_patch(mp.Rectangle((W - 78, H - 22), 67, 10, fc='white', ec='#1a4db3', lw=1.0))
        ax.text(W - 75, H - 15.2, f'v3 변경 없음 · 도면 세트 시트 {n0 + j + 1} / {TOTAL}', fontsize=6.6, color='#1a4db3', va='center', weight='bold')
        ax.text(W - 75, H - 19.6, '(제목란의 시트 번호는 v2 기준)', fontsize=4.8, color='#1a4db3', va='center')
        fig.savefig(buf, format='pdf', transparent=True); plt.close(fig); buf.seek(0)
        pg.merge_page(PdfReader(buf).pages[0]); w.add_page(pg)
    out = HERE / 'HB-EDU_v3_2D_DFM_drawings.pdf'
    with open(out, 'wb') as f:
        w.write(f)
    new.unlink()
    print(out.name, len(w.pages), 'sheets')


if __name__ == '__main__':
    main()
