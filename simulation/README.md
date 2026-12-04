# 시뮬레이션

## 디지털 트윈 HMI — `hb-edu-digital-twin.html`
브라우저에서 열면 됩니다(three.js r128을 cdnjs에서 불러오므로 인터넷 필요).
- 왼쪽: 로트 시작 검증 + 8단계 다이 공정 3D 애니메이션(v3 구역 분리 구조), 단면 인셋, 녹화 모드
- 오른쪽 HMI: 상태 머신, 실시간 값(헤드 XYZ, 하중, Q-time, 정렬 잔차, 핫플레이트), 단계별 신호 그래프
- 고장 주입: E01–E04·E06·E09는 해당 단계에서 발생하도록 예약, E05·E07은 즉시. 복구 버튼은 고장마다 절차가 다름
- 로트 검증: 위트니스 쿠폰 처리 후 접촉각 입력이 10° 이하이면 로트 승인, 다음 다이부터는 픽업부터 반복
- **음성 설명**: 체크하면 브라우저 내장 한국어 음성이 각 단계와 고장 대응을 읽고, 읽는 동안 다음 단계로 넘어가지 않음
- **시연 시나리오**: 정상 흐름에 E01(파티클 재작업)과 E02(Q-time 재활성화)를 자동으로 넣어 실행

음성 포함 시연 영상 만들기: 음성 설명을 켜고 "녹화 모드 시작" → OS 화면 녹화(Windows `Win+G`, macOS `Cmd+Shift+5`)에서 시스템 소리를 포함해 녹화.

## 영상 — `video/`
- `HB-EDU_v3_digital_twin_demo.mp4`: 1280×720, 24 fps, 약 4분, 한국어 음성(Windows Heami) + 자막. v3 구역 개요, HMI 조작(로그인→레시피→점검→시작), 로트 시작 위트니스 검증과 접촉각 입력, 다이 8단계, 에러 핸들링 E01·E04(HMI 리셋)·E07
- `narration.srt`: 자막 파일, `narration.txt`: 내레이션 대본
- 음성 다시 만들기: Windows는 `tools/voice/make_voice.bat`(cue_XX.txt → cue_XX.wav), macOS는 `tools/add_narration.sh`

## 실행 로그 — `run_logs/`
`python -m hbedu run --fault <이름>` 결과. 각 폴더에 `console.txt`, `run_log.json`, `run_plots.png`.
| 폴더 | 결과 |
|---|---|
| normal | LOT_QUAL 3.6° 승인 → PASS |
| lotca | E09 HOLD (위트니스 14.2°, 다이 투입 전 보류) |
| particle | E01 → REWORK → PASS |
| qtime | E02 → 재활성화 → PASS |
| align | E03 → 재정렬 → PASS |
| force | E04 FAULT |
| door | E05 HOLD (같은 단계 재개) |
| overtemp | E06 FAULT (320 °C 차단) |
| estop | E07 FAULT |
| void | E08 REJECT (웨이퍼는 어닐 진행) |

## 시뮬레이션 실행 재생 — `video/hb-edu-sim-run.html`, `video/HB-EDU_simulation_run.mp4`
`python -m hbedu run`(정상, lotca, particle, force, door)과 `pytest -v`, `make test`의 실제 출력을 터미널 화면으로 재생하고, 같은 실행의 정렬 잔차·본딩 하중·어닐 온도를 그래프로 그립니다. 영상은 여섯 시나리오를 차례로 보여 주는 82초짜리 화면 녹화입니다.
