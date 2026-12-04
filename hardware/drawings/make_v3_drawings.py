"""HB-EDU v3 2D drawings (A3, KS B ISO style title block) for the automated training cell (Issues #21 #22 #23).

Sheets are drawn here with matplotlib in true millimetres straight from the CAD source (hbedu_v3_cad.PARTS); the
unchanged v2 part sheets are taken from HB-EDU_v2_2D_DFM_drawings.pdf and stamped "v3 변경 없음".
Output: HB-EDU_v3_2D_DFM_drawings.pdf

    python3 make_v3_drawings.py
"""
import json
import sys
import numpy as np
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
DATE = '2026-12-03'
TOTAL = 20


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
        ax.text(x0 + 150, y0 + 39, f'시트 {sheet_i} / {TOTAL}   개정 D', fontsize=5.8, ha='center', va='center')
        rows = [('프로젝트', 'HB-EDU v3 자동 이송 하이브리드 본딩 실습 셀', '투상법', '3각법'),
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
def footprints(S, T, sc, pick, lw=.3, dashed_groups=(), fill=None):
    """Plan-view outlines of the CAD parts chosen by pick(module, name, group) through T (mm -> sheet)."""
    for a, n, k, p, m, g in V.PARTS:
        if not pick(a, n, g):
            continue
        ls = (0, (3, 1.5)) if g in dashed_groups else '-'
        if k == 'box':
            x0, y0, w, h, *_ = box_xy(n)
            if abs(p['R'][0, 0] - 1) > 1e-6:
                continue
            S.rect(*T(x0, y0), w * sc, h * sc, lw=lw, ls=ls, fc=fill(n) if fill else 'none')
        elif abs(p['axis'][2]) > .9:
            S.circ(*T(p['base'][0], p['base'][1]), (p['ro'] if k == 'tube' else p['r']) * sc, lw=lw, ls=ls)


def elevations(S, F, sc, pick, lw=.3):
    """Front view (x-z) outlines."""
    for a, n, k, p, m, g in V.PARTS:
        if not pick(a, n, g):
            continue
        if k == 'box' and abs(p['R'][0, 0] - 1) < 1e-6:
            x0, y0, w, h, z0, d = box_xy(n)
            S.rect(*F(x0, z0), w * sc, d * sc, lw=lw)
        elif k in ('cyl', 'tube') and abs(p['axis'][2]) > .9:
            r = p['ro'] if k == 'tube' else p['r']; b = p['base']
            S.rect(*F(b[0] - r, b[2]), 2 * r * sc, p['h'] * sc, lw=lw)


def balloon(S, x, y, n, tx, ty):
    S.line([x, tx], [y, ty], LW_T)
    S.ax.add_patch(mp.Circle((tx, ty), 2.7, fc='white', ec='k', lw=.4))
    S.text(tx, ty, str(n), 5.4, ha='center', va='center')


def sheet_bonder_ga(pdf, i):
    S = Sheet('HB3-100', '플립칩 본더 조립도 (B)', 'Tool B general arrangement - die supply, flipper, inspection, alignment, bond',
              '—', '—', '1:6', 1, i)
    sc = 1 / 6; ox, oy = 100, 215
    T = lambda x, y: (ox + x * sc, oy + y * sc)
    inB = lambda a, n, g: a.startswith(('01_', '02_', '03_', '04_', '05_', '06_', '07_')) and not n.startswith(('Lab_Bench', 'Isolator', 'Profile_Top', 'Profile_Bottom', 'HEPA', 'FFU', 'Ionizer', 'Cable', 'PC_Panel_Back', 'Signal'))
    footprints(S, T, sc, lambda a, n, g: inB(a, n, g) and g not in ('gantry', 'carriage', 'head'), lw=.3)
    footprints(S, T, sc, lambda a, n, g: inB(a, n, g) and g in ('gantry', 'carriage', 'head'), lw=.25, dashed_groups=('gantry', 'carriage', 'head'))
    S.label(ox, oy + 260 * sc + 10, '평면도 (갠트리·헤드는 원점 위치 점선)')
    S.dim(T(-320, 260), T(320, 260), 5, '640')
    S.dim(T(320, -260), T(320, 260), 8, '520', horiz=False)
    for n, (st, nm, dx, dy) in enumerate([('carrier', '캐리어 인덱서 (픽 위치)', -10, -14), ('handover', '베르누이 플리퍼 수취 위치', 6, 16),
                                          ('inspect', '다이 면 다크필드 카메라', 6, -16), ('stage', '정렬 스테이지 (XYθ + 피에조)', 14, 12), ('reject', '불량함', 10, -12)], 1):
        x, y, _ = V.STATIONS[st]; px, py = T(x, y); balloon(S, px, py, n, px + dx, py + dy)
    fx, fz = 100, 42
    F = lambda x, z: (fx + x * sc, fz + z * sc)
    elevations(S, F, sc, lambda a, n, g: inB(a, n, g) and not n.startswith(('PC_', 'Door', 'B_Slit', 'HMI')), lw=.25)
    S.label(fx, fz + 600 * sc + 6, '정면도 (앞문 생략, 아래 로봇 슬릿 340 × 75)')
    S.dim(F(-270, 340), F(270, 340), 30, '빔 스팬 540 (기둥 중심)')
    rows = [['1', '캐리어 인덱서 (XY, 피치 24)', 'HB3-301', '신규'], ['2', '베르누이 플리퍼', 'HB3-301/302', '신규'],
            ['3', '다크필드 다이 면 카메라', 'HB2-*', '위치 이동'], ['4', '정렬 스테이지·프로브', 'HB2-501/502/503', '변경 없음'],
            ['5', '불량함 50 × 50 × 30', '구매품', '—'], ['6', '로봇 슬릿 도어 340 × 75', 'HB3-710', '신규'], ['—', '갠트리 빔 580 × 50 × 60', 'HB3-402', '길이 변경'],
            ['—', '갠트리 기둥 40 × 60 × 288', 'HB2-401', '변경 없음'], ['—', '뒷면 진공 콜릿 18 × 18', 'HB3-407', '신규'],
            ['—', '그라나이트 640 × 520 × 50', 'HB3-101', '신규']]
    S.table(250, 282, ['번호', '품명', '도면', '변경'], [10, 80, 28, 16], rows)
    S.notes(['본더는 집기·뒤집기·정렬·접합·IR 검사만 한다. 세정·플라즈마·열처리 없음 (A, C 모듈이 담당).',
             '앞면 아래(z 25–100)는 로봇 슬릿 도어, 위(z 170–440)는 작업자 문(인터록 E05).',
             '다이는 캐리어 위에 얼굴(활성면)을 위로 둔 채 들어온다. 플리퍼가 공기막(0.3 mm)으로 활성면을',
             '   띄워 잡고 뒤집으며, 헤드는 다이 뒷면만 진공으로 잡는다 → 활성면에 닿는 부품은 가장자리 핀뿐.',
             '대상 웨이퍼 3 × 3 자리(피치 24)는 스테이지가 헤드 아래로 옮긴다. 헤드는 항상 스테이지 중심에서 접합.',
             '모든 이동 경로(PICK, DIE_INSPECT, ALIGN, BOND, IR, REJECT)와 로봇 진입 경로 충돌 검사 0쌍.'], x=250, y=96)
    S.save(pdf)


def sheet_base(pdf, i):
    S = Sheet('HB3-101', '본더 그라나이트 베이스', 'Bonder granite base 640 × 520 × 50, insert layout',
              '흑색 화강암 (Zimbabwe black)', '래핑 상면', '1:4', 1, i)
    sc = .25; ox, oy = 40, 140
    T = lambda x, y: (ox + (x + 320) * sc, oy + (y + 260) * sc)
    S.rect(*T(-320, -260), 640 * sc, 520 * sc)
    for x in (-270, 270):
        for y in range(-200, 201, 50):
            S.circ(*T(x, y), .8, lw=.3)
        for y in (-210, 210):
            S.circ(*T(x, y), 2.5 * 1.25, lw=.35, cross=True)
    for nm in ('Indexer_Base', 'DarkField_Base', 'Reject_Bin', 'Flipper_Post'):  # flipper post moved to y = -70
        x0, y0, w, h, *_ = box_xy(nm); S.rect(*T(x0, y0), w * sc, h * sc, lw=LW_H, ls=(0, (3, 1.5)))
    for x in (-69, 69):
        S.rect(*T(x - 5, 60 - 112), 10 * sc, 224 * sc, lw=LW_H, ls=(0, (3, 1.5)))
    S.label(ox + 80, oy - 4, '평면도 (점선: 올라가는 부품)')
    S.dim(T(-320, 260), T(320, 260), 5, '640')
    S.dim(T(-320, -260), T(-320, 260), -6, '520', horiz=False)
    S.dim(T(-270, -260), T(270, -260), -6, '540 (Y 가이드 중심)')
    fy = 100
    S.rect(ox, fy, 640 * sc, 50 * sc)
    S.dim((ox + 160, fy), (ox + 160, fy + 12.5), 8, '50', horiz=False)
    S.label(ox + 80, fy - 3, '정면도')
    S.gdt(ox + 100, fy + 16, '⏥', '0.005/100'); S.datum(ox + 40, fy, 'A')
    S.notes(['상면 래핑 평면도 0.005 / 100 mm (A). 재질 흑색 화강암.',
             'Y 가이드 x = ±270, M6 인서트 9개 × 2열 피치 50 (에폭시 접착 부싱).',
             '관통 구멍 없음: 배수·배기·가스 라인이 본더에 없다 (구역 분리 단계의 구멍 4개 삭제).',
             '인덱서·플리퍼 기둥·다크필드·불량함·스테이지 장착 인서트는 각 부품 도면 참조.',
             '아이솔레이터 4개 (±270, ±210). 판재 규격 700 × 600에서 가공.'], x=240, y=118)
    S.save(pdf)


def sheet_flipper(pdf, i):
    S = Sheet('HB3-301', '캐리어 인덱서 · 베르누이 플리퍼 조립', 'Carrier indexer and Bernoulli flipper - pick pose / hand-over pose',
              '암: Al 6061-T6 / 허브: Al / 축: SUS303', '흑색 아노다이징', '1:1 (그림 1.2배)', 1, i)
    sc = 1.2; ox, oz = 25, 160
    F = lambda x, z: (ox + (x + 225) * sc, oz + z * sc)
    # front view x-z, pick pose (solid) and hand-over pose (dash)
    for nm in ('Indexer_Base', 'Indexer_XY_Table'):
        x0, y0, w, h, z0, d = box_xy(nm); S.rect(*F(x0, z0), w * sc, d * sc)
    k, p, m = part('Carrier_Vacuum_Chuck'); S.rect(*F(p['base'][0] - p['r'], p['base'][2]), 2 * p['r'] * sc, p['h'] * sc)
    S.rect(*F(V.CAR[0] - 50, V.CAR_TOP), 100 * sc, V.WT * sc * 4, fc='#999999', lw=.3)
    for dx in (-24, 0, 24):
        S.rect(*F(V.CAR[0] + dx - 10, V.CAR_TOP + .525), 20 * sc, .75 * sc * 4, fc='#5b45e0', lw=.3)
    piv = V.FLIP_PIVOT
    def flipper(deg, ls):
        R = V.flip_rot(deg)
        for nm in ('Bernoulli_Pad', 'Bernoulli_Pad_Holder', 'Flipper_Arm'):
            k, p, m = part(nm)
            if k == 'box':
                h = p['size'] / 2; c = p['center']
                pts = [c + np.array([a * h[0], 0, b * h[2]]) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            else:
                b = p['base']; r = p['r']; pts = [b + np.array([-r, 0, 0]), b + np.array([r, 0, 0]), b + np.array([r, 0, p['h']]), b + np.array([-r, 0, p['h']])]
            q = [R @ (pt - piv) + piv for pt in pts]
            S.ax.add_patch(mp.Polygon([F(pt[0], pt[2]) for pt in q], closed=True, fill=False, lw=LW_V if ls == '-' else LW_H, ls=ls))
    flipper(0, '-'); flipper(180, (0, (3, 1.5)))
    S.circ(*F(piv[0], piv[2]), 8 * sc, lw=.5, cross=True)
    S.dim(F(V.CAR[0], 20), F(piv[0], 20), -14, '60 (픽 위치 → 회전 중심)')
    S.dim(F(piv[0], 20), F(V.FLIP[0], 20), -14, '60 (회전 중심 → 수취 위치)')
    S.dim(F(V.FLIP[0] + 14, 0), F(V.FLIP[0] + 14, V.FLIP_TIP_Z), 10, f'{V.FLIP_TIP_Z:.3f} (수취 높이)', horiz=False)
    S.dim(F(V.CAR[0] - 60, 0), F(V.CAR[0] - 60, V.DIE_TOP_ON_CARRIER), -8, f'{V.DIE_TOP_ON_CARRIER:.3f}', horiz=False)
    S.leader(F(V.CAR[0], V.DIE_TOP_ON_CARRIER + .3), (ox + 20, oz + 100), '공기막 0.3 (베르누이) · 가장자리 핀 4개만 다이 옆면 접촉')
    S.leader(F(V.FLIP[0], V.FLIP_TIP_Z + 4), (ox + 190, oz + 110), '뒤집힌 자세 (점선): 활성면이 아래, 헤드가 뒷면 진공')
    S.label(ox + 130, oz - 26, '정면도 (y = -130 단면, 실선: 픽 자세 · 점선: 수취 자세)')
    S.notes(['플리퍼는 회전 중심 (-90, -130, 46)에서 +Y축으로 180° 회전 (0.6 → 1.8 s), 위쪽으로 넘어간다.',
             '회전 중심을 캐리어 반경 52 mm 밖(x = -90)에 둬서, 뒤집힌 암이 남은 다이 위에 걸치지 않는다.',
             '인덱서 XY 테이블이 다음 다이 자리(피치 24)를 픽 위치로 보낸다. 캐리어 진공 −70 kPa, 척 Ø92 + 리프트 핀 3개.',
             '로봇이 들어올 때: 인덱서 원점 복귀, 플리퍼 180° 주차 (허브와 캐리어 간격 2 mm). 플리퍼 구동부는 뒤쪽(y = −70).',
             '베르누이 패드: 공기 12 L/min, 다이 면과 비접촉. 활성면 오염 경로는 가장자리 핀(PEEK)뿐.',
             '충돌 검사: 회전하는 플리퍼 표면점 vs 고정 부품 0쌍 (hbedu_collision_check.py).'], x=240, y=118)
    S.save(pdf)


def sheet_pad(pdf, i):
    S = Sheet('HB3-302', '베르누이 패드 · 가장자리 핀', 'Bernoulli pad D24 x 4 with radial nozzle, 4 PEEK edge pins',
              '패드: SUS303 / 핀: PEEK', '전해 연마 (Ra 0.2)', '4:1', 1, i)
    sc = 4.0; ox, oy = 110, 175
    S.circ(ox, oy, 12 * sc, cross=True); S.circ(ox, oy, 2 * sc, lw=.4); S.circ(ox, oy, 8 * sc, lw=LW_H, ls=(0, (3, 1.5)))
    for ex, ey in ((-11.5, 0), (11.5, 0), (0, -11.5), (0, 11.5)):
        S.circ(ox + ex * sc, oy + ey * sc, 1 * sc, lw=.5)
    S.rect(ox - 10 * sc, oy - 10 * sc, 20 * sc, 20 * sc, lw=LW_H, ls=(0, (1, 1.5)))
    S.dim((ox - 12 * sc, oy + 12 * sc), (ox + 12 * sc, oy + 12 * sc), 6, 'Ø24')
    S.dim((ox - 11.5 * sc, oy - 14 * sc), (ox + 11.5 * sc, oy - 14 * sc), -6, '23 (핀 중심)')
    S.leader((ox, oy + 2 * sc), (ox + 60, oy + 40), 'Ø4 공기 입구, 방사형 노즐 슬릿 0.1')
    S.leader((ox + 10 * sc, oy - 10 * sc), (ox + 60, oy - 40), '다이 20 × 20 윤곽 (가는 점선)')
    S.label(ox, oy - 62, '패드면 (아래에서 본 그림)')
    fx, fy = 270, 160
    S.rect(fx - 12 * sc, fy, 24 * sc, 4 * sc)
    for ex in (-11.5, 11.5):
        S.rect(fx + (ex - 1) * sc, fy - 0.9 * sc, 2 * sc, 1.2 * sc, lw=.5)
    S.rect(fx - 10 * sc, fy - 1.05 * sc, 20 * sc, .75 * sc, lw=.3, fc='#d9d4ff')
    S.dim((fx + 12 * sc, fy), (fx + 12 * sc, fy + 4 * sc), 6, '4', horiz=False)
    S.text(fx, fy - 9, '공기막 0.3  /  다이 0.75 (그림은 4배)', 5.4, ha='center')
    S.label(fx, fy - 18, '측면도 (픽 자세)')
    S.notes(['패드는 다이 활성면과 닿지 않는다: 반경 방향 공기 흐름이 0.3 mm 공기막과 흡인력을 함께 만든다.',
             '가장자리 핀 4개(Ø2, PEEK)가 다이 옆면만 잡아 미끄러짐을 막는다. 뒤집힌 뒤에도 다이가 핀 안에 머문다.',
             '공급 공기: 정밀 필터 0.01 µm, 이슬점 −40 °C 이하 (수화된 표면을 다시 말리지 않도록 저유량).',
             '패드면 평면도 0.005, 전해 연마. 세척 주기: 캐리어 20장마다 IPA 와이프.'], x=240, y=118)
    S.save(pdf)


def sheet_beam(pdf, i):
    S = Sheet('HB3-402', '갠트리 빔', 'Gantry beam 580 × 50 × 60, 4 rear pockets 105 × 40 × 25',
              'Al 6061-T6', '흑색 아노다이징', '1:3', 1, i)
    sc = 1 / 3; ox = 40
    oy = 225
    S.rect(ox, oy, 580 * sc, 50 * sc)
    for x in (12, 32, 548, 568):
        for y in (12, 38):
            S.circ(ox + x * sc, oy + y * sc, 3.3 * sc, lw=.35, cross=True)
    S.dim((ox, oy + 50 * sc), (ox + 580 * sc, oy + 50 * sc), 6, '580')
    S.dim((ox + 580 * sc, oy), (ox + 580 * sc, oy + 50 * sc), 6, '50', horiz=False)
    S.leader((ox + 568 * sc, oy + 38 * sc), (ox + 120, oy + 30), '8× Ø6.6 관통, CB Ø11 깊이 6.5 (기둥)')
    S.label(ox + 97, oy - 3, '평면도')
    fy = 160
    S.rect(ox, fy, 580 * sc, 60 * sc)
    for k in range(13):
        S.circ(ox + (50 + k * 40) * sc, fy + 42 * sc, .6, lw=.3)
    S.dim((ox + 50 * sc, fy + 42 * sc), (ox + 530 * sc, fy + 42 * sc), 14, '12 × 40 = 480 (13× M4 깊이 8, X 가이드)')
    S.dim((ox + 580 * sc, fy), (ox + 580 * sc, fy + 60 * sc), 6, '60', horiz=False)
    S.datum(ox + 100, fy, 'E'); S.gdt(ox + 130, fy - 12, '⏥', '0.02'); S.gdt(ox + 160, fy - 12, '⊥', '0.02', 'E')
    S.label(ox + 60, fy - 16, '정면도 (전면 D)')
    by = 90
    S.rect(ox, by, 580 * sc, 60 * sc)
    for k in range(4):
        x = 50 + k * 125
        S.ax.add_patch(mp.FancyBboxPatch((ox + x * sc, by + 10 * sc), 105 * sc, 40 * sc, boxstyle='round,pad=0,rounding_size=1.5', fill=False, lw=LW_V))
    S.dim((ox + 50 * sc, by + 60 * sc), (ox + 155 * sc, by + 60 * sc), 6, '105')
    S.dim((ox + 580 * sc, by + 10 * sc), (ox + 580 * sc, by + 50 * sc), 6, '40', horiz=False)
    S.leader((ox + 440 * sc, by + 30 * sc), (ox + 140, by - 6), '4× 포켓 깊이 25, R5')
    S.label(ox + 97, by - 3, '배면도 (포켓)')
    S.notes(['구역 분리 단계 빔(840 × 80 × 90)에서 본더가 작아져 580 × 50 × 60 (기둥 중심 540).',
             '정적 처짐 2.3 µm (요구 < 5 µm), 수직 / 수평 고유진동수 353 / 236 Hz (요구 > 150 Hz).',
             '정면(D) X 가이드 장착면 평면도 0.02, 하면 E에 대한 직각도 0.02.',
             '[DFM] 배면 포켓 4개 105 × 40 깊이 25 — 질량 3.6 kg. Y 모터 피크 5.3 N/축.'], x=240, y=118)
    S.save(pdf)


def sheet_collet(pdf, i):
    S = Sheet('HB3-407', '뒷면 진공 콜릿 (20 mm 다이용)', 'Back-side vacuum collet 18 × 18 × 6, bowing pocket 15 um',
              'SUS420J2 (HRC 48–52)', '경면 래핑 Ra 0.05', '4:1', 1, i)
    sc = 4.0; ox, oy = 110, 170
    S.rect(ox - 9 * sc, oy - 9 * sc, 18 * sc, 18 * sc)
    S.circ(ox, oy, .8 * sc, lw=.4)
    for r in (3, 6):
        S.rect(ox - r * sc, oy - r * sc, 2 * r * sc, 2 * r * sc, lw=LW_H, ls=(0, (3, 1.5)))
    S.dim((ox - 9 * sc, oy + 9 * sc), (ox + 9 * sc, oy + 9 * sc), 6, '18')
    S.dim((ox + 9 * sc, oy - 9 * sc), (ox + 9 * sc, oy + 9 * sc), 6, '18', horiz=False)
    S.leader((ox, oy), (ox + 55, oy + 30), 'Ø1.6 진공 구멍, 사각 홈 2단 (깊이 0.2)')
    S.label(ox, oy - 48, '흡착면 (아래에서 본 그림)')
    fx, fy = 270, 160
    S.rect(fx - 9 * sc, fy, 18 * sc, 6 * sc)
    S.line([fx - 9 * sc, fx, fx + 9 * sc], [fy, fy - .6, fy], .4)
    S.dim((fx + 9 * sc, fy), (fx + 9 * sc, fy + 6 * sc), 6, '6', horiz=False)
    S.text(fx, fy - 8, '오목 15 µm (다이를 살짝 휘게 해 가운데부터 접합, 과장 표시)', 5.2, ha='center')
    S.label(fx, fy - 16, '단면')
    S.notes(['다이 뒷면만 잡는다 (v2 보잉 척 22 × 22 → 18 × 18로 줄여 플리퍼 가장자리 핀과 간섭 없음).',
             '흡착면 평면도 0.002, 오목량 15 ± 2 µm: 접합 때 가운데가 먼저 닿는 본드 웨이브(bond wave) 시작.',
             '진공 −80 kPa에서 다이 고정, 접합 후 N₂ 블로우 0.2 s로 이탈.'], x=240, y=118)
    S.save(pdf)




def pick_names(prefixes, groups_excl=()):
    return lambda a, n, g: n.startswith(prefixes) and g not in groups_excl


# ---------------------------------------------------------------- HB3-000 cell layout
def sheet_cell(pdf, i):
    S = Sheet('HB3-000', '자동 이송 셀 배치도 (v3)', 'Automated cell layout - load port, A prep module, B bonder, C oven, N2 tunnel robot',
              '—', '—', '1:8', 1, i)
    sc = 1 / 8; ox, oy = 165, 215
    T = lambda x, y: (ox + x * sc, oy + y * sc)
    zones = [('LP 로드 포트', V.LPX - 75, -240, 150, 200, '#eef0f3'), ('A 다이 준비 모듈 (배치)', V.AX - 300, -240, 600, 480, '#fff3e6'),
             ('B 플립칩 본더 (다이 1개씩)', -310, -260, 620, 520, '#e8f1ff'), ('C 일괄 오븐 (웨이퍼 5장)', V.CX - 180, -200, 360, 400, '#fdeaea'),
             ('N₂ 이송 터널 + 트랙 로봇', V.tx0, V.TUN_Y0, V.tx1 - V.tx0, V.TUN_Y1 - V.TUN_Y0, '#eaf7ef')]
    for nm, x, y, w, h, fc in zones:
        S.rect(*T(x, y), w * sc, h * sc, lw=0, fc=fc)
        S.text(T(x, y + h)[0] + 1, T(x, y + h)[1] + 1.5, nm, 5.2, weight='bold', color='#444')
    skip = ('Lab_Bench_Leg', 'Isolator', 'Profile_Top', 'Profile_Bottom', 'HEPA', 'FFU', 'A_FFU', 'Ionizer', 'Cable', 'Tunnel_Top', 'A_Profile', 'PL_Top', 'PL_RF', 'Oven_Roof')
    footprints(S, T, sc, lambda a, n, g: not n.startswith(skip) and g not in ('gantry', 'carriage', 'head', 'probe'), lw=.22)
    for k, (x, y, zs, kind) in V.RS.items():
        px, py = T(x, y); S.circ(px, py, 50 * sc, lw=.5, ls=(0, (2, 1.2)))
        S.line([px, px], [T(x, V.TRACK_Y)[1], py], .35, ls=(0, (2, 1.5)), c='#1f9d5a')
        S.text(px, T(x, V.TUN_Y0)[1] - 4, k, 5.2, ha='center', weight='bold', color='#1f9d5a')
    S.line([T(V.tx0 + 20, V.TRACK_Y)[0], T(V.tx1 - 20, V.TRACK_Y)[0]], [T(0, V.TRACK_Y)[1]] * 2, 1.0, c='#1f9d5a')
    S.dim(T(V.tx0, -440), T(V.tx1, -440), -6, f'셀 길이 {V.tx1 - V.tx0:.0f}')
    S.dim(T(V.LPX, -470), T(V.RS['OVN'][0], -470), -6, f'로봇 최장 이동 {V.RS["OVN"][0] - V.LPX:.0f} (LP → 오븐)')
    S.label(ox + 15, oy + 310 * sc + 14, '셀 평면도 (덮개·FFU 생략, 초록: 로봇 트랙과 스테이션 7곳)')
    calc = json.load(open(HERE.parent / 'cad' / 'calc_results.json')); rb, tn, cy = calc['robot'], calc['tunnel'], calc['cycle']
    rows = [['LP', '로드 포트', '작업자가 옆문으로 캐리어 장입, RFID 확인', '—'],
            ['A', '다이 준비 모듈', 'SRD(덮개) → 플라즈마(진공, 밸브 닫힘) → 수화 → 쿠폰 접촉각', f'{cy["prep_s"] / 60:.1f} min'],
            ['B', '플립칩 본더', '플립 → 다이 면 검사 → 정렬 → 접합 → IR, 다이 9개', f'{cy["bond_carrier_s"] / 60:.1f} min'],
            ['C', '일괄 오븐', 'N₂ 퍼지 → 5 °C/min → 300 °C 120 min → 냉각', f'{cy["oven_batch_s"] / 3600:.1f} h / 5장'],
            ['R', '트랙 로봇', f'7 스테이션, 이송 1회 {min(rb["move_times_s_50pct"].values()):.1f}–{max(rb["move_times_s_50pct"].values()):.1f} s', 'N₂ 터널']]
    S.table(22, 110, ['장비', '이름', '하는 일', '시간'], [10, 26, 112, 26], rows)
    S.notes(['장비마다 공간이 따로다 (A·B: FFU 미니 환경, C: N₂ 오븐). 서로 통하는 곳은 슬릿 도어 7개뿐.',
             f'터널은 모듈보다 {tn["overpressure_Pa"]:.0f} Pa 높게 유지: 도어가 열려도 공기가 들어오지 않고 N₂만 나간다.',
             '로봇은 리프트 핀(SRD·플라즈마·측정대·인덱서·스테이지)과 슬롯 레지(로드 포트·오븐)에서 주고받는다.',
             f'Q-time: 플라즈마 끝 → 마지막 다이 접합 {cy["q_last_s"] / 60:.1f} min (한계 60 min).',
             '로봇 경로 충돌 검사 0쌍 (hbedu_robot_check.py), 본더 이동 경로 0쌍.'], x=210, y=110)
    S.save(pdf)


# ---------------------------------------------------------------- HB3-700 transfer robot + tunnel
def sheet_robot(pdf, i):
    S = Sheet('HB3-700', '이송 로봇 · N₂ 터널', 'Linear track robot with lift and 4-stage telescopic arm in the N2 tunnel',
              '블레이드: 알루미나 세라믹 / 암: Al 6061', '블레이드 연마 Ra 0.4', '1:3', 1, i)
    sc = 1 / 3; ox, oz = 40, 150
    # side view y-z through the robot (x = 0), blade retracted (solid) and at full reach to the stage (dash)
    Fy = lambda y, z: (ox + (y - V.TUN_Y0 + 20) * sc, oz + (z - V.BZ) * sc)
    for nm in ('Robot_Carriage', 'Robot_Lift_Column', 'Robot_Column_Cap', 'Robot_Track_Rail', 'Robot_Track_Cover'):
        k, p, m = part(nm); c, s2 = p['center'], p['size']
        S.rect(*Fy(c[1] - s2[1] / 2, c[2] - s2[2] / 2), s2[1] * sc, s2[2] * sc, lw=.5)
    zb = 44.0   # blade top at the indexer pick height (34 + 10)
    for nm in ('Robot_Lift_Block', 'Robot_Arm_Base_Guide', 'Robot_Arm_Slide1', 'Robot_Arm_Slide2', 'Robot_Arm_Slide3', 'Robot_Blade', 'Robot_Blade_Wrist'):
        k, p, m = part(nm); c, s2 = p['center'], p['size']
        S.rect(*Fy(c[1] - s2[1] / 2, c[2] + zb - s2[2] / 2), s2[1] * sc, s2[2] * sc, lw=.5)
    reach = V.RS['STG'][1] + 24 - V.HAND_Y0
    for nm, f in (('Robot_Arm_Slide1', .25), ('Robot_Arm_Slide2', .5), ('Robot_Arm_Slide3', .75), ('Robot_Blade', 1.0), ('Robot_Blade_Wrist', 1.0)):
        k, p, m = part(nm); c, s2 = p['center'], p['size']
        S.rect(*Fy(c[1] + reach * f - s2[1] / 2, c[2] + zb - s2[2] / 2), s2[1] * sc, s2[2] * sc, lw=LW_H, ls=(0, (3, 1.5)))
    S.rect(*Fy(V.TUN_Y0, V.BZ), (V.TUN_Y1 - V.TUN_Y0) * sc, (V.TUN_Z1 - V.BZ) * sc, lw=.4, ls=(0, (6, 2)))
    S.text(*Fy(V.TUN_Y0 + 4, V.TUN_Z1 - 12), 'N₂ 터널 단면', 5.2)
    S.dim(Fy(V.HAND_Y0, -5), Fy(V.HAND_Y0 + reach, -5), -10, f'최대 진입 {reach:.0f} (스테이지 +24 위치)')
    S.dim(Fy(V.TUN_Y0, V.BZ), Fy(V.TUN_Y1, V.BZ), -6, f'터널 폭 {V.TUN_Y1 - V.TUN_Y0:.0f}')
    S.dim(Fy(V.TUN_Y1 + 4, V.BZ), Fy(V.TUN_Y1 + 4, V.TUN_Z1), 6, f'터널 높이 {V.TUN_Z1 - V.BZ:.0f}', horiz=False)
    S.label(ox + 75, oz - 22, '측면도 (실선: 접은 자세, 점선: 스테이지까지 편 자세)')
    # blade plan view
    bx, by, bs = 268, 222, 1.0
    k, p, m = part('Robot_Blade'); c, s2 = p['center'], p['size']
    S.rect(bx - 20 * bs, by + (c[1] - V.HAND_Y0 - s2[1] / 2) * bs, 40 * bs, s2[1] * bs, lw=.6)
    S.circ(bx, by, 50 * bs, lw=LW_H, ls=(0, (3, 1.5)))
    for dx in (-12, 12):
        S.rect(bx + (dx - 4) * bs, by + 16 * bs, 8 * bs, 8 * bs, lw=.4, fc='#333333')
    for xx, yy in ((32, 0), (-32, 14), (-32, -14)):
        S.circ(bx + xx * bs, by + yy * bs, 1.6 * bs, lw=.4)
    S.dim((bx - 20 * bs, by + 52 * bs), (bx + 20 * bs, by + 52 * bs), 4, '40 (핀 x = ±32 사이)')
    S.dim((bx + 54 * bs, by + (c[1] - V.HAND_Y0 - s2[1] / 2) * bs), (bx + 54 * bs, by + (c[1] - V.HAND_Y0 + s2[1] / 2) * bs), 4, f'{s2[1]:.0f}', horiz=False)
    S.text(bx, by - 62 * bs, '블레이드 평면 (캐리어 Ø100 점선, 진공 패드 2개, 리프트 핀 3개 위치)', 5.2, ha='center')
    calc = json.load(open(HERE.parent / 'cad' / 'calc_results.json')); rb, tn = calc['robot'], calc['tunnel']
    rows = [[k, f'{x:.0f}', f'{y:.0f}', f'{zs:.1f}', {'pins': '리프트 핀', 'ledge': '슬롯 레지'}[kind], f'{y - V.HAND_Y0:.0f}'] for k, (x, y, zs, kind) in V.RS.items()]
    S.table(30, 110, ['스테이션', 'x', 'y', '받침 높이', '주고받기', '진입'], [18, 16, 14, 18, 22, 14], rows)
    S.notes([f'트랙 이동질량 {rb["moving_mass_track"]:.1f} kg, 최장 {rb["longest_move_mm"]:.0f} mm를 {rb["longest_move_s"]:.1f} s: 가속 {rb["track_acc"]:.2f} m/s², 최대 {rb["track_vmax"]:.2f} m/s, 피크 {rb["track_F_peak"]:.1f} N.',
             f'블레이드 가속 (속도 50 %) {rb["blade_acc_50pct"]:.2f} m/s². 진공이 빠져도 미끄러지지 않으려면 μg = 4.9 m/s² 이하 → 속도 한계 {rb["slip_speed_limit_pct"]:.0f} % (E18).',
             f'터널 {tn["volume_L"]:.0f} L, N₂ 30 L/min: 시정수 {tn["tau_min"]:.1f} min, 시작 후 O₂ 100 ppm까지 {tn["start_to_100ppm_min"]:.0f} min.',
             f'도어 1회 열림 N₂ {tn["n2_per_door_opening_L"]:.0f} L (터널 +1 Pa, 슬릿 150 × 65, 3 s). 로트당 약 {tn["n2_per_lot_L"] / 1000:.1f} m³.',
             '스테이지는 핀 26 mm·블레이드 20 mm로 높여 받는다: 암이 다크필드 레이저(z 61) 위를 지나간다.',
             '이송 순서: 이동 → 도어 열림 확인 → 핀 상승 → 블레이드 진입 → 핀 하강(진공 ON) → 후퇴 → 도어 닫힘.'], x=172, y=110)
    S.save(pdf)


# ---------------------------------------------------------------- HB3-710 slit door (standard part, 7 sizes)
def sheet_slit(pdf, i):
    S = Sheet('HB3-710', '슬릿 도어 (표준품, 7종)', 'Slit door: polycarbonate plate in Al rim, pneumatic lift, reed-switch closed/open',
              '판: PC 4 t (대전방지) / 테: Al 6063', '테 흑색 아노다이징', '1:2', 7, i)
    sc = .5; ox, oy = 50, 170
    w, h = 150, 65
    S.rect(ox, oy, (w + 6) * sc, (h + 4) * sc, lw=.6)
    S.rect(ox - 4 * sc, oy - 2 * sc, (w + 14) * sc, (h + 8) * sc, lw=.3, ls=(0, (3, 1.5)))
    S.rect(ox + 3 * sc, oy + 2 * sc, w * sc, h * sc, lw=.25, fc='#e4f1ff')
    S.rect(ox + (w + 6) / 2 * sc - 30 * sc, oy - 34 * sc, 60 * sc, 22 * sc, lw=.5, fc='#555555')
    S.dim((ox + 3 * sc, oy + (h + 6) * sc), (ox + (w + 3) * sc, oy + (h + 6) * sc), 5, f'개구 {w}')
    S.dim((ox + (w + 10) * sc, oy + 2 * sc), (ox + (w + 10) * sc, oy + (h + 2) * sc), 5, f'{h}', horiz=False)
    S.leader((ox + (w + 6) / 2 * sc, oy - 23 * sc), (ox + 110, oy - 30), '공압 실린더 Ø16 행정 = 개구 높이 + 4, 위로 열림')
    S.label(ox + 40, oy - 34, '정면도 (A 모듈 도어)')
    rows = [['dLP', '로드 포트', '120 × 50', 'PC', '54'], ['dASRD / dAPL / dAGO', 'A 모듈 3곳', '150 × 65', 'PC', '69'],
            ['dPLv', '플라즈마 챔버 슬릿 밸브', '130 × 45', 'SUS + 석영 창, O-링', '49'], ['dB', '본더', '340 × 75', 'PC', '79'],
            ['dC', '오븐 장입문', '140 × 100', 'SUS, 내열 패킹', '104']]
    S.table(210, 230, ['신호', '위치', '개구', '판', '행정'], [36, 46, 24, 40, 14], rows)
    S.notes(['열림·닫힘은 리드 스위치 2개로 확인. 로봇은 "열림" 신호가 와야만 블레이드를 넣는다 (인터록).',
             '닫힘 확인 전에는 공정을 시작하지 않는다: SRD 회전, 플라즈마 배기, 오븐 승온 모두 도어 닫힘이 조건.',
             '플라즈마 챔버 밸브는 진공용 (O-링, 누설 < 1 × 10⁻⁵ Pa·m³/s), 석영 창으로 방전을 볼 수 있다.',
             '도어 판 PC는 표면저항 10⁶–10⁹ Ω (정전기 방지). 오븐 장입문은 SUS + 실리콘 패킹 (200 °C 이하에서만 열림).'], x=210, y=196)
    S.save(pdf)


# ---------------------------------------------------------------- HB3-800 prep module (A)
def sheet_prep(pdf, i):
    S = Sheet('HB3-800', '다이 준비 모듈 배치 (A)', 'Module A - SRD with lid, RF plasma chamber, goniometer, 3 slit doors, FFU',
              '프레임: Al 프로파일 20 / 판: PC 4 t', '—', '1:5', 1, i)
    sc = 1 / 5; ox, oy = 95, 200
    T = lambda x, y: (ox + (x - V.AX + 300) * sc, oy + y * sc)
    footprints(S, T, sc, lambda a, n, g: a.startswith('08_') and not n.startswith(('A_FFU', 'A_Exhaust', 'PL_Top_Plate', 'PL_RF_Match', 'A_Signal')), lw=.3)
    S.dim(T(V.AX - 300, 250), T(V.AX + 300, 250), 6, '600')
    S.dim(T(V.AX + 300, -240), T(V.AX + 300, 240), 8, '480', horiz=False)
    for n, (x, y, nm, dx, dy) in enumerate([(V.RS['SRD'][0], V.RS['SRD'][1], 'SRD + 덮개', -14, -16), (V.AX, V.RS['PL'][1], '플라즈마 챔버', 10, 22),
                                            (V.GONIO_NEEDLE[0], V.GONIO_NEEDLE[1], '고니오미터 (니들·백라이트·카메라)', 10, -14), (V.AX - 50, 200, '드라이 펌프', 12, 8)], 1):
        px, py = T(x, y); balloon(S, px, py, n, px + dx, py + dy)
    S.label(ox + 60, oy - 62, '평면도 (FFU·상판 생략)')
    rows = [['사전 세정', '덮개 닫힘 · DI 린스 120–300 s · N₂ 스핀 건조 1500–2500 rpm', '레시피'],
            ['배기·방전', '밸브 닫힘 · 10–60 Pa · RF 60–150 W · 40–120 s', '레시피'],
            ['수화', 'SRD DI 60–300 s', '레시피'], ['쿠폰 측정', '5 µL, 접촉각 ≤ 10° → 출하 (E09)', '고정']]
    S.table(250, 282, ['단계', '조건 (공정 범위)', '구분'], [24, 98, 14], rows)
    S.notes(['캐리어 1장(다이 9개 + 모니터 쿠폰)을 한 번에 처리하는 배치 모듈. 모든 스테이션은 리프트 핀 3개 (x = ±32).',
             'SRD: 척 Ø88이 로딩 높이(z 15)에서 받고, 덮개가 닫혀 잠긴 뒤 29 mm 내려가 돈다. 덮개는 끝나야 열린다.',
             '플라즈마: 밸브가 닫혀야 배기 시작. RF가 꺼지는 순간이 캐리어 Q-time의 시작.',
             '쿠폰은 캐리어 앞쪽 띠(y = −43)에 있어 니들·백라이트·카메라가 다이를 건드리지 않고 측정한다.',
             '배기 Ø80, FFU 하강류 0.3 m/s, 폐수는 SRD 볼에서 바닥 배수.'], x=250, y=282 - 5 * 4.6 - 14)
    S.save(pdf)


# ---------------------------------------------------------------- HB3-810 plasma chamber
def sheet_plasma(pdf, i):
    S = Sheet('HB3-810', 'RF 플라즈마 챔버', 'Parallel-plate RF (13.56 MHz) chamber with quartz windows and viewport slit valve',
              '몸체: SUS304 / 창: 석영 6 t / 전극: Al 6061', '전해 연마 (내면)', '1:2', 1, i)
    sc = .5; ox, oz = 40, 120
    px, py = V.AX, V.RS['PL'][1]
    F = lambda x, z: (ox + (x - px + 110) * sc, oz + (z + 80) * sc)
    for nm in ('PL_Bottom_Plate', 'PL_Top_Plate', 'PL_Front_Wall_Below_Slit', 'PL_Front_Wall_Band', 'PL_Front_Wall_Top_Band', 'PL_Front_Quartz_Window',
               'PL_Front_Wall_Slit_Jamb_L', 'PL_Front_Wall_Slit_Jamb_R', 'PL_Front_Window_Jamb_L', 'PL_Front_Window_Jamb_R', 'PL_RF_Match_Box'):
        k, p, m = part(nm); c, s2 = p['center'], p['size']
        S.rect(*F(c[0] - s2[0] / 2, c[2] - s2[2] / 2), s2[0] * sc, s2[2] * sc, lw=.5, fc='#e4f1ff' if 'Quartz' in nm else 'none')
    for nm in ('PL_Lower_Electrode_Pedestal', 'PL_Showerhead_Upper_Electrode', 'PL_Gas_Feed'):
        k, p, m = part(nm); b = p['base']; r = p['r']
        S.rect(*F(b[0] - r, b[2]), 2 * r * sc, p['h'] * sc, lw=.5, ls=(0, (3, 1.5)))
    S.rect(*F(px - 76, V.RS['PL'][2] + 1.4), 152 * sc, (42 - V.RS['PL'][2] - 1.4) * sc, lw=0, fc='#efe3ff')
    S.text(*F(px - 70, 20), '방전 영역 (갭 52)', 5.2, color='#6a3fd0')
    S.dim(F(px - 100, 120), F(px + 100, 120), 8, '200')
    S.dim(F(px + 100, -70), F(px + 100, 120), 8, '190', horiz=False)
    S.dim(F(px - 120, V.RS['PL'][2]), F(px - 120, 42), -6, '전극 갭 52', horiz=False)
    S.dim(F(px - 65, -20), F(px + 65, -20), -10, '슬릿 130 × 45 (밸브 행정 49)')
    S.label(ox + 55, oz - 8, '정면도 (앞판 투시, 점선: 전극)')
    S.notes(['평행판 RF 13.56 MHz, 상부 샤워헤드(Ø160)에 RF, 하부 페데스탈(Ø92) 접지. 갭 52 mm.',
             '배기 101 kPa → 20 Pa 약 150 s (드라이 펌프 1.5 m³/h, 챔버 7.6 L). 누설률 < 1 × 10⁻⁵ Pa·m³/s.',
             'N₂/O₂ = 16/4 sccm, 방전 중 압력 10–60 Pa. 100 Pa 넘으면 점화 실패 (E14) → 20 Pa로 재배기 후 재점화.',
             '석영 창 3개 (앞, 좌, 우)로 방전 확인. 앞 밸브에도 석영 창. 창 바깥에 UV 차단 PC 커버.',
             '리프트 핀 3개 (x = ±32, 행정 16)로 로봇과 주고받음. 핀은 접지, PEEK 팁.'], x=240, y=118)
    S.save(pdf)


# ---------------------------------------------------------------- HB3-820 SRD + goniometer
def sheet_srd(pdf, i):
    S = Sheet('HB3-820', 'SRD 덮개 · 고니오미터', 'Spin-rinse-dryer with lid and pins / goniometer for the monitor coupon',
              '볼: PP / 덮개: PC / 척: 알루미나', '—', '1:2', 1, i)
    sc = .5; ox, oz = 40, 150
    sx, sy, szs = V.RS['SRD'][:3]
    F = lambda x, z: (ox + (x - sx + 95) * sc, oz + (z + 80) * sc)
    k, p, m = part('SRD_Bowl'); b = p['base']
    S.rect(*F(b[0] - p['ro'], b[2]), (p['ro'] - p['ri']) * sc, p['h'] * sc, lw=.5); S.rect(*F(b[0] + p['ri'], b[2]), (p['ro'] - p['ri']) * sc, p['h'] * sc, lw=.5)
    for dz, ls in ((0, '-'), (V.SRD_DOWN, (0, (3, 1.5)))):
        S.rect(*F(sx - 44, szs - 8 + dz), 88 * sc, 8 * sc, lw=.5, ls=ls)
        S.rect(*F(sx - 50, szs + dz), 100 * sc, 1.3 * sc * 2, lw=.3, ls=ls, fc='#5b45e0' if dz else 'none')
    for dz, ls in ((70, '-'), (0, (0, (3, 1.5)))):
        S.rect(*F(sx - 86, dz), 172 * sc, 8 * sc, lw=.5, ls=ls)
    S.dim(F(sx + 100, szs), F(sx + 100, szs + V.SRD_DOWN), 6, '척 하강 29 (공정)', horiz=False)
    S.dim(F(sx - 100, 0), F(sx - 100, 70), -6, '덮개 상승 70 (로딩)', horiz=False)
    S.dim(F(sx - 80, b[2] + p['h']), F(sx + 80, b[2] + p['h']), 18, '볼 Ø160')
    S.label(ox + 45, oz - 4, 'SRD 단면 (실선: 로딩, 점선: 공정)')
    gx, gy = 272, 190; g = 1.0
    nx, ny = V.GONIO_NEEDLE
    S.rect(gx - 50 * g, gy, 100 * g, 1.3 * g, lw=.5, fc='#999999')
    S.rect(gx - 5 * g, gy + 1.3 * g, 10 * g, .75 * g * 2, lw=.4, fc='#8a7cf0')
    S.rect(gx - .6 * g, gy + 4.6 * g, 1.2 * g, 14 * g, lw=.5)
    S.ax.add_patch(mp.Ellipse((gx, gy + 3.4 * g), 6 * g, 2 * g, fill=False, lw=.4))
    S.rect(gx - 78 * g, gy - 12 * g, 6 * g, 40 * g, lw=.5)
    S.rect(gx + 75 * g, gy - 5 * g, 30 * g, 26 * g, lw=.5)
    S.line([gx - 72 * g, gx + 75 * g], [gy + 2.3 * g] * 2, LW_T, ls=(0, (6, 2)), c='#1a4db3')
    S.text(gx - 75 * g, gy - 16 * g, '백라이트 LED', 5.2, ha='center'); S.text(gx + 90 * g, gy - 9 * g, '측면 카메라', 5.2, ha='center')
    S.text(gx, gy + 22 * g, '니들 Ø1.2 (토출 높이 3.2)', 5.2, ha='center')
    S.label(gx, gy - 24 * g, '고니오미터 광축 (y = −103, 쿠폰 앞 띠)')
    S.notes(['SRD 척은 속이 찬 원판이라 블레이드와 겹친다 → 리프트 핀 3개(행정 16)로 주고받는다.',
             '덮개 인터록: 닫혀 잠긴 뒤에만 회전·물·N₂. 끝나면 척을 올리기 전에 덮개를 연다.',
             '건조 회전수 1500–2500 rpm. 낮으면 수분 센서 감지 (E10) → N₂ 30 s 연장, 높으면 2500 rpm 제한 (E12).',
             '접촉각: 5 µL, 측면 영상에서 원호 맞춤 후 양쪽 접선 평균. ≤ 10° 합격 → 로봇 출하 허가.',
             '측정한 쿠폰 자리는 젖으므로 본딩하지 않는다 (모니터 전용). 재활성화 때 다른 자리를 잰다.'], x=230, y=118)
    S.save(pdf)


# ---------------------------------------------------------------- HB3-900 oven
def sheet_oven(pdf, i):
    S = Sheet('HB3-900', 'N₂ 일괄 열처리 오븐 (C)', 'Module C - 5-slot cassette with ledges, load door to the tunnel, quartz side window',
              '라이너: SUS304 / 카세트: SUS', '—', '1:4', 1, i)
    sc = .25; ox, oz = 50, 100
    F = lambda y, z: (ox + (y + 200) * sc, oz + (z - V.BZ) * sc)   # side view y-z (door on the left)
    for nm in ('Oven_Floor', 'Oven_Roof', 'Oven_Back_Wall', 'Oven_Cassette_Base', 'Oven_Front_Wall_Below', 'Oven_Front_Wall_Above'):
        k, p, m = part(nm); c, s2 = p['center'], p['size']
        S.rect(*F(c[1] - s2[1] / 2, c[2] - s2[2] / 2), s2[1] * sc, s2[2] * sc, lw=.5)
    for z in V.OVEN_SLOTS:
        S.rect(*F(-50, z), 100 * sc, 1.2, lw=.3, fc='#999999' if z < V.OVEN_SLOTS[-1] else '#5b45e0')
    S.dim(F(-200, 300), F(200, 300), 6, '400')
    S.dim(F(205, V.BZ), F(205, V.BZ + 400), 6, '400', horiz=False)
    S.dim(F(-70, V.OVEN_SLOTS[0]), F(-70, V.OVEN_SLOTS[1]), -6, '슬롯 피치 15', horiz=False)
    S.label(ox + 50, oz - 4, '측단면 (왼쪽 장입문, 보라: 이번 로트 슬롯 5)')
    calc = json.load(open(HERE.parent / 'cad' / 'calc_results.json'))
    ts = calc['temp_series']; gx, gy, gw, gh = 250, 150, 140, 60
    S.rect(gx, gy, gw, gh, lw=.4); tmax = ts[-1]['min']
    S.line([gx + t['min'] / tmax * gw for t in ts], [gy + t['T'] / 340 * gh for t in ts], .7, c='#c9772e')
    S.line([gx, gx + gw], [gy + 320 / 340 * gh] * 2, .4, ls=(0, (3, 2)), c='#c62828')
    S.text(gx + gw, gy + 320 / 340 * gh + 1.5, '320 °C 차단 (E06)', 5, ha='right', color='#c62828')
    S.text(gx, gy - 5, '0 min', 5); S.text(gx + gw, gy - 5, f'{tmax:.0f} min', 5, ha='right')
    S.text(gx + gw / 2, gy + gh + 3, '기본 레시피: 5 °C/min → 300 °C 120 min → 냉각', 5.4, ha='center')
    th = calc['thermal']
    S.notes([f"웨이퍼 5장 일괄. 히터 1 kW, 손실 {th['Q_loss']:.0f} W @300 °C, 열용량 {th['C']:.0f} J/K. 오버슈트 {calc['temp']['overshoot_C']:.2f} °C.",
             '공정 범위: 250–320 °C, 2–10 °C/min, 60–240 min, N₂ 10–40 L/min (레시피 화면에서 입력).',
             '320 °C 소프트웨어 차단 (E06) + 330 °C 열퓨즈. 승온 > 10 °C/min은 10으로 제한 (E16).',
             'O₂ > 50 ppm이면 승온 보류, N₂ 20 L/min 15분 퍼지 (E17). 장입문은 200 °C 이하에서만 열림.',
             '카세트는 기둥 6개 + 슬롯 레지: 로봇 블레이드(40 폭)가 레지 사이로 들어가 내려놓는다.'], x=240, y=118)
    S.save(pdf)


# ---------------------------------------------------------------- HB3-1000 load port
def sheet_lp(pdf, i):
    S = Sheet('HB3-1000', '로드 포트 (LP)', 'Load port: operator side door, single-slot cassette with ledges, RFID',
              '프레임: Al 프로파일 14 / 판: PC', '—', '1:2', 1, i)
    sc = .5; ox, oy = 80, 200
    T = lambda x, y: (ox + (x - V.LPX + 80) * sc, oy + (y + 150) * sc)
    footprints(S, T, sc, lambda a, n, g: a.startswith('10_') and not n.startswith('LP_Roof'), lw=.35)
    S.circ(*T(V.LPX, -150), 50 * sc, lw=LW_H, ls=(0, (3, 1.5)))
    S.dim(T(V.LPX - 75, -30), T(V.LPX + 75, -30), 6, '150')
    S.label(ox + 40, oy - 62, '평면도 (지붕 생략, 점선: 캐리어 Ø100)')
    S.notes(['작업자는 왼쪽 옆문으로만 캐리어를 넣는다. 옆문이 열려 있으면 LP 슬릿(로봇 쪽)은 열리지 않는다 (상호 배제).',
             '슬롯 레지 높이 z 20, 블레이드는 레지 사이로 6 mm 아래에서 들어와 12 mm 들어 올린다.',
             'RFID로 캐리어 번호·로트를 읽어 셀 컨트롤러에 등록 (레시피 자동 선택).',
             'N₂ 퍼지: 옆문을 닫은 뒤 2분 퍼지 후 로봇 접근 허가.'], x=230, y=118)
    S.save(pdf)


# ================================================================ assemble
def main():
    from pypdf import PdfReader, PdfWriter
    import io
    new = HERE / '_v3_new.pdf'
    builders = [sheet_cell, sheet_robot, sheet_slit, sheet_bonder_ga, sheet_base, sheet_flipper, sheet_pad, sheet_beam, sheet_collet,
                sheet_prep, sheet_plasma, sheet_srd, sheet_oven, sheet_lp]
    with PdfPages(new) as pdf:
        for k, b in enumerate(builders):
            b(pdf, k + 1)
    old = PdfReader(HERE / 'HB-EDU_v2_2D_DFM_drawings.pdf')
    keep = [2, 4, 5, 7, 8, 11]      # v2 sheets still valid: pillar 401, X carriage / Z slide 403, head 406, Y/X carriage 501/502, probe 503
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
