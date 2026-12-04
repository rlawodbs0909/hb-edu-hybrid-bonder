# HB-EDU v2 — 교육용 하이브리드 본딩(D2W) 다이본더

UNIST 반도체 패키징 PBL 기말 프로젝트. Cu/SiO₂ 다이-투-웨이퍼 하이브리드 본딩을 학부 실습실에서 **보고, 바꿔 보고, 실패해 보는** 데스크톱 본더의 하드웨어 설계, 제어 소스 코드, 디지털 트윈 시뮬레이션을 한 저장소에 담았습니다.

| 산출물 | 위치 | 확인 방법 |
|---|---|---|
| 3D CAD (128 바디, STEP/STL/Fusion 360) | `hardware/cad/` | `python hbedu_v2_cad.py out/` → 충돌 검사 0쌍 |
| 2D DFM 도면 13매 (A3, 3각법, GD&T) | `hardware/drawings/` | PDF |
| 배선도·핀맵 | `hardware/wiring/` | `wiring.md`, `circuit.jpg` |
| 비전·제어·시퀀서 (Python) | `software/hbedu/` | `pytest` 19개 통과 |
| 실시간 펌웨어 (C, Cortex-M7) | `firmware/` | `make test` 16개 통과 |
| 디지털 트윈 HMI (3D + 고장 주입 + 음성 설명) | `simulation/hb-edu-digital-twin.html` | 브라우저에서 열기 |
| 시뮬레이션 영상 (자막, 내레이션 대본) | `simulation/video/` | MP4 / SRT |
| 트러블슈팅 로그 | `docs/TROUBLESHOOTING.md` | Issue 번호와 커밋 연결 |

![collision-free wafer transfer](hardware/cad/preview_wafer_transfer.png)

## 1. 장비 개요

기존 교육용 장비는 솔더 범프 TC 본딩(온도·하중·시간)을 다룹니다. 하이브리드 본딩의 수율은 **표면 청정도, 활성화 후 경과 시간(Q-time), 서브마이크론 정렬, 접합 후 어닐**이 결정하므로, HB-EDU는 이 변수를 학생이 직접 조절하고 측정하도록 만들었습니다.

- **구조**: 그라나이트 베이스 위 XYZ 갠트리(Y 리니어 모터 ×2, X 리니어 모터, Z 스테퍼+볼스크루). 본드 헤드(VCM, 20 N 로드셀, 짐벌, 보잉 척)가 다이를 **픽업부터 어닐 챔버까지 한 번도 놓지 않고** 위로 향한 스테이션 위로 옮깁니다.
- **스테이션**: 엣지 지지 트레이 → 상향 다크필드 → N₂ 대기압 플라즈마 → DI 수화·N₂ 건조 → 접촉각 → 듀얼 비전 정렬(XYθ + 피에조) 위 100 mm 웨이퍼 → 센터 개시 본딩 → X 캐리지 IR 카메라 → 웨이퍼 엣지 그리퍼 → 내장 어닐 챔버(슬라이드 덮개, N₂, 300 °C).
- **청정**: HEPA FFU 하강 층류 + 이오나이저, 폴리카보네이트 인클로저, 도어 인터록.

| KPI | 목표 | 설계·시뮬레이션 결과 | 근거 |
|---|---|---|---|
| 정렬 정확도 (3σ) | ≤ 0.5 µm | 0.61 µm (EWMA 학습) → 0.42 µm (개선 예산) | `hbedu_v2_calc.py` 몬테카를로 20만 회 |
| 접합 하중 | 0.1–20 N, ±1 % | 2 N에서 오버슈트 0.23–0.30 %, σ 0.002 N, 정착 0.39 s | `control.simulate_force`, `test_fw.c` |
| 어닐 온도 | 300 °C ±1 °C | 오버슈트 0.16–0.18 °C, 과열 차단 320 °C (열퓨즈 330 °C) | `control.simulate_anneal`, `test_fw.c` |
| 빔 처짐 / 고유진동수 | < 5 µm / > 150 Hz | 2.1 µm / 243 Hz | 구조 해석 |
| 사이클 타임 | < 5 min/die | 160 s, Q-time 90 s (한계 120 s) | 사이클 표 |

## 2. 시스템 아키텍처

```
 PC (Python, software/hbedu)                    MCU (Cortex-M7, firmware/)              하드와이어
 ┌───────────────────────────────┐   USB CDC   ┌──────────────────────────────┐   ┌──────────────────┐
 │ sequencer.py  상태 머신·에러   │◀──────────▶│ force_loop_step   1 kHz PI+FF │   │ E-stop 체인       │
 │ vision.py     NCC·서브픽셀·아핀 │  set-point │ thermal_step      100 Hz PID  │   │ 안전 릴레이        │
 │ control.py    정렬 EWMA 학습   │  telemetry │ safety_poll  인터록·워치독     │──▶│ 모터·히터 전원 차단 │
 │ twin.py       디지털 트윈       │            └──────────────────────────────┘   └──────────────────┘
 └───────────────────────────────┘                 │ADS1256 │AD8495 │DAC→OPA548 │SSR
                                                  로드셀    K-TC    VCM 코일     200 W 히터
```

설계 원칙은 세 가지입니다.
1. **PC가 멈춰도 위험하지 않다**: 힘·온도 루프와 인터록은 MCU에, 비상정지는 소프트웨어와 무관한 안전 릴레이에 있습니다.
2. **공정 이탈과 장비 이상을 구분한다**: 파티클·Q-time·정렬은 자동 재작업(REWORK), 하중·과열·E-stop은 안전 정지(FAULT), 도어는 일시 정지(HOLD).
3. **같은 모델로 설계·검증·교육한다**: CAD 좌표, 제어 상수, 고장 코드가 CAD 스크립트·Python·C·HMI에서 같은 값을 씁니다.

## 3. 제어 로직과 알고리즘

### 3.1 공정 상태 머신 (`software/hbedu/sequencer.py`)

`INIT → PICK → PARTICLE → PLASMA → HYDRATE → CONTACT_ANGLE → ALIGN → BOND → INSPECT → ANNEAL → DONE`, 보조 상태 `REWORK`, `FAULT`.
모든 상태 진입 전에 `guard()`가 E-stop과 도어를 확인하고, 각 핸들러는 판정 결과로 `SequenceAbort(code)`를 던집니다.

| 코드 | 이벤트 | 분류 | 자동 조치 | 복구 |
|---|---|---|---|---|
| E01 | 파티클 검출 | rework | 린스 컵으로 되돌려 재세정 | 다크필드 재검사 → 플라즈마부터, 2회 실패 시 불량 |
| E02 | Q-time 초과(>120 s) | rework | 정렬 중단 | 플라즈마부터 재활성화 1회 |
| E03 | 정렬 미수렴 | rework | 피에조 원점, 마크 재탐색 | 재시도 2회, 실패 시 FAULT |
| E04 | 접촉 하중 초과 | fault | VCM 전류 0, Z 2 mm 후퇴 | 로드셀 영점·평행도 점검 후 리셋 |
| E05 | 도어 열림 | hold | 갠트리 정지, 플라즈마·히터 차단 | 도어 닫고 같은 단계부터 재개 |
| E06 | 어닐 과열 | fault | SSR·접촉기 차단, N₂ 퍼지 | 300 °C 이하 냉각 후 리셋 |
| E07 | 비상정지 | fault | 안전 릴레이 전원 차단 | 해제 → 리셋 → 원점 복귀 |
| E08 | IR 불합격 | rework | 결과 기록, EWMA 갱신 | 다이 불량 표시, 웨이퍼는 계속 어닐 |

### 3.2 동축 듀얼 비전 정렬 (`vision.py`, `control.Aligner`)
1. 프로브의 상·하 카메라가 다이 마크와 웨이퍼 마크를 동시에 촬영
2. OpenCV `TM_CCOEFF_NORMED` NCC로 1 px 위치 → 3×3 2차 곡면 정점으로 서브픽셀 (평균 오차 < 0.1 px, 테스트)
3. 9점 피에조 격자로 카메라별 아핀 보정 `stage = A·[u,v] + t` (최소제곱, 잔차 < 0.05 µm)
4. 두 마크 쌍에서 Δx, Δy, Δθ → 갠트리는 수 µm, 피에조가 0.1 µm 내부 목표까지 반복 (최대 5회)
5. IR 오버레이 결과의 계통 오프셋(프로브 후퇴·접촉 미끄럼, 약 0.3 µm)을 EWMA(α = 0.3)로 학습해 다음 다이에 선보정

### 3.3 실시간 루프 (`firmware/src/hbedu_fw.c`)
- **힘 루프 1 kHz**: 로드셀 → 1차 저역(200 Hz) → 20 µm/s 접근 중 접촉 검출(F > 0.05 N, dF/dt > 2 N/s) → 0.3 s 램프 PI(Kp 0.25, Ki 25, 적분 클램프) + 중력 피드포워드 → 코일 전류. F > min(20 N, 3·F_ref)이면 즉시 전류 0, Z 후퇴, E04.
- **온도 루프 100 Hz**: 램프 기준 + 모델 피드포워드(C·dT/dt + (T−Ta)/R) + PI, 조건부 적분(anti-windup), 320 °C 소프트웨어 차단.
- **감시**: E-stop 래치, 도어 hold(래치 없음), 센서 단선, 힘 루프 50 ms 무응답 시 워치독.

## 4. 빠른 시작

```bash
# 소프트웨어 (Python 3.10+)
cd software && pip install -r requirements.txt
pytest                                   # 19 passed
python -m hbedu run                      # 정상 1사이클, out/run_log.json + run_plots.png
python -m hbedu run --fault particle     # particle|qtime|align|force|door|overtemp|estop|void
python -m hbedu faults                   # 고장 코드 표

# 펌웨어 (호스트에서 루프 검증)
cd firmware && make test                 # ALL PASSED (0 failures)
make target                              # arm-none-eabi-gcc가 있으면 Cortex-M7 오브젝트 빌드

# CAD
cd hardware/cad && pip install numpy
python hbedu_v2_cad.py out/              # STEP·STL 재생성 + 충돌 검사
python hbedu_v2_calc.py                  # 모터 사이징·구조·열·정렬 예산 → calc_results.json
```

Fusion 360에서는 `hardware/cad/fusion360/HB_EDU_v2_Fusion.py`를 **Utilities → Scripts and Add-Ins**로 실행합니다(numpy 불필요). `hbedu_v2_cad.py`를 Fusion 안에서 실행하면 `numpy` 오류가 납니다(Issue #4).

## 5. 저장소 구조

```
hardware/  cad/ (생성 스크립트, STEP, STL, fusion360/)  drawings/  wiring/
software/  hbedu/ (config, vision, control, sequencer, twin)  tests/  recipes/
firmware/  src/hbedu_fw.[ch]  test/test_fw.c  Makefile
simulation/ hb-edu-digital-twin.html  video/  run_logs/ (정상 + 고장 8종 실행 기록)
docs/      TROUBLESHOOTING.md  CONTRIBUTING.md
```

## 6. 트러블슈팅 요약

자세한 원인·해결·검증은 [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md)에 Issue 번호별로 있습니다.

| # | 문제 | 해결 | 효과 |
|---|---|---|---|
| 1 | 정렬 위치에서 프로브 레일이 헤드 하강 경로를 막음 | 레일 좌측 이동, 리프트 덮개→슬라이드, 케이블 체인 상향 | 충돌 16쌍 → 0쌍 |
| 2 | 쿠폰 기판은 D2W 공정과 다름 | 100 mm 웨이퍼 + 엣지 그리퍼, 척 Ø94 | 실제 D2W 흐름 재현 |
| 3 | 힘 루프 시뮬레이션 발산 | 플랜트 10 µs 부분 적분, PI 재튜닝 | 오버슈트 0.23 % |
| 4 | Fusion 360에서 numpy 없음 | Fusion 전용 스크립트 분리 | 설치 없이 실행 |
| 6 | 정렬 계통 오프셋 0.3 µm | EWMA 학습 | 3σ 0.88 → 0.61 µm |
| 7 | 하중 트립 후에도 피크 25.8 N | 트립 시 코일 전류 0 + Z 후퇴 | 피크 14.2 N (< 20 N) |
| 8 | 트윈에서 접촉 미검출(0 N) | 고속 접근 후 30 µm만 크리프 | 접촉 2.6 s, 사이클 단축 |
| 9 | 피에조 1회 보정 후 잔차 남음 | 내부 목표 0.1 µm, 반복 3회 | 첫 다이 오버레이 0.15 µm |

## 7. 협업 규칙

브랜치·커밋·리뷰 규칙은 [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md). `main`은 항상 테스트 통과 상태, 기능은 `feature/*`, 수정은 `fix/<issue>-*`, 병합은 PR 리뷰 1명 이상. STEP/STL/PDF/MP4는 Git LFS(`.gitattributes`).

## 8. 한계

- 수치는 설계 계산과 시뮬레이션 값이며 실제 제작·측정 전입니다.
- 디지털 트윈의 공정 신호(파티클 수, 접촉각 등)는 교육용 모델값입니다.
- 접합 에너지·보이드는 실험(블레이드 테스트, IR)으로 검증해야 합니다.
