# 협업 가이드: 버전 관리와 문서화 기준

## 1. 브랜치 규칙
| 브랜치 | 용도 | 병합 대상 |
|---|---|---|
| `main` | 항상 `pytest`·`make test`·충돌 검사가 통과하는 시연 가능 상태 | — |
| `feature/<영역>-<내용>` | 새 기능 (예: `feature/vision-ncc`, `feature/mech-wafer-gripper`) | `main` (PR) |
| `fix/<이슈번호>-<내용>` | 버그·트러블슈팅 (예: `fix/7-force-trip`) | `main` (PR) |
| `docs/<내용>` | 보고서·README·도면 개정 | `main` (PR) |

- 영역 이름: `mech`(기구·CAD·도면), `vision`, `control`, `fw`, `twin`(디지털 트윈·HMI), `docs`.
- 병합 전 코드 리뷰 1명 이상 필수, CI(`.github/workflows/ci.yml`) 통과 필수.
- `main`에 직접 push 금지, 병합은 `--no-ff`로 기능 단위 이력을 남김.

## 2. 커밋 메시지
```
<영역>: <무엇을 왜> (명령형, 50자 이내)

본문: 원인, 해결, 검증 수치. 관련 이슈는 Fixes #n / Refs #n
```
예: `control: trip cuts coil current and retracts Z (Fixes #7)`

## 3. 산출물 관리
- 코드 외 대용량·바이너리(STEP, STL, PDF, MP4, 펌웨어 바이너리)는 **Git LFS**(`.gitattributes`)로 저장.
- 생성 가능한 파일은 생성 스크립트를 같이 커밋 (`hbedu_v2_cad.py` → STEP/STL, `python -m hbedu run` → `run_logs/`).
- 도면 번호(HB2-xxx)와 CAD 파트 이름은 1:1로 유지.
- 릴리스 태그: `v<주차>-<마일스톤>` (예: `v8-cad-freeze`, `v16-final-demo`).

## 4. README 작성 기준
1. 장비 개요 (기능·목적·KPI)
2. 제어 로직 및 알고리즘 (상태 머신, 루프, 고장 코드)
3. 빠른 시작 (설치·실행·테스트 명령)
4. 트러블슈팅 로그 요약 (상세는 `docs/TROUBLESHOOTING.md`)

## 5. 이슈 운영
- 버그: `bug_report.md`, 원인 분석·재발 방지: `troubleshooting.md`
- 라벨: `mech`, `vision`, `control`, `fw`, `twin`, `docs`, `safety`
- 해결 후 `docs/TROUBLESHOOTING.md`에 요약 추가 → 엔지니어링 노트로 축적
