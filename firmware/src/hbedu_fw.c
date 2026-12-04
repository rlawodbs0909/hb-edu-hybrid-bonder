#include "hbedu_fw.h"

#define CLAMP(x, lo, hi) ((x) < (lo) ? (lo) : (x) > (hi) ? (hi) : (x))
#define G 9.81f

const force_cfg_t FORCE_CFG_DEFAULT = {
    .kp = 0.25f, .ki = 25.0f, .i_clamp = 0.5f,
    .kf_N_per_A = 10.0f, .m_moving_kg = 0.081f,
    .contact_N = 0.05f, .contact_dFdt = 2.0f,
    .trip_N = 6.0f, .i_max_A = 2.5f,
    .lp_alpha = 0.2846f            /* exp(-2*pi*200*1e-3) */
};

const thermal_cfg_t THERMAL_CFG_DEFAULT = {
    .kp = 190.0f, .ki = 0.3f, .C_J_per_K = 5080.0f, .R_K_per_W = 2.066f,   /* v4: tool C batch oven */
    .Ta = 23.0f, .P_max_W = 1000.0f, .T_cut = 320.0f
};

/* =============================== force loop (1 kHz) =============================== */
void force_init(force_state_t *s)
{
    *s = (force_state_t){0};
    s->mode = F_IDLE;
}

void force_start(force_state_t *s, float f_ref_N, float ramp_s)
{
    force_init(s);
    s->mode = F_APPROACH;           /* Z stepper creeps at 20 um/s until contact is detected */
    s->f_ref_final = f_ref_N;
    s->ramp_s = ramp_s > 1e-3f ? ramp_s : 1e-3f;
}

/* returns coil current command (A). Gravity of the moving VCM part is fed forward so the PI only
 * sees the contact force error. On a trip the current goes to 0 and the Z axis retracts. */
float force_loop_step(force_state_t *s, const force_cfg_t *c, float f_meas_N, float dt, fault_t *flt)
{
    s->t += dt;
    s->f_filt = c->lp_alpha * s->f_filt + (1.0f - c->lp_alpha) * f_meas_N;
    float dFdt = (s->f_filt - s->f_prev) / dt;
    s->f_prev = s->f_filt;
    float u_N = 0.0f;

    if (s->mode != F_TRIPPED && s->f_filt > c->trip_N) {
        s->mode = F_TRIPPED;
        s->z_retract = true;
        if (flt) *flt = FLT_E04_FORCE_OVER;
    }
    switch (s->mode) {
    case F_APPROACH:
        if (s->f_filt > c->contact_N && dFdt > c->contact_dFdt) {
            s->mode = F_FORCE;
            s->t_contact = s->t;
            s->integ = 0.0f;
        }
        break;
    case F_FORCE: {
        float k = (s->t - s->t_contact) / s->ramp_s;
        float ref = s->f_ref_final * (k < 1.0f ? k : 1.0f);
        float e = ref - s->f_filt;
        s->integ = CLAMP(s->integ + e * dt, -c->i_clamp, c->i_clamp);
        u_N = c->kp * e + c->ki * s->integ;
        break;
    }
    default:
        break;
    }
    float i = (s->mode == F_TRIPPED || s->mode == F_IDLE) ? 0.0f
              : (u_N + c->m_moving_kg * G) / c->kf_N_per_A;     /* gravity feed-forward */
    s->i_cmd = CLAMP(i, -c->i_max_A, c->i_max_A);
    return s->i_cmd;
}

/* =============================== thermal loop (100 Hz) =============================== */
void thermal_start(thermal_state_t *s, float T_set, float ramp_C_per_min, float T_now)
{
    *s = (thermal_state_t){0};
    s->T_set = T_set;
    s->ramp_C_s = ramp_C_per_min / 60.0f;
    s->ref = T_now;
    s->heater_enable = true;
}

/* returns heater power command (W); the SSR task turns it into on/off half-cycles */
float thermal_step(thermal_state_t *s, const thermal_cfg_t *c, float T_meas, float dt, fault_t *flt)
{
    s->t += dt;
    float dref = 0.0f;
    if (s->ref < s->T_set) {
        s->ref += s->ramp_C_s * dt;
        dref = s->ramp_C_s;
        if (s->ref > s->T_set) s->ref = s->T_set;
    }
    if (T_meas > c->T_cut) {
        s->heater_enable = false;
        if (flt) *flt = FLT_E06_OVERTEMP;
    }
    if (!s->heater_enable) return 0.0f;
    float e = s->ref - T_meas;
    float P = c->C_J_per_K * dref + (s->ref - c->Ta) / c->R_K_per_W + c->kp * e + c->ki * s->integ;
    if (P > 0.0f && P < c->P_max_W) s->integ += e * dt;     /* conditional integration (anti-windup) */
    return CLAMP(P, 0.0f, c->P_max_W);
}

/* =============================== safety supervisor =============================== */
void safety_init(safety_t *s)
{
    *s = (safety_t){0};
    s->latched = FLT_NONE;
}

static void trip(safety_t *s, fault_t f)
{
    if (s->latched == FLT_NONE || f == FLT_E07_ESTOP) s->latched = f;
}

void safety_poll(safety_t *s, const safety_in_t *in, uint32_t dt_ms)
{
    s->wdg_ms = in->wdg_kick ? 0 : s->wdg_ms + dt_ms;
    if (!in->estop_ok) trip(s, FLT_E07_ESTOP);
    if (in->tc_open || in->loadcell_open) trip(s, FLT_SENSOR);
    if (in->T_meas > THERMAL_CFG_DEFAULT.T_cut) trip(s, FLT_E06_OVERTEMP);
    if (in->f_meas > 20.0f) trip(s, FLT_E04_FORCE_OVER);
    if (s->wdg_ms > 50) trip(s, FLT_WATCHDOG);      /* force loop missed > 50 cycles */

    bool hold = !in->door_closed;                     /* door: hold, not a latched fault */
    bool ok = (s->latched == FLT_NONE);
    s->motion_enable = ok && !hold;
    s->plasma_enable = ok && !hold;
    s->heater_enable = ok && s->latched != FLT_E06_OVERTEMP;  /* heater may keep running with door open (closed lid) */
}

bool safety_reset(safety_t *s, const safety_in_t *in)
{
    if (!in->estop_ok || in->tc_open || in->loadcell_open) return false;
    if (s->latched == FLT_E06_OVERTEMP && in->T_meas > 300.0f) return false;   /* must cool first */
    s->latched = FLT_NONE;
    s->wdg_ms = 0;
    return true;
}
