# 시뮬레이션

## 디지털 트윈 — `hb-edu-digital-twin.html`
브라우저에서 열면 됩니다. WebGL을 직접 써서 외부 라이브러리나 인터넷이 필요 없습니다.
- 왼쪽 3D: 실험대 위 세 장비(A 다이 준비, B 플립칩 본더, C 일괄 오븐)가 로트 하나(캐리어 1장 = 다이 9개)를 처리합니다. 마우스로 돌리고(드래그) 확대(휠)할 수 있고, `카메라 자동`은 지금 일하는 장비를 따라갑니다.
- 오른쪽 HMI: 장비별 상태, 지금 단계와 설명, 캐리어 Q-time 막대(60 min 기준), 다이 지도 3 × 3, 단계별 신호 그래프, 공정 흐름, 이벤트 기록
- 고장 넣어 보기: E01·E02·E03·E04·E06·E08·E09는 해당 단계에서 발생하도록 예약, E05·E07은 즉시. 일시정지·고장은 조치 버튼으로 복구
- 시연 시나리오: E09(쿠폰 불합격) → 재활성화, E01(다이 면 먼지), E08(IR 불합격)을 한 번에 예약
- 음성 설명: 브라우저 내장 한국어 음성으로 단계 설명을 읽음 (처음엔 꺼져 있음)

## 영상 — `video/`
- `HB-EDU_v4_cell_demo.mp4`: 1280×720, 24 fps, 약 4분. 디지털 트윈을 프레임 단위로 구동해 만든 시연 영상(자막). E09 → 재활성화, 플리퍼, 정렬·접합·IR, E01, E08, E05, 오븐
- `narration.srt` 자막, `narration.txt` 대본 22문장
- 음성 넣기: Windows에서 `tools/voice/make_voice.bat`로 cue_XX.wav를 만든 뒤 `python tools/mix_voice.py <영상> <wav 폴더> timing.json <출력>`

## 실행 로그 — `run_logs/`
`python -m hbedu run --fault <이름>` 결과. 각 폴더에 `console.txt`, `run_log.json`, `run_plots.png`.
| 폴더 | 결과 |
|---|---|
| normal | 쿠폰 3.6° → 다이 9개 접합 → 오븐 300.2 °C → PASS |
| coupon | E09 HOLD (쿠폰 14.2°, 캐리어를 A에 보류) |
| particle | E01 다이 3 불량함 → 나머지 계속 → PARTIAL 8/9 |
| qtime | E02 포드 대기로 Q-time 초과 → A 반송·재활성화 → PASS 9/9 |
| align | E03 → 재정렬 → PASS |
| force | E04 FAULT (다이 2) |
| door | E05 HOLD (같은 단계 재개) |
| overtemp | E06 FAULT (오븐 320 °C 차단) |
| estop | E07 FAULT |
| void | E08 다이 4 불량 표시 → 웨이퍼는 오븐 진행 → PARTIAL 8/9 |

## 시뮬레이션 실행 재생 — `video/hb-edu-sim-run.html`, `video/HB-EDU_simulation_run.mp4`
`python -m hbedu run`(정상, coupon, particle, qtime, force)과 `pytest -v`, `make test`의 실제 출력을 터미널 화면으로 재생하고, 같은 실행의 정렬 잔차·접합 하중·오븐 온도를 그래프로 그립니다.
