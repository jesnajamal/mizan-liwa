r"""
Mizan Liwa - farm water and salt balance for groundwater farms (v0.4)
Research prototype: estimates for comparing options, not field-validated advice.

Farms in Al Dhafra pump saline groundwater. Most palm farms use it directly;
others desalinate it with a small reverse osmosis (RO) unit, and some release
the reject brine onto the ground. This model follows the water and the salt
for one farm (the RO case is drawn below; direct well water, TSE and
municipal supply skip the RO step):

    well --> RO --> product water --> field (crop + leaching)
         \      \-> brine ----------> disposal point (concentrated)
          \-> raw well water (optional blend) --> field

Salt is conserved. Everything pumped out of the well ends up either in the
brine (concentrated in one spot) or in the field (spread through the root
zone, partly leached down). The model reports both pathways and compares
management options:

    A  current practice
    B  irrigate to calculated crop need (FAO-56 style)
    C  B + blend some raw well water, with the blend share chosen to
       minimise groundwater pumping, under crop salinity limits and the
       extra leaching that saltier water needs (FAO-29)
    D  C + lined evaporation pond for the brine

Run:
    python mizan.py
    python mizan.py --well-ec 12 --current 40 --trees 100 --irrigation drip

Every default is an illustrative assumption (see ASSUMPTIONS and the README),
not a field measurement.
"""

import argparse
import sys

ASSUMPTIONS = {
    "tds_per_ec": 670,      # mg/L per dS/m, rough conversion for saline water
    "rejection": 0.98,      # RO salt rejection
    "et0_mm_yr": 2000,      # reference ET, UAE is above ~2000 mm/yr; annual average used (no seasons yet)
    "kc": 0.95,             # crop coefficient, mature date palm (FAO-56)
    "efficiency": {"drip": 0.90, "surface": 0.60},  # typical application efficiency
    "pond_evap_m_yr": 2.0,  # net evaporation from a brine pond, m/yr (brine evaporates slower than fresh water)
    "liner_aed_m2": 30,     # HDPE liner, AED/m2 installed - placeholder until we get a quote
}

# FAO Irrigation & Drainage Paper 29 (Ayers & Westcot 1985), Table 4.
# ece_t   : soil salinity (ECe, dS/m) with no yield loss
# ece_max : ECe at which yield drops to zero
# ecw_t   : irrigation water salinity (ECw, dS/m) for no yield loss
# b       : % yield lost per dS/m of ECe above ece_t
CROPS = {
    "date_palm": {"ece_t": 4.0, "ece_max": 32.0, "ecw_t": 2.7, "b": 3.6},
    "tomato":    {"ece_t": 2.5, "ece_max": 12.5, "ecw_t": 1.7, "b": 9.9},
    "cucumber":  {"ece_t": 2.5, "ece_max": 10.0, "ecw_t": 1.7, "b": 13.0},
    "alfalfa":   {"ece_t": 2.0, "ece_max": 16.0, "ecw_t": 1.3, "b": 7.3},
}


def yield_loss(ecw, crop):
    """
    Rough expected yield loss (%) from irrigation water salinity, FAO-29.
    Uses ECe ~ 1.5 x ECw (typical for 15-20% leaching). Only a rough guide.
    """
    c = CROPS[crop]
    ece = 1.5 * ecw
    return max(0.0, min(100.0, c["b"] * (ece - c["ece_t"])))


def leaching_req(ecw, crop, irrigation):
    """
    Leaching requirement (fraction of applied water that must drain below
    the root zone), FAO-29:
      surface / basin : LR = ECw / (5*ECe_t - ECw)
      drip (high-frequency) : LR = ECw / (2 * max ECe)
    """
    c = CROPS[crop]
    if irrigation == "drip":
        lr = ecw / (2 * c["ece_max"])
    else:
        denom = 5 * c["ece_t"] - ecw
        if denom <= 0:
            return float("inf")      # no amount of leaching keeps the root zone within tolerance
        lr = ecw / denom
    return lr if lr < 1 else float("inf")


def crop_need_m3_day(trees, area_m2, cover, irrigation="drip", a=ASSUMPTIONS):
    """Net crop water need (before leaching), m3/day, annual average."""
    kr = max(0.3, min(1.0, cover + 0.5 * (1 - cover)))  # partial wetting reduction for drip
    etc_mm = a["et0_mm_yr"] / 365 * a["kc"] * kr
    return trees * area_m2 * etc_mm / 1000 / a["efficiency"][irrigation]


def balance(applied, f, well_ec, recovery, crop, irrigation, a=ASSUMPTIONS):
    """
    Water and salt flows for one day.
    applied : irrigation water applied to the field, m3/day
    f       : share of applied water that is raw (undesalinated) well water
    """
    tds = a["tds_per_ec"]
    ec_prod = well_ec * (1 - a["rejection"])
    ecw = f * well_ec + (1 - f) * ec_prod

    product = (1 - f) * applied
    feed = product / recovery
    brine = feed - product
    pumped = feed + f * applied

    c_well = well_ec * tds                       # g/m3
    salt_pumped = pumped * c_well / 1000         # kg/day
    salt_field = applied * ecw * tds / 1000      # kg/day, spread over the root zone
    salt_brine = salt_pumped - salt_field        # kg/day, concentrated at disposal point
    c_brine = salt_brine * 1000 / brine if brine > 0 else 0

    return {
        "applied": applied, "f": f, "ecw": ecw, "pumped": pumped,
        "water_in": pumped,                      # water the farm takes in (here: from the aquifer)
        "brine": brine, "c_brine": c_brine,
        "salt_brine": salt_brine, "salt_field": salt_field,
        "salt_total": salt_pumped,
        "lr": leaching_req(ecw, crop, irrigation),
    }


def external_balance(applied, ec, crop, irrigation, a=ASSUMPTIONS):
    """
    Water bought in from outside the farm (TSE, municipal/desalinated supply).
    No groundwater is pumped and no brine is made on the farm, but the salt
    in that water still lands in the root zone, so it is counted as salt
    brought onto the farm.
    """
    salt = applied * ec * a["tds_per_ec"] / 1000     # kg/day
    return {
        "applied": applied, "f": 1.0, "ecw": ec, "pumped": 0.0,
        "water_in": applied,
        "brine": 0.0, "c_brine": 0.0,
        "salt_brine": 0.0, "salt_field": salt, "salt_total": salt,
        "lr": leaching_req(ec, crop, irrigation),
    }


def best_blend(need, well_ec, recovery, crop, irrigation, step=0.005):
    """
    Choose the raw-water share f that minimises pumping, given that saltier
    water needs more leaching. Constraint: ECw <= crop's no-yield-loss ECw.
    Simple grid search - the problem is 1-D and cheap.
    """
    best = None
    f = 0.0
    while f <= 1.0 + 1e-9:
        ec_prod = well_ec * (1 - ASSUMPTIONS["rejection"])
        ecw = f * well_ec + (1 - f) * ec_prod
        if ecw > CROPS[crop]["ecw_t"]:
            break
        lr = leaching_req(ecw, crop, irrigation)
        applied = need / (1 - lr)
        b = balance(applied, f, well_ec, recovery, crop, irrigation)
        if best is None or b["pumped"] < best["pumped"]:
            best = b
        f += step
    return best


def scenarios(well_ec, current, crop="date_palm", trees=100, area=64, cover=0.6,
              irrigation="drip", source="ro", recovery=0.5):
    """
    Build the option table for one farm.
    source = "ro"        : farm desalinates all irrigation water now
             "well"      : farm irrigates straight from the well (no RO)
             "tse"       : treated sewage effluent supplied to the farm
             "municipal" : municipal / desalinated supply
    For "tse" and "municipal", well_ec is the EC of that supply water.
    Returns (need_info, rows). Each row: name, balance dict, pond flag, note.
    """
    kw = dict(well_ec=well_ec, recovery=recovery, crop=crop, irrigation=irrigation)
    need = crop_need_m3_day(trees, area, cover, irrigation)
    rows = []

    if source in ("well", "tse", "municipal"):
        if source == "well":
            build = lambda q: balance(q, 1.0, **kw)
        else:
            build = lambda q: external_balance(q, well_ec, crop, irrigation)
        A = build(current)
        lr = leaching_req(well_ec, crop, irrigation)
        yl = yield_loss(well_ec, crop)
        rows.append(("A  current practice", A, False, ""))
        # don't recommend a water amount for a crop this water can't sustain
        feasible = lr < 0.9 and yl < 50
        if feasible:
            B = build(need / (1 - lr))
            rows.append(("B  estimated crop need", B, False, ""))
        else:
            rows.append(("B  estimated crop need", None, False,
                         "not meaningful: water too salty for this crop without desalination"))
        info = {"need": need / (1 - lr) if feasible else None, "lr": lr, "yield_loss": yl}
        return info, rows

    A = balance(current, 0.0, **kw)
    lr0 = leaching_req(A["ecw"], crop, irrigation)
    B = balance(need / (1 - lr0), 0.0, **kw)
    C = best_blend(need, **kw)
    rows += [("A  current practice", A, False, ""),
             ("B  estimated crop need", B, False, ""),
             (f"C  B + blend {C['f']:.0%} raw water", C, False, ""),
             ("D  C + lined brine pond", C, True, "")]
    info = {"need": B["applied"], "lr": lr0, "yield_loss": yield_loss(C["ecw"], crop),
            "pond_m2": C["brine"] * 365 / ASSUMPTIONS["pond_evap_m_yr"]}
    return info, rows


def check_inputs(args):
    errors = []
    if not 0 < args.recovery < 1:
        errors.append("--recovery must be between 0 and 1 (e.g. 0.5)")
    if args.well_ec <= 0 or args.well_ec > 60:
        errors.append("--well-ec should be a groundwater EC in dS/m (0-60)")
    if args.current <= 0:
        errors.append("--current must be > 0 m3/day")
    if args.trees <= 0 or args.area <= 0:
        errors.append("--trees and --area must be > 0")
    if not 0 < args.cover <= 1:
        errors.append("--cover must be between 0 and 1")
    if errors:
        sys.exit("Input error:\n  " + "\n  ".join(errors))


def main():
    ap = argparse.ArgumentParser(description="Mizan Liwa farm water/salt balance")
    ap.add_argument("--well-ec", type=float, default=12, help="well water EC, dS/m")
    ap.add_argument("--recovery", type=float, default=0.5, help="RO recovery, 0-1")
    ap.add_argument("--current", type=float, default=40, help="current irrigation (all RO water), m3/day")
    ap.add_argument("--crop", default="date_palm", choices=CROPS.keys())
    ap.add_argument("--trees", type=int, default=100)
    ap.add_argument("--area", type=float, default=64, help="area per tree, m2 (8x8 = 64)")
    ap.add_argument("--cover", type=float, default=0.6, help="canopy cover fraction")
    ap.add_argument("--irrigation", default="drip", choices=["drip", "surface"])
    ap.add_argument("--source", default="ro", choices=["ro", "well", "tse", "municipal"],
                    help="ro = desalinate well water, well = straight from the well, "
                         "tse = treated sewage effluent, municipal = municipal supply "
                         "(for tse/municipal, --well-ec is that water's EC)")
    args = ap.parse_args()
    check_inputs(args)

    info, rows = scenarios(args.well_ec, args.current, args.crop, args.trees,
                           args.area, args.cover, args.irrigation, args.source,
                           args.recovery)

    src = {"ro": "all water desalinated (RO)", "well": "straight from the well, no RO",
           "tse": "TSE (treated water)", "municipal": "municipal supply"}[args.source]
    print(f"\nWater EC {args.well_ec} dS/m | {src} | {args.trees} x {args.crop} | {args.irrigation}")
    if info["need"] is None:
        print("Crop need: not meaningful - this water is too salty for this crop without desalination")
    else:
        print(f"Calculated crop need (incl. leaching): {info['need']:.1f} m3/day "
              f"vs current {args.current:.1f} m3/day")
    if info["yield_loss"] >= 0.5:
        print(f"Note: at this water salinity expect roughly {info['yield_loss']:.0f}% yield loss (FAO-29, rough)")
    print()

    yr = 365
    A = rows[0][1]
    print(f"{'option':28s}{'pumped':>10s}{'ECw':>6s}{'brine-spot':>12s}{'field':>8s}{'total salt':>12s}{'vs A':>7s}")
    print(f"{'':28s}{'m3/yr':>10s}{'dS/m':>6s}{'t/yr':>12s}{'t/yr':>8s}{'mobilised t':>12s}{'':>7s}")
    for name, r, pond, note in rows:
        if r is None:
            print(f"{name:28s}  -- {note}")
            continue
        spot = r["salt_brine"] * yr / 1000      # for D this salt is held in the pond, not gone
        chg = (r["water_in"] - A["water_in"]) / A["water_in"]
        print(f"{name:28s}{r['pumped']*yr:>10,.0f}{r['ecw']:>6.1f}{spot:>12,.0f}"
              f"{r['salt_field']*yr/1000:>8,.0f}{r['salt_total']*yr/1000:>12,.0f}{chg:>7.0%}")

    print("Options B-D are calculated scenarios, not irrigation schedules. With salty water, "
          "more irrigation also means more salt delivered to the field.")
    if "pond_m2" in info:
        p = info["pond_m2"]
        print(f"\nPond for option D: ~{p:,.0f} m2, liner ~AED {p*ASSUMPTIONS['liner_aed_m2']:,.0f} "
              f"(placeholder price). In D the brine salt is not gone: it is stored in the pond and needs managing later.")
    print("brine-spot = salt in the RO brine (on the ground, collected, or stored in a pond in D); "
          "field = salt carried by irrigation "
          "water into the root zone;\ntotal = all salt pumped from the aquifer and moved around by the farm.")

if __name__ == "__main__":
    main()
