/* Host-side test of the firmware loops against simple plant models (same constants as software/hbedu/control.py).
 * Build: make test      Runs: force step response, force trip, anneal ramp, over-temperature cut-off, safety latch. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "../src/hbedu_fw.h"

static int fails = 0;
#define CHECK(cond, ...) do { if (!(cond)) { printf("FAIL: "); printf(__VA_ARGS__); printf("\n"); fails++; } \
                              else { printf("ok   "); printf(__VA_ARGS__); printf("\n"); } } while (0)

static double gauss(void) { double u = (rand() + 1.0) / (RAND_MAX + 2.0), v = (rand() + 1.0) / (RAND_MAX + 2.0);
                            return sqrt(-2 * log(u)) * cos(6.283185307 * v); }

/* VCM + flexure + contact plant, integrated at 10 us */
static double run_force(double dist_N, double dist_t, double *peak, double *final_F, double *overshoot, int *tripped)
{
    force_state_t s; force_cfg_t c = FORCE_CFG_DEFAULT; fault_t f = FLT_NONE;
    force_start(&s, 2.0f, 0.3f);
    const double m = 0.101, kf = 2000, cd = 6, kc = 5e5, cc = 40, surf = 200e-6, h = 1e-5;
    double x = surf - 30e-6, xs = x, v = 0, F = 0, tc = -1; *peak = 0; *overshoot = 0;
    for (int i = 0; i < 4500; i++) {
        double t = i * 1e-3;
        F = x > surf ? fmax(0, kc * (x - surf) + cc * v) : 0;
        float I = force_loop_step(&s, &c, (float)(F + 0.004 * gauss()), 1e-3f, &f);
        if (s.mode == F_APPROACH) xs += 20e-6 * 1e-3;
        if (s.z_retract) xs -= 2e-3 * 1e-3;
        if (s.mode == F_FORCE && tc < 0) tc = t;
        double u = I * c.kf_N_per_A - c.m_moving_kg * 9.81 + ((t >= dist_t && s.mode != F_TRIPPED) ? dist_N : 0);
        for (int k = 0; k < 100; k++) {
            double Fc = x > surf ? fmax(0, kc * (x - surf) + cc * v) : 0;
            double a = (u + kf * (xs - x) - cd * v - Fc) / m;
            v += a * h; x += v * h;
        }
        if (F > *peak) *peak = F;
        if (tc > 0 && dist_N == 0 && F - 2.0 > *overshoot) *overshoot = F - 2.0;
    }
    *final_F = F; *tripped = (f == FLT_E04_FORCE_OVER);
    return tc;
}

int main(void)
{
    srand(7);
    double pk, fin, ov; int tr;
    double tc = run_force(0, 99, &pk, &fin, &ov, &tr);
    CHECK(tc > 1.0 && tc < 3.0, "contact detected at %.3f s", tc);
    CHECK(fabs(fin - 2.0) < 0.02, "steady force %.3f N (target 2.000)", fin);
    CHECK(ov / 2.0 * 100 < 1.0, "overshoot %.2f %%", ov / 2.0 * 100);
    CHECK(!tr, "no trip in a normal bond");

    run_force(8.0, 3.4, &pk, &fin, &ov, &tr);
    CHECK(tr, "runaway coil current trips E04");
    CHECK(pk < 20.0, "peak %.2f N stays below the 20 N load-cell range", pk);
    CHECK(fin < 0.5, "unloaded after retract: %.3f N", fin);

    /* anneal: lumped hot plate */
    thermal_state_t ts; thermal_cfg_t tcfg = THERMAL_CFG_DEFAULT; fault_t tf = FLT_NONE;
    double T = 23, Tm = 23, maxover = 0;
    thermal_start(&ts, 300, 5, 23);
    for (int i = 0; i < 100 * 60 * 75; i++) {                 /* 75 min at 10 ms */
        Tm += (T - Tm) * 0.01 / 2.0;
        float P = thermal_step(&ts, &tcfg, (float)(Tm + 0.2 * gauss()), 0.01f, &tf);
        T += (P - (T - 23) / 2.066) / 5080.0 * 0.01;   /* v3 batch oven plant */
        if (ts.ref >= 300 && T - 300 > maxover) maxover = T - 300;
    }
    CHECK(fabs(T - 300) < 0.5 && maxover < 1.0, "anneal hold %.2f C, overshoot %.2f C", T, maxover);

    /* SSR welded on: heater full power regardless of command */
    double Tmax = T; tf = FLT_NONE;
    for (int i = 0; i < 100 * 60 * 30 && ts.heater_enable; i++) {
        Tm += (T - Tm) * 0.01 / 2.0;
        thermal_step(&ts, &tcfg, (float)Tm, 0.01f, &tf);
        T += (1000 - (T - 23) / 2.066) / 5080.0 * 0.01;
        if (T > Tmax) Tmax = T;
    }
    CHECK(tf == FLT_E06_OVERTEMP && Tmax < 330, "over-temperature cut at %.1f C (< 330 C fuse)", Tmax);

    /* safety latch */
    safety_t sf; safety_init(&sf);
    safety_in_t in = { .estop_ok = true, .door_closed = true, .wdg_kick = true, .T_meas = 25, .f_meas = 0 };
    safety_poll(&sf, &in, 1);
    CHECK(sf.motion_enable && sf.heater_enable, "all enabled when healthy");
    in.door_closed = false; safety_poll(&sf, &in, 1);
    CHECK(!sf.motion_enable && sf.latched == FLT_NONE, "door open = hold, no latch");
    in.door_closed = true; safety_poll(&sf, &in, 1);
    CHECK(sf.motion_enable, "door closed = resume");
    in.estop_ok = false; safety_poll(&sf, &in, 1);
    CHECK(sf.latched == FLT_E07_ESTOP && !sf.motion_enable && !sf.heater_enable, "E-stop latches E07");
    CHECK(!safety_reset(&sf, &in), "reset refused while E-stop pressed");
    in.estop_ok = true;
    CHECK(safety_reset(&sf, &in), "reset accepted after release");
    in.wdg_kick = false; for (int i = 0; i < 60; i++) safety_poll(&sf, &in, 1);
    CHECK(sf.latched == FLT_WATCHDOG, "missed force-loop ticks trip the watchdog");

    printf("\n%s (%d failure%s)\n", fails ? "FAILED" : "ALL PASSED", fails, fails == 1 ? "" : "s");
    return fails != 0;
}
