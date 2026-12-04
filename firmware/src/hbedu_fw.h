/* HB-EDU v3 real-time controller (Cortex-M7, STM32H7 class). One board type serves the bonder (force loop,
 * safety) and the batch oven (thermal loop, safety); THERMAL_CFG_DEFAULT is the tool C oven plant.
 *
 *   TIM1  1 kHz  : force_loop_step()   load cell (ADS1256) -> PI + gravity FF -> DAC -> OPA548 -> VCM
 *   TIM2 100 Hz  : thermal_step()      K-type TC (AD8495) -> PID + ramp FF -> zero-cross SSR (time-proportioned)
 *   main loop    : safety_poll()       E-stop chain, door switch, watchdog, fault latch, host link (USB CDC)
 *
 * The PC (OpenCV, sequencer) sends set-points; this MCU owns every loop that must not depend on the PC.
 * The hardwired safety relay cuts motor/heater power independently of this code.
 */
#ifndef HBEDU_FW_H
#define HBEDU_FW_H
#include <stdint.h>
#include <stdbool.h>

/* ---------------- fault codes (same numbering as software/hbedu/sequencer.py) ---------------- */
typedef enum {
    FLT_NONE = 0,
    FLT_E04_FORCE_OVER = 4,
    FLT_E05_DOOR_OPEN = 5,
    FLT_E06_OVERTEMP = 6,
    FLT_E07_ESTOP = 7,
    FLT_WATCHDOG = 9,
    FLT_SENSOR = 10        /* load cell / thermocouple open circuit */
} fault_t;

/* ---------------- force loop ---------------- */
typedef enum { F_IDLE, F_APPROACH, F_FORCE, F_TRIPPED } fmode_t;

typedef struct {
    float kp, ki, i_clamp;      /* PI gains, integrator clamp (N*s) */
    float kf_N_per_A;           /* VCM force constant */
    float m_moving_kg;          /* for gravity feed-forward */
    float contact_N, contact_dFdt;
    float trip_N;               /* trip level; set by host = min(20, 3 * F_ref) */
    float i_max_A;
    float lp_alpha;             /* 1st-order filter on the load cell, 200 Hz @ 1 kHz */
} force_cfg_t;

typedef struct {
    fmode_t mode;
    float f_filt, f_prev, integ, f_ref_final, ramp_s, t_contact, t;
    float i_cmd;                /* coil current command (A) */
    bool  z_retract;            /* request to the Z stepper task */
} force_state_t;

void  force_init(force_state_t *s);
void  force_start(force_state_t *s, float f_ref_N, float ramp_s);
float force_loop_step(force_state_t *s, const force_cfg_t *c, float f_meas_N, float dt, fault_t *flt);

/* ---------------- thermal loop ---------------- */
typedef struct { float kp, ki, C_J_per_K, R_K_per_W, Ta, P_max_W, T_cut; } thermal_cfg_t;
typedef struct { float integ, T_set, ramp_C_s, ref, t; bool heater_enable; } thermal_state_t;

void  thermal_start(thermal_state_t *s, float T_set, float ramp_C_per_min, float T_now);
float thermal_step(thermal_state_t *s, const thermal_cfg_t *c, float T_meas, float dt, fault_t *flt);

/* ---------------- safety supervisor ---------------- */
typedef struct {
    bool estop_ok, door_closed, wdg_kick;
    float T_meas, f_meas;
    bool tc_open, loadcell_open;
} safety_in_t;

typedef struct {
    fault_t latched;
    bool motion_enable, heater_enable, plasma_enable;
    uint32_t wdg_ms;
} safety_t;

void safety_init(safety_t *s);
void safety_poll(safety_t *s, const safety_in_t *in, uint32_t dt_ms);
bool safety_reset(safety_t *s, const safety_in_t *in);   /* operator acknowledge */

extern const force_cfg_t   FORCE_CFG_DEFAULT;
extern const thermal_cfg_t THERMAL_CFG_DEFAULT;
#endif
