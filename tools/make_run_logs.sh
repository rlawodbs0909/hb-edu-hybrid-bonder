#!/usr/bin/env bash
# Regenerate simulation/run_logs: hardware-fault scenarios and recipe-deviation scenarios (v3).
set -u
cd "$(dirname "$0")/../software"
OUT=../simulation/run_logs
rm -rf "$OUT"; mkdir -p "$OUT"
run() { name=$1; shift; mkdir -p "$OUT/$name"; python -m hbedu run --out "$OUT/$name" "$@" > "$OUT/$name/console.txt" 2>&1; echo "$name: $(tail -1 "$OUT/$name/console.txt" | cut -c1-110)"; }
run normal
for f in coupon particle qtime align force door overtemp estop void; do run "$f" --fault "$f"; done
run rcp_weak_plasma      --set plasma_power_W=40
run rcp_short_rinse      --set preclean_s=60,spin_dry_rpm=1000
run rcp_pressure_robot   --set plasma_Pa=150,robot_speed_pct=95
run rcp_force_7N         --set bond_force_N=7
run rcp_force_5N         --set bond_force_N=5
run rcp_low_force        --set bond_force_N=0.8
run rcp_wait_50min       --set bonder_wait_min=50
run rcp_tight_align      --set align_tol_um=0.1
run rcp_hot_oven         --set anneal_T_C=360,anneal_ramp_C_per_min=20,oven_n2_lpm=5
run rcp_cold_oven        --set anneal_T_C=220
