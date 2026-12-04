# HB-EDU v3 beta — 하이브리드 본딩(D2W) 실습 셀

UNIST 반도체 패키징 PBL 기말 프로젝트. Cu/SiO₂ 다이-투-웨이퍼 하이브리드 본딩을 학부 실습실에서 **보고, 바꿔 보고, 실패해 보는** 교육용 장비의 하드웨어 설계, 제어 소스 코드, 디지털 트윈 시뮬레이션을 한 저장소에 담았습니다.

> **v3 beta (공정 분리형 실습 셀)**: 실제 D2W 하이브리드 본딩 라인은 본더 안에서 세정·플라즈마·열처리를 하지 않습니다. 다이를 캐리어에 늘어놓고 **전용 준비 장비에서 한꺼번에** 세정·활성화·수화하고, **플립칩 본더**는 다이를 하나씩 정렬해 붙이는 일만 하며, 붙인 웨이퍼는 **오븐에서 여러 장을 한꺼번에** 열처리합니다. v4는 이 흐름을 실험대 하나 위에 세 장비로 옮겼습니다. 접촉각은 같은 플라즈마 회차의 모니터 쿠폰으로만 재고(≤ 10°, 아니면 E09), Q-time은 캐리어 단위(플라즈마 끝 → 마지막 다이 접합 ≤ 60 min)로 관리합니다. 경위: [Issue #21](docs/TROUBLESHOOTING.md#21-설계-검토-작은-챔버-하나에-습식플라즈마측정기를-다-넣은-구조) → [Issue #22](docs/TROUBLESHOOTING.md#22-설계-검토-본더-한-대가-모든-공정을-하는-구조는-산업-흐름과-다르다).

![v4 cell](hardware/cad/preview_cell.png)

| 산출물 | 위치 | 확인 방법 |
|---|---|---|
| 3D CAD (셀 182 바디, STEP/STL/Fusion 360) | `hardware/cad/` | `python hbedu_v4_cad.py out/` → 충돌 검사 0쌍 |
| 2D DFM 도면 16매 (v4 신규 10매 + 변경 없음 6매) | `hardware/drawings/` | PDF, `make_v4_drawings.py` |
| 배선도·핀맵 (장비별 제어기) | `hardware/wiring/` | `wiring.md`, `circuit.jpg` |
| 비전·제어·셀 컨트롤러 (Python) | `software/hbedu/` | `pytest` 24개 통과 |
| 실시간 펌웨어 (C, Cortex-M7, 본더·오븐 공용) | `firmware/` | `make test` 16개 통과 |
| 디지털 트윈 (3D 셀 + HMI + 고장 주입) | `simulation/hb-edu-digital-twin.html` | 브라우저에서 열기 (외부 라이브러리 없음) |
| 시뮬레이션 실행 재생, 시연 영상 | `simulation/video/` | HTML / MP4 / SRT |
| 트러블슈팅 로그 | `docs/TROUBLESHOOTING.md` | Issue 번호와 커밋 연결 |

## 1. 셀 개요

하이브리드 본딩의 수율은 **표면 청정도, 활성화 후 경과 시간(Q-time), 서브마이크론 정렬, 접합 후 어닐**이 결정합니다. v4는 이 변수를 장비별로 나눠, 학생이 각 장비에서 하나씩 조절하고 측정하게 했습니다.

| 장비 | 하는 일 | 처리 단위 | 시간 (계산) |
|---|---|---|---|
| **A 다이 준비** | SRD 사전 세정 → 진공 RF 플라즈마(N₂/O₂, 100 W, 60 s) → SRD 수화·스핀 건조 → 모니터 쿠폰 접촉각(탁상 측정기) | 캐리어 1장 (다이 9개) + 쿠폰 1개 | 13 min |
| **B 플립칩 본더** | 캐리어 인덱서 → 베르누이 플리퍼(비접촉으로 뒤집기) → 헤드가 다이 **뒷면**만 진공 수취 → 다이 면 다크필드 검사 → 듀얼 비전 정렬(XYθ + 피에조) → 센터 개시 접합 2 N → IR 오버레이 | 다이 1개 | 33 s/다이, 웨이퍼 7 min |
| **C 일괄 오븐** | N₂ 퍼지 → 5 °C/min → 300 °C 120 min → 냉각 | 웨이퍼 5장 | 4.3 h (장당 51 min) |
| N₂ 포드 2개 | 캐리어 A→B, 웨이퍼 B→C (작업자 운반, O₂ < 500 ppm) | — | 2 min |

![flipper](hardware/cad/preview_flipper.png)

- **본더 안에는 물·플라즈마·열원이 없습니다.** 정렬 스테이지는 실온·건조 상태를 유지하고, v3의 칸막이·열차폐벽·수냉 재킷이 필요 없어졌습니다.
- **활성면은 어디에도 닿지 않습니다.** 캐리어 위에서 위를 보는 다이를 베르누이 패드가 0.3 mm 공기막으로 띄워 잡고(가장자리 PEEK 핀만 옆면 접촉) 180° 뒤집으면, 헤드가 18 × 18 뒷면 콜릿으로 받아 갑니다.
- **대상 웨이퍼 3 × 3 자리(피치 24 mm)** 는 스테이지가 헤드 아래로 옮기고, 헤드는 항상 같은 자리에서 접합합니다.

| KPI | 목표 | 설계·시뮬레이션 결과 | 근거 |
|---|---|---|---|
| 정렬 정확도 (3σ) | ≤ 0.5 µm | 0.61 µm (EWMA 학습) → 0.42 µm (개선 예산) | `hbedu_v4_calc.py` 몬테카를로 20만 회 |
| 접합 하중 | 0.1–20 N, ±1 % | 2 N에서 오버슈트 0.22 %, σ 0.002 N, 정착 0.39 s | `control.simulate_force`, `test_fw.c` |
| 오븐 온도 | 300 °C ±1 °C | 오버슈트 0.16 °C, 과열 차단 320 °C (열퓨즈 330 °C) | `control.simulate_anneal`, `test_fw.c` |
| 본더 빔 처짐 / 고유진동수 | < 5 µm / > 150 Hz | 2.3 µm / 수직 353 Hz, 수평 236 Hz (스팬 540) | 구조 해석 |
| 캐리어 Q-time | ≤ 60 min | 첫 다이 9.5 min, 마지막 다이 14 min | 사이클 표, `run_logs/normal` |
| 캐리어 출하 검증 | 쿠폰 접촉각 ≤ 10° | 3.6° (트윈), 14.2° 주입 시 E09 보류 | `test_bad_coupon_holds_the_carrier_at_the_prep_station` |
| 셀 병목 | — | 오븐 (웨이퍼당 51 min) > A 13 min > B 7 min | `calc_results.json` → `cycle` |

## 2. 시스템 아키텍처

```
                     셀 컨트롤러 PC (software/hbedu)  ─  로트·캐리어 Q-time·장비 위치 추적, HMI
                ┌──────────────────────────┬──────────────────────────────┬───────────────────────┐
            Modbus TCP                  USB CDC                        USB CDC
                ▼                          ▼                              ▼
     A 다이 준비 (구매품 PLC)       B 본더 보드 (firmware/)           C 오븐 보드 (firmware/)
     SRD 타이머 · RF 플라즈마       force_loop_step 1 kHz PI+FF      thermal_step 100 Hz PID+FF
     진공·MFC · 배기 인터록         safety_poll 도어·E-stop·워치독    safety_poll 문·과열 래치
                                    │ADS1256 │DAC→OPA548 │피에조      │AD8495 │SSR 1 kW │열퓨즈 330 °C
                                    각 장비의 안전 릴레이가 구동 전원을 하드와이어로 차단
```

설계 원칙은 세 가지입니다.
1. **공정은 그 공정에 맞는 장비에서**: 배치 공정(세정·활성화·열처리)과 1개씩 하는 정밀 공정(정렬·접합)을 섞지 않습니다.
2. **PC가 멈춰도 위험하지 않다**: 힘·온도 루프와 인터록은 장비 보드에, 비상정지는 소프트웨어와 무관한 안전 릴레이에 있습니다.
3. **같은 모델로 설계·검증·교육한다**: CAD 좌표, 제어 상수, 고장 코드가 CAD 스크립트·Python·C·디지털 트윈에서 같은 값을 씁니다(`test_stations_match_cad`).

## 3. 제어 로직

### 3.1 셀 상태 머신 (`software/hbedu/sequencer.py`)

`INIT → [A] PRECLEAN → PLASMA → HYDRATE → COUPON_CA → TRANSFER → [B] LOAD → (다이마다) PICK → DIE_INSPECT → ALIGN → BOND → IR_INSPECT → UNLOAD → [C] ANNEAL → DONE`, 보조 상태 `REWORK`, `FAULT`.
모든 본더 단계 전에 `guard()`가 E-stop과 도어를 확인합니다. 캐리어 Q-time은 `PICK`과 `BOND` 직전에 확인합니다.

| 코드 | 장비 | 이벤트 | 분류 | 자동 조치 | 복구 |
|---|---|---|---|---|---|
| E01 | B | 다이 면 파티클 | reject | 그 다이를 불량함에, 다음 다이로 | 자동 계속 (본더에는 물 세정 없음) |
| E02 | A/B | 캐리어 Q-time 초과 (> 60 min) | rework | 남은 다이 중단, 캐리어 A로 반송 | 재활성화 1회 후 남은 다이부터, 재초과 시 폐기 |
| E03 | B | 정렬 미수렴 | rework | 피에조 원점, 마크 재탐색 | 재시도 2회, 실패 시 FAULT |
| E04 | B | 접촉 하중 초과 | fault | VCM 전류 0, Z 2 mm 후퇴 | 로드셀 영점·평행도 점검 후 리셋 |
| E05 | B | 본더 도어 열림 | hold | 갠트리 정지 | 도어 닫고 같은 단계부터 재개 |
| E06 | C | 오븐 과열 | fault | SSR·접촉기 차단, N₂ 퍼지 | 300 °C 이하 냉각 후 리셋 |
| E07 | B | 비상정지 | fault | 안전 릴레이 전원 차단 | 해제 → 리셋 → 원점 복귀 |
| E08 | B | IR 불합격 | reject | 결과 기록, EWMA 갱신 | 그 다이만 불량, 웨이퍼는 계속 |
| E09 | A | 모니터 쿠폰 접촉각 > 10° | hold | 캐리어를 A에 보류 | 플라즈마·가스·DI 점검 → 캐리어와 새 쿠폰 재활성화 |

### 3.2 동축 듀얼 비전 정렬 (`vision.py`, `control.Aligner`)
1. 프로브의 상·하 카메라가 다이 마크와 웨이퍼 마크를 동시에 촬영
2. OpenCV `TM_CCOEFF_NORMED` NCC로 1 px 위치 → 3×3 2차 곡면 정점으로 서브픽셀 (평균 오차 < 0.1 px)
3. 9점 피에조 격자로 카메라별 아핀 보정 `stage = A·[u,v] + t` (잔차 < 0.05 µm)
4. 두 마크 쌍에서 Δx, Δy, Δθ → 갠트리는 수 µm, 피에조가 0.1 µm 내부 목표까지 반복 (최대 5회)
5. IR 오버레이의 계통 오프셋(약 0.3 µm)을 EWMA(α = 0.3)로 학습해 다음 다이에 선보정

### 3.3 실시간 루프 (`firmware/src/hbedu_fw.c`)
- **힘 루프 1 kHz (본더)**: 로드셀 → 1차 저역(200 Hz) → 20 µm/s 접근 중 접촉 검출 → 0.3 s 램프 PI + 중력 피드포워드 → 코일 전류. F > min(20 N, 3·F_ref)이면 즉시 전류 0, Z 후퇴, E04.
- **온도 루프 100 Hz (오븐)**: 램프 기준 + 모델 피드포워드(C·dT/dt + (T−Ta)/R, C 5080 J/K, R 2.07 K/W) + PI, 조건부 적분, 320 °C 소프트웨어 차단.
- **감시**: E-stop 래치, 도어 hold, 센서 단선, 힘 루프 50 ms 무응답 시 워치독.

## 4. 빠른 시작

```bash
# 소프트웨어 (Python 3.10+)
cd software && pip install -r requirements.txt
pytest                                   # 24 passed
python -m hbedu run                      # 로트 1개: A → B(다이 9개) → C, out/run_log.json + run_plots.png
python -m hbedu run --fault particle     # coupon|particle|qtime|align|force|door|overtemp|estop|void
python -m hbedu faults                   # 고장 코드 표

# 펌웨어 (호스트에서 루프 검증)
cd firmware && make test                 # ALL PASSED (0 failures)

# CAD · 도면
cd hardware/cad && pip install numpy
python hbedu_v4_cad.py out/              # STEP·STL + 충돌 검사 (플리퍼 회전 포함)
python hbedu_v4_calc.py                  # 모터·구조·오븐 열·정렬 예산·셀 사이클 → calc_results.json
python gen_fusion.py                     # Fusion 360 스크립트를 CAD 부품표에서 다시 생성
python export_web_model.py hb4.json      # 디지털 트윈용 부품·키프레임
cd ../drawings && python make_v4_drawings.py   # 2D 도면 16매
```

Fusion 360에서는 `hardware/cad/fusion360/HB_EDU_v4_Fusion.py`를 **Utilities → Scripts and Add-Ins**로 실행합니다(numpy 불필요).

## 5. 저장소 구조

```
hardware/  cad/ (cadlib, 생성 스크립트, STEP, STL, fusion360/)  drawings/  wiring/
software/  hbedu/ (config, vision, control, sequencer, twin)  tests/  recipes/
firmware/  src/hbedu_fw.[ch]  test/test_fw.c  Makefile
simulation/ hb-edu-digital-twin.html  video/  run_logs/ (정상 + 고장 9종)
tools/     voice/ (Windows 음성 합성)  mix_voice.py  add_narration.sh
docs/      TROUBLESHOOTING.md  CONTRIBUTING.md
```

## 6. 트러블슈팅 요약

자세한 원인·해결·검증은 [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md)에 Issue 번호별로 있습니다.

| # | 문제 | 해결 | 효과 |
|---|---|---|---|
| 1 | 정렬 위치에서 프로브 레일이 헤드 하강 경로를 막음 | 레일 좌측 이동, 케이블 체인 상향 | 충돌 16쌍 → 0쌍 |
| 2 | 쿠폰 기판은 D2W 공정과 다름 | 100 mm 웨이퍼, 척 Ø94 | 실제 D2W 흐름 재현 |
| 3 | 힘 루프 시뮬레이션 발산 | 플랜트 10 µs 부분 적분, PI 재튜닝 | 오버슈트 0.23 % |
| 4 | Fusion 360에서 numpy 없음 | Fusion 전용 스크립트 분리 | 설치 없이 실행 |
| 6 | 정렬 계통 오프셋 0.3 µm | EWMA 학습 | 3σ 0.88 → 0.61 µm |
| 7 | 하중 트립 후에도 피크 25.8 N | 트립 시 코일 전류 0 + Z 후퇴 | 피크 14.2 N (< 20 N) |
| 8 | 트윈에서 접촉 미검출(0 N) | 고속 접근 후 30 µm만 크리프 | 0 N 합격 버그 차단 |
| 9 | 피에조 1회 보정 후 잔차 남음 | 내부 목표 0.1 µm, 반복 3회 | 첫 다이 오버레이 0.15 µm |
| 10 | 어닐 열이 정렬부로 전달 | (v4) 열원을 오븐으로 분리 | 본더 안 열원 0 |
| 21 | 작은 상자에 습식·플라즈마·측정기를 다 넣음, 접촉각을 접합할 다이에서 잼 | 구역 분리, 쿠폰 측정 (v3) | 중간 단계 |
| 22 | 본더 한 대가 모든 공정을 하는 구조는 산업 흐름과 다름 | 3장비 셀, 베르누이 플리퍼, 캐리어 Q-time, 배치 오븐 | 테스트 24개, 충돌 0쌍, 병목 계산 가능 |

## 7. 협업 규칙

브랜치·커밋·리뷰 규칙은 [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md). `main`은 항상 테스트 통과 상태, 기능은 `feature/*`, 수정은 `fix/<issue>-*`, 병합은 PR 리뷰 1명 이상. STEP/STL/PDF/MP4는 Git LFS(`.gitattributes`). 태그: `v2.1.0`(단일 본더), `v3.0.0-alpha.1`(구역 분리), `v3.0.0-beta.1`(공정 분리형 셀).

## 8. 한계

- 수치는 설계 계산과 시뮬레이션 값이며 실제 제작·측정 전입니다.
- 디지털 트윈의 공정 신호(파티클 수, 접촉각 등)는 교육용 모델값입니다.
- 모니터 쿠폰은 같은 플라즈마 회차의 표면을 대표할 뿐, 각 다이를 직접 보증하지 않습니다. 다이별 이상은 다이 면 다크필드·IR 검사와 Q-time으로 잡습니다.
- 접합 에너지·보이드는 실험(블레이드 테스트, IR)으로 검증해야 합니다. 베르누이 플리퍼의 공기 흐름이 수화된 표면에 주는 영향도 실험 항목입니다.
