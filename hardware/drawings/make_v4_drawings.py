"""HB-EDU v4 2D drawings (A3, KS B ISO style title block) for the three-tool training cell (Issue #22).

New sheets are drawn here with matplotlib in true millimetres; the unchanged v2 part sheets are taken from
HB-EDU_v2_2D_DFM_drawings.pdf and stamped "v4 변경 없음". Output: HB-EDU_v4_2D_DFM_drawings.pdf

    python3 make_v4_drawings.py
"""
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
import hbedu_v4_cad as V  # noqa: E402

for f in fm.findSystemFonts():
    if 'NotoSansCJK' in f and ('Regular' in f or 'Medium' in f or 'Bold' in f):
        fm.fontManager.addfont(f)
plt.rcParams['font.family'] = ['Noto Sans CJK KR', 'Noto Sans CJK JP', 'DejaVu Sans']
plt.rcParams['pdf.fonttype'] = 3      # Type 3 subsets embed the CJK glyphs in every viewer

W, H = 420.0, 297.0
LW_V, LW_T, LW_H = 0.7, 0.25, 0.35          # visible, thin (dims), hidden/centre (pt)
DATE = '2026-12-03'
TOTAL = 16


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
        ax.text(x0 + 150, y0 + 39, f'시트 {sheet_i} / {TOTAL}   개정 C', fontsize=5.8, ha='center', va='center')
        rows = [('프로젝트', 'HB-EDU v4 하이브리드 본딩 실습 셀 (공정 분리형)', '투상법', '3각법'),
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


# ---------------------------------------------------------------- HB4-000 cell layout
def sheet_cell(pdf, i):
    S = Sheet('HB4-000', '실습 셀 배치도 (v4, 공정 분리형)', 'Training cell layout - A die-prep station, B flip-chip bonder, C batch oven',
              '—', '—', '1:8', 1, i)
    sc = 1 / 8; ox, oy = 205, 205
    T = lambda x, y: (ox + x * sc, oy + y * sc)
    zones = [('A 다이 준비 (배치)', V.AX - 320, -230, 820, 460, '#fff3e6'), ('B 플립칩 본더 (다이 1개씩)', -320, -260, 640, 520, '#e8f1ff'),
             ('C 일괄 오븐 (웨이퍼 5장)', V.CX - 380, -200, 580, 400, '#fdeaea')]
    for nm, x, y, w, h, fc in zones:
        S.rect(*T(x, y), w * sc, h * sc, lw=0, fc=fc)
        S.text(T(x, y + h)[0] + 1, T(x, y + h)[1] + 1.5, nm, 5.6, weight='bold', color='#444')
    footprints(S, T, sc, lambda a, n, g: not n.startswith(('Lab_Bench_Leg', 'Isolator', 'Profile_Top', 'Profile_Bottom', 'HEPA', 'FFU', 'Prep_Hood_Top', 'Ionizer', 'Cable')) and g not in ('gantry', 'carriage', 'head', 'probe'), lw=.25)
    # material flow arrows
    def arrow(p, q, txt, dy=0):
        a, b = T(*p), T(*q)
        S.ax.annotate('', b, a, arrowprops=dict(arrowstyle='-|>', lw=.9, color='#5b45e0', mutation_scale=7))
        S.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 2 + dy, txt, 5.4, ha='center', color='#5b45e0', weight='bold')
    arrow((V.AX + 230, -300), (V.CAR[0], -300), '① 캐리어 N₂ 포드 (다이 9개, Q-time 진행 중)', -8)
    arrow((180, -300), (V.CX - 40, -300), '② 웨이퍼 N₂ 포드 → 오븐 슬롯', -8)
    S.dim(T(-1350, 310), T(1350, 310), 6, '실험대 2700')
    S.label(ox + 5, oy + 360 * sc + 14, '셀 평면도 (덮개·FFU 생략)')
    rows = [['A', '다이 준비 장비', 'SRD 사전 세정 → RF 플라즈마(진공, N₂/O₂) → 수화·건조 → 모니터 쿠폰 접촉각', '캐리어 1장 = 13 min'],
            ['B', '플립칩 본더', '인덱서 → 베르누이 플립 → 다이 면 검사 → 정렬 → 접합 → IR', '다이 1개 = 33 s'],
            ['C', '일괄 오븐', 'N₂ 퍼지 → 5 °C/min → 300 °C 120 min → 냉각', '5장 = 4.3 h'],
            ['—', 'N₂ 포드 2개', '캐리어(A→B), 웨이퍼(B→C). 작업자가 운반, O₂ < 500 ppm', '이송 2 min']]
    S.table(30, 112, ['장비', '이름', '하는 일', '시간'], [10, 26, 112, 26], rows)
    S.notes(['산업 D2W 하이브리드 본딩처럼 공정을 장비별로 나눔: 활성화·수화와 열처리는 배치, 본딩만 다이 1개씩.',
             '본더 안에는 물·플라즈마·열원이 없음 → 정렬 스테이지는 실온·건조 상태로 유지.',
             '접촉각은 같은 플라즈마 회차의 모니터 쿠폰에서만 측정 (제품 다이는 적시지 않음). ≤ 10°일 때 캐리어 출하.',
             'Q-time은 캐리어 단위: 플라즈마 끝 → 마지막 다이 접합 ≤ 60 min (계산 14 min, 여유 46 min).',
             '병목은 오븐 (웨이퍼당 51 min). 본더 1대가 하루 웨이퍼 ~110장, 오븐 1대는 ~28장 → 오븐 2~4대 또는 배치 확대.'], x=210, y=112)
    S.save(pdf)


# ---------------------------------------------------------------- HB4-100 bonder GA
def sheet_bonder_ga(pdf, i):
    S = Sheet('HB4-100', '플립칩 본더 조립도 (B)', 'Tool B general arrangement - die supply, flipper, inspection, alignment, bond',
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
    elevations(S, F, sc, lambda a, n, g: inB(a, n, g) and not n.startswith(('PC_', 'Door', 'Carrier_Load', 'HMI')), lw=.25)
    S.label(fx, fz + 600 * sc + 6, '정면도 (앞문 생략)')
    S.dim(F(-270, 340), F(270, 340), 30, '빔 스팬 540 (기둥 중심)')
    rows = [['1', '캐리어 인덱서 (XY, 피치 24)', 'HB4-301', '신규'], ['2', '베르누이 플리퍼', 'HB4-301/302', '신규'],
            ['3', '다크필드 다이 면 카메라', 'HB2-*', '위치 이동'], ['4', '정렬 스테이지·프로브', 'HB2-501/502/503', '변경 없음'],
            ['5', '불량함 50 × 50 × 30', '구매품', '신규'], ['—', '갠트리 빔 580 × 50 × 60', 'HB4-402', '길이 변경'],
            ['—', '갠트리 기둥 40 × 60 × 288', 'HB2-401', '변경 없음'], ['—', '뒷면 진공 콜릿 18 × 18', 'HB4-407', '신규'],
            ['—', '그라나이트 640 × 520 × 50', 'HB4-101', '신규']]
    S.table(250, 282, ['번호', '품명', '도면', 'v4'], [10, 80, 28, 16], rows)
    S.notes(['본더는 집기·뒤집기·정렬·접합·IR 검사만 한다. 세정·플라즈마·열처리 없음 (A, C 장비가 담당).',
             '다이는 캐리어 위에 얼굴(활성면)을 위로 둔 채 들어온다. 플리퍼가 공기막(0.3 mm)으로 활성면을',
             '   띄워 잡고 뒤집으며, 헤드는 다이 뒷면만 진공으로 잡는다 → 활성면에 닿는 부품은 가장자리 핀뿐.',
             '대상 웨이퍼 3 × 3 자리(피치 24)는 스테이지가 헤드 아래로 옮긴다. 헤드는 항상 스테이지 중심에서 접합.',
             '모든 이동 경로(PICK, DIE_INSPECT, ALIGN, BOND, IR, REJECT) 충돌 검사 0쌍.'], x=250, y=96)
    S.save(pdf)


# ---------------------------------------------------------------- HB4-101 granite
def sheet_base(pdf, i):
    S = Sheet('HB4-101', '본더 그라나이트 베이스 (v4)', 'Bonder granite base 640 × 520 × 50, insert layout',
              '흑색 화강암 (Zimbabwe black)', '래핑 상면', '1:4', 1, i)
    sc = .25; ox, oy = 40, 140
    T = lambda x, y: (ox + (x + 320) * sc, oy + (y + 260) * sc)
    S.rect(*T(-320, -260), 640 * sc, 520 * sc)
    for x in (-270, 270):
        for y in range(-200, 201, 50):
            S.circ(*T(x, y), .8, lw=.3)
        for y in (-210, 210):
            S.circ(*T(x, y), 2.5 * 1.25, lw=.35, cross=True)
    for nm in ('Indexer_Base', 'DarkField_Base', 'Reject_Bin', 'Flipper_Post'):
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
             '관통 구멍 없음: 배수·배기·가스 라인이 본더에 없다 (v3의 구멍 4개 삭제).',
             '인덱서·플리퍼 기둥·다크필드·불량함·스테이지 장착 인서트는 각 부품 도면 참조.',
             '아이솔레이터 4개 (±270, ±210). 판재 규격 700 × 600에서 가공.'], x=240, y=118)
    S.save(pdf)


# ---------------------------------------------------------------- HB4-301 indexer + flipper assembly
def sheet_flipper(pdf, i):
    S = Sheet('HB4-301', '캐리어 인덱서 · 베르누이 플리퍼 조립', 'Carrier indexer and Bernoulli flipper - pick pose / hand-over pose',
              '암: Al 6061-T6 / 허브: Al / 축: SUS303', '흑색 아노다이징', '1:1 (그림 1.2배)', 1, i)
    sc = 1.2; ox, oz = 25, 160
    F = lambda x, z: (ox + (x + 225) * sc, oz + z * sc)
    # front view x-z, pick pose (solid) and hand-over pose (dash)
    for nm in ('Indexer_Base', 'Indexer_XY_Table'):
        x0, y0, w, h, z0, d = box_xy(nm); S.rect(*F(x0, z0), w * sc, d * sc)
    k, p, m = part('Carrier_Vacuum_Chuck'); S.rect(*F(p['base'][0] - p['r'], p['base'][2]), 2 * p['r'] * sc, p['h'] * sc)
    S.rect(*F(V.CAR[0] - 50, V.CAR_TOP), 100 * sc, V.WT_WAFER * sc * 4, fc='#999999', lw=.3)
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
             '인덱서 XY 테이블이 다음 다이 자리(피치 24)를 픽 위치로 보낸다. 캐리어 진공 −70 kPa.',
             '베르누이 패드: 공기 12 L/min, 다이 면과 비접촉. 활성면 오염 경로는 가장자리 핀(PEEK)뿐.',
             '충돌 검사: 회전하는 플리퍼 표면점 vs 고정 부품 0쌍 (hbedu_collision_check.py).'], x=240, y=118)
    S.save(pdf)


# ---------------------------------------------------------------- HB4-302 Bernoulli pad
def sheet_pad(pdf, i):
    S = Sheet('HB4-302', '베르누이 패드 · 가장자리 핀', 'Bernoulli pad D24 x 4 with radial nozzle, 4 PEEK edge pins',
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


# ---------------------------------------------------------------- HB4-402 beam
def sheet_beam(pdf, i):
    S = Sheet('HB4-402', '갠트리 빔 (v4)', 'Gantry beam 580 × 50 × 60, 4 rear pockets 105 × 40 × 25',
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
    S.notes(['v3 빔(840 × 80 × 90)에서 v4는 본더가 작아져 580 × 50 × 60 (기둥 중심 540).',
             '정적 처짐 2.3 µm (요구 < 5 µm), 수직 / 수평 고유진동수 353 / 236 Hz (요구 > 150 Hz).',
             '정면(D) X 가이드 장착면 평면도 0.02, 하면 E에 대한 직각도 0.02.',
             '[DFM] 배면 포켓 4개 105 × 40 깊이 25 — 질량 3.6 kg. Y 모터 피크 5.3 N/축.'], x=240, y=118)
    S.save(pdf)


# ---------------------------------------------------------------- HB4-407 back-side vacuum collet
def sheet_collet(pdf, i):
    S = Sheet('HB4-407', '뒷면 진공 콜릿 (20 mm 다이용)', 'Back-side vacuum collet 18 × 18 × 6, bowing pocket 15 um',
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
    S.notes(['v4는 다이 뒷면만 잡는다 (v2 보잉 척 22 × 22 → 18 × 18로 줄여 플리퍼 가장자리 핀과 간섭 없음).',
             '흡착면 평면도 0.002, 오목량 15 ± 2 µm: 접합 때 가운데가 먼저 닿는 본드 웨이브(bond wave) 시작.',
             '진공 −80 kPa에서 다이 고정, 접합 후 N₂ 블로우 0.2 s로 이탈.'], x=240, y=118)
    S.save(pdf)


# ---------------------------------------------------------------- HB4-800 prep station
def sheet_prep(pdf, i):
    S = Sheet('HB4-800', '다이 준비 장비 배치 (A)', 'Tool A die-prep station - SRD, RF plasma chamber, goniometer, N2 pod',
              '—', '—', '1:5', 1, i)
    sc = 1 / 5; ox, oy = 125, 200
    T = lambda x, y: (ox + (x - V.AX) * sc, oy + y * sc)
    footprints(S, T, sc, lambda a, n, g: a.startswith('08_') or (a.startswith('10_') and g == 'pod'), lw=.3)
    S.dim(T(V.AX - 310, 220), T(V.AX + 310, 220), 6, '620 (베이스판)')
    for n, (x, y, nm, dx, dy) in enumerate([(V.AX - 170, -20, 'SRD (스핀 린스 건조기)', -14, -16), (V.AX + 60, 20, 'RF 플라즈마 챔버 (진공)', 10, 22),
                                            (V.GONIO[0], V.GONIO[1], '탁상 접촉각 측정기', 10, -14), (V.AX + 230, 120, 'N₂ 캐리어 포드', 12, 12),
                                            (V.AX + 100, 270, '진공 펌프', 12, 10)], 1):
        px, py = T(x, y); balloon(S, px, py, n, px + dx, py + dy)
    S.label(ox, oy - 62, '평면도 (후드 상판 생략)')
    rows = [['사전 세정', 'SRD: DI 린스 120 s + N₂ 스핀 건조 60 s', '180 s'], ['배기', '챔버 → 20 Pa', '180 s'],
            ['플라즈마', 'RF 13.56 MHz 100 W, N₂/O₂, 60 s', '60 s'], ['벤트', 'N₂로 대기압 복귀', '60 s'],
            ['수화', 'SRD: DI 린스 120 s + 스핀 건조 60 s', '180 s'], ['쿠폰 측정', 'DI 2 µL 액적, 3점 평균 ≤ 10°', '120 s']]
    S.table(250, 282, ['단계', '조건', '시간'], [24, 92, 18], rows)
    S.notes(['캐리어 1장(다이 9개)과 모니터 쿠폰 1개를 같은 회차로 처리하는 배치 장비.',
             '플라즈마 끝 시각이 캐리어 Q-time의 시작. 쿠폰 접촉각 > 10°면 E09: 캐리어 보류, 재활성화.',
             '물(SRD)과 플라즈마는 이 장비 안에서만 쓴다: 배기 덕트 Ø90, 후드 면속도 ≥ 0.4 m/s.',
             '출하: 캐리어를 N₂ 포드에 넣고 퍼지 (O₂ < 500 ppm) 후 본더로 운반.'], x=250, y=246 - 6 * 4.6 - 20)
    S.save(pdf)


# ---------------------------------------------------------------- HB4-900 oven
def sheet_oven(pdf, i):
    S = Sheet('HB4-900', 'N₂ 일괄 열처리 오븐 (C)', 'Tool C batch anneal oven - 5-slot cassette, 300 C, N2',
              '라이너: SUS304 / 카세트: Al 6061', '—', '1:4', 1, i)
    sc = .25; ox, oz = 60, 110
    F = lambda x, z: (ox + (x - V.CX + 190) * sc, oz + (z - V.BENCH_Z) * sc)
    for nm in ('Oven_Body', 'Oven_Wafer_Cassette_5slot', 'Oven_Control_Panel'):
        x0, y0, w, h, z0, d = box_xy(nm); S.rect(*F(x0, z0), w * sc, d * sc, lw=.5 if nm == 'Oven_Body' else .35)
    for k in range(5):
        S.rect(*F(V.CX - 90, V.BENCH_Z + 60 + 15 * k), 100 * sc, .8, lw=.3, fc='#999999')
    S.dim(F(V.CX - 190, V.BENCH_Z + 330), F(V.CX + 190, V.BENCH_Z + 330), 6, '380')
    S.dim(F(V.CX + 190, V.BENCH_Z), F(V.CX + 190, V.BENCH_Z + 330), 6, '330', horiz=False)
    S.dim(F(V.CX - 130, V.BENCH_Z + 60), F(V.CX - 130, V.BENCH_Z + 120), -6, '슬롯 피치 15', horiz=False)
    S.label(ox + 48, oz - 4, '정면 단면 (문 열림)')
    import json
    calc = json.load(open(HERE.parent / 'cad' / 'calc_results.json'))
    ts = calc['temp_series']
    gx, gy, gw, gh = 250, 150, 140, 60
    S.rect(gx, gy, gw, gh, lw=.4)
    tmax = ts[-1]['min']
    S.line([gx + t['min'] / tmax * gw for t in ts], [gy + t['T'] / 340 * gh for t in ts], .7, c='#c9772e')
    S.line([gx, gx + gw], [gy + 320 / 340 * gh] * 2, .4, ls=(0, (3, 2)), c='#c62828')
    S.text(gx + gw, gy + 320 / 340 * gh + 1.5, '320 °C 차단', 5, ha='right', color='#c62828')
    S.text(gx, gy - 5, f'0 min', 5); S.text(gx + gw, gy - 5, f'{tmax:.0f} min', 5, ha='right')
    S.text(gx + gw / 2, gy + gh + 3, '온도 프로파일 (hbedu_v4_calc.py): 5 °C/min → 300 °C 120 min → 냉각', 5.4, ha='center')
    th = calc['thermal']
    S.notes([f"웨이퍼 5장 일괄. 히터 1 kW, 손실 {th['Q_loss']:.0f} W @300 °C, 열용량 {th['C']:.0f} J/K, 승온 필요 {th['P_ramp']:.0f} W.",
             f"PID + 램프 피드포워드: 오버슈트 {calc['temp']['overshoot_C']:.2f} °C. 320 °C 소프트웨어 차단, 330 °C 열퓨즈.",
             'N₂ 퍼지 5 L/min (O₂ < 100 ppm에서 승온 시작), 문 인터록, 배기 Ø50.',
             '열원이 본더 밖에 있어 정렬 스테이지의 열 드리프트 요인이 사라진다 (v3의 차폐벽·수냉 불필요).'], x=240, y=118)
    S.save(pdf)


# ---------------------------------------------------------------- HB4-1000 N2 pod
def sheet_pod(pdf, i):
    S = Sheet('HB4-1000', 'N₂ 이송 포드 (캐리어 · 웨이퍼 공용)', 'N2-purged transfer pod 140 × 140 × 36 for one 100 mm carrier or wafer',
              '몸체: Al 6061 / 뚜껑: PC (대전방지)', '흑색 아노다이징', '1:1', 2, i)
    sc = 1.0; ox, oy = 50, 140
    S.rect(ox, oy, 140, 140)
    S.circ(ox + 70, oy + 70, 51, lw=LW_H, ls=(0, (3, 1.5)))
    for a in (90, 210, 330):
        S.circ(ox + 70 + 53 * np.cos(np.radians(a)), oy + 70 + 53 * np.sin(np.radians(a)), 2, lw=.4)
    S.circ(ox + 130, oy + 10, 5, lw=.5, cross=True)
    S.dim((ox, oy + 140), (ox + 140, oy + 140), 6, '140')
    S.dim((ox + 140, oy), (ox + 140, oy + 140), 6, '140', horiz=False)
    S.leader((ox + 130, oy + 10), (ox + 160, oy - 8), 'N₂ 체크 밸브 (퍼지 1 L/min, 10 s)')
    S.leader((ox + 70 + 53 * np.cos(np.radians(90)), oy + 70 + 53), (ox + 160, oy + 120), 'PEEK 가장자리 받침 3개 (웨이퍼 가장자리만 접촉)')
    S.label(ox + 70, oy - 4, '평면도 (뚜껑 생략)')
    S.notes(['A→B는 캐리어(다이 9개, 활성면 위), B→C는 접합된 웨이퍼를 담는다. 같은 포드 2개 운용.',
             '포드 안 O₂ < 500 ppm, 습도 유지: 수화된 표면이 마르거나 오염되지 않게 한다.',
             '포드에 로트 바코드: 셀 컨트롤러가 Q-time과 위치(A/B/C)를 추적 (MES 흉내).',
             '작업자 운반 2 min. 본더·오븐 앞에는 포드 거치대.'], x=240, y=118)
    S.save(pdf)


# ================================================================ assemble
def main():
    from pypdf import PdfReader, PdfWriter
    import io
    new = HERE / '_v4_new.pdf'
    builders = [sheet_cell, sheet_bonder_ga, sheet_base, sheet_flipper, sheet_pad, sheet_beam, sheet_collet, sheet_prep, sheet_oven, sheet_pod]
    with PdfPages(new) as pdf:
        for k, b in enumerate(builders):
            b(pdf, k + 1)
    old = PdfReader(HERE / 'HB-EDU_v2_2D_DFM_drawings.pdf')
    keep = [2, 4, 5, 7, 8, 11]      # v2 sheets still valid in v4: pillar 401, X carriage / Z slide 403, head 406, Y/X carriage 501/502, probe 503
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
        ax.text(W - 75, H - 15.2, f'v4 변경 없음 · 도면 세트 시트 {n0 + j + 1} / {TOTAL}', fontsize=6.6, color='#1a4db3', va='center', weight='bold')
        ax.text(W - 75, H - 19.6, '(제목란의 시트 번호는 v2 기준)', fontsize=4.8, color='#1a4db3', va='center')
        fig.savefig(buf, format='pdf', transparent=True); plt.close(fig); buf.seek(0)
        pg.merge_page(PdfReader(buf).pages[0]); w.add_page(pg)
    out = HERE / 'HB-EDU_v4_2D_DFM_drawings.pdf'
    with open(out, 'wb') as f:
        w.write(f)
    new.unlink()
    print(out.name, len(w.pages), 'sheets')


if __name__ == '__main__':
    main()
