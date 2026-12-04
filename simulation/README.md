# 시뮬레이션

## 디지털 트윈 — `hb-edu-digital-twin.html`
브라우저에서 열면 됩니다. WebGL을 직접 써서 외부 라이브러리나 인터넷이 필요 없습니다.
- **3D 셀**: 로드 포트 · A 다이 준비 · B 본더 · C 오븐이 N₂ 터널로 이어져 있고, 트랙 로봇이 슬릿 도어를 열고 닫으며 캐리어와 웨이퍼를 옮깁니다. 드래그로 회전, 휠로 확대. `카메라 자동`은 지금 일하는 모듈이나 로봇을 따라가고, 근접 화면에서는 터널 프레임만 숨겨 모듈 안이 보이게 합니다.
- **장비 카메라 화면**(오른쪽 위): 로봇 인터록 체크리스트, SRD 컨트롤러, 플라즈마 컨트롤러(압력·가스·RF·밸브), 고니오미터 측면 영상(물방울 윤곽·접선·θ), 다크필드, 듀얼 비전 정렬, 본딩 파면, IR, 오븐 프로파일.
- **셀 컨트롤러 모니터**: 3D 모니터에 실시간 화면(모듈 상태, 지금 단계·신호, Q-time, 다이 지도, 알람). `셀 컨트롤러 화면` 버튼으로 같은 화면을 띄워 일시정지·알람 조치·새 로트·속도를 누를 수 있습니다.
- **레시피 입력**: 변수 15개를 직접 넣으면 칸 색(초록 범위 안 / 노랑 자동 보정 / 빨강 오류)과 "이 레시피로 돌리면" 예상 결과가 바로 나옵니다. `이 레시피로 새 로트 시작`으로 실제로 진행합니다.
- **고장 넣어 보기**: E01·E02·E03·E04·E06·E08·E09는 해당 단계에서 발생하도록 예약, E05·E07은 즉시.

## 영상 — `video/`
- `HB-EDU_v3_process_demo.mp4`: 공정 진행 영상(자막). 셀 소개 → 로봇 이송 → SRD(덮개) → 플라즈마(밸브·방전) → 쿠폰 접촉각(E09 → 재활성화) → 본더(플리퍼·검사·정렬·본딩 파면·IR, E01·E08) → 오븐 → 셀 컨트롤러 화면 → 레시피 변경 시연
- 두 영상 모두 한국어 음성 내레이션(Windows Microsoft Heami 음성)이 들어 있습니다. `narration.srt` 자막, `narration.txt` 대본, `sim_narration.txt` 시뮬레이션 영상 대본
- `hb-edu-sim-run.html`, `HB-EDU_v3_simulation_run.mp4`: 시뮬레이션 실행 재생. `python -m hbedu run`(정상, 고장, 레시피 이탈)·`pytest`·`make test`·충돌 검사의 실제 출력을 터미널 화면으로 재생하고, 같은 실행의 신호를 그래프로 그립니다.
- 음성 다시 만들기: Windows에서 `tools/voice/make_voice.bat` → `wav/cue_XX.wav`, `wav/sim_XX.wav`. 영상 길이는 음성 길이에 맞춰 렌더링하고(`durs.json`), `python tools/mix_voice.py <영상> <wav 폴더> timing.json <출력>`로 합칩니다.

## 실행 로그 — `run_logs/`
`tools/make_run_logs.sh`로 다시 만듭니다. 각 폴더에 `console.txt`, `run_log.json`, `run_plots.png`.

| 폴더 | 입력 | 결과 |
|---|---|---|
| normal | 기본 레시피 | 쿠폰 4.0° → 다이 9개 접합 (마지막 Q-time 12.6 min) → 오븐 300.2 °C → PASS |
| coupon · particle · qtime · align | 고장 주입 | E09 HOLD · E01 → 8/9 · E02 반송·재활성화 → 9/9 · E03 재정렬 → 9/9 |
| force · door · overtemp · estop · void | 고장 주입 | E04 FAULT · E05 HOLD · E06 FAULT · E07 FAULT · E08 → 8/9 |
| rcp_weak_plasma | 전력 40 W | E09 → 플라즈마 100 W 복원 → 재활성화 → PASS 9/9 |
| rcp_short_rinse | 헹굼 60 s, 건조 1000 rpm | E10 건조 연장 ×2, E01 다이 3개 → 6/9 |
| rcp_pressure_robot | 150 Pa, 로봇 95 % | E14 재점화, E18 감속 → PASS 9/9 |
| rcp_force_7N · rcp_force_5N · rcp_low_force | 하중 7 · 5 · 0.8 N | E04 → 2.0 N 복원 → 8/9 · 크랙 E08 → 6/9 · E08 ×2 → E19 → 복원 → 7/9 |
| rcp_wait_50min | 대기 50 min | E02 반송 → 재작업 우선 배정 → PASS 9/9 |
| rcp_tight_align | 허용 잔차 0.1 µm | 다이마다 E03 재정렬 → PASS 9/9 |
| rcp_hot_oven · rcp_cold_oven | 360 °C·20 °C/min·N₂ 5 · 220 °C | E16·E17·E06 → 300 °C로 다시 → PASS · E15 → 재열처리 → PASS |
