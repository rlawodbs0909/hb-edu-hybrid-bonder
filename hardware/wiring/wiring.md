# 배선도와 MCU 핀맵 (HB-EDU v2)

회로도: `circuit.jpg` (로드셀 → INA826 G=200 → RC 480 Hz → ADS1256 / K-TC → AD8495 → RC 100 Hz → ADC / DAC → OPA548 → VCM 3 Ω, 0.1 Ω 션트 / GPIO → 제로크로스 SSR → 200 W 히터 + 330 °C 열퓨즈)

## 전원 계통
| 레일 | 용도 | 차단 경로 |
|---|---|---|
| AC 230 V | 히터 SSR, FFU, 플라즈마 발생기 | 메인 접촉기 K1 (안전 릴레이 출력) |
| DC 48 V | X·Y 리니어 모터 드라이브, Z 스테퍼 드라이브 | 안전 릴레이 STO 입력 + K2 |
| DC 24 V | 밸브, 그리퍼 공압, 신호탑, 센서 | 상시 (로직) |
| DC ±15 V | OPA548 VCM 앰프 | K2 |
| DC 5 / 3.3 V | MCU, ADC, 카메라 트리거 | 상시 |

안전 릴레이(이중 채널) 입력: E-stop 2접점, 도어 스위치 2접점(가드 잠금). 출력: K1, K2, 드라이브 STO. 소프트웨어는 릴레이 상태를 읽기만 합니다.

## MCU 핀맵 (STM32H743 기준)
| 기능 | 핀 / 주변장치 | 연결 | 주기·비고 |
|---|---|---|---|
| 로드셀 ADC | SPI1 (PA5 SCK, PA6 MISO, PA7 MOSI), PB0 DRDY, PB1 CS | ADS1256, 1 kSPS | TIM1 1 kHz 힘 루프 트리거 |
| VCM 전류 명령 | DAC1_OUT1 (PA4) | OPA548 입력 (1 V/A) | 0–2.5 A 클램프 |
| VCM 전류 측정 | ADC1_IN3 (PA3) | 0.1 Ω 션트 × INA181 | 단선·과전류 감시 |
| VCM 드라이버 enable | PC0 | OPA548 E/S | 트립 시 즉시 Low |
| 열전대 | ADC2_IN4 (PC4) | AD8495 5 mV/°C | TIM2 100 Hz |
| 히터 SSR | PC6 (TIM3_CH1) | 제로크로스 SSR | 반주기 단위 시분할 |
| Z 스테퍼 | PE9 STEP (TIM1_CH1), PE11 DIR, PE13 EN | 스테퍼 드라이버 1/16 | 0.625 µm/step |
| 피에조 XY | SPI2 → DAC8564, PB12 CS | 피에조 앰프 0–150 V | 30 µm 범위 |
| 갠트리 X/Y | FDCAN1 (PD0/PD1) | 리니어 모터 서보 드라이브 | PC가 궤적, 드라이브가 위치 루프 |
| E-stop 상태 | PF0 (입력, 풀업) | 안전 릴레이 모니터 접점 | 1 ms 폴링 |
| 도어 상태 | PF1 | 가드 스위치 보조 접점 | HOLD |
| 진공 압력 | ADC1_IN11 (PC1) | 픽업 진공 센서 | −80 kPa 판정 |
| 밸브·그리퍼 | PG0–PG7 | 24 V 밸브 드라이버 | 플라즈마 가스, DI, N₂, 그리퍼 |
| 신호탑 | PG8 R, PG9 Y, PG10 G | 24 V | FAULT / HOLD·REWORK / RUN |
| 카메라 트리거 | PA8, PA9 | 듀얼 비전 상·하, 다크필드, IR | 하드웨어 동기 |
| 호스트 링크 | USB OTG FS (PA11/PA12) | PC, CDC | 50 Hz 텔레메트리 |
