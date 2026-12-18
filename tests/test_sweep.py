"""
Parameter sweep: run the model over every crop, water source, irrigation type
and a wide salinity range, and check nothing breaks or comes out nonsensical.

Run from the repo root:  python tests/test_sweep.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mizan import CROPS, scenarios  # noqa: E402

ECS = [0.5, 1, 2, 2.7, 4, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50]
problems = []
runs = 0

for crop in CROPS:
    for source in ("ro", "well", "tse", "municipal"):
        for irrigation in ("drip", "surface"):
            for ec in ECS:
                for recovery in (0.3, 0.5, 0.8):
                    for current in (5, 40, 500):
                        tag = f"{crop}/{source}/{irrigation}/EC{ec}/r{recovery}/q{current}"
                        runs += 1
                        try:
                            info, rows = scenarios(ec, current, crop, 100, 64, 0.6,
                                                   irrigation, source, recovery)
                        except Exception as e:  # any crash is a bug
                            problems.append(f"{tag}: {type(e).__name__}: {e}")
                            continue

                        if info["need"] is not None and not (0 < info["need"] < 1e6):
                            problems.append(f"{tag}: odd need {info['need']}")
                        if not 0 <= info["yield_loss"] <= 100:
                            problems.append(f"{tag}: yield loss {info['yield_loss']}")
                        # never recommend water for a crop the water can't sustain
                        if source != "ro" and info["yield_loss"] >= 50 and info["need"] is not None:
                            problems.append(f"{tag}: recommends water despite {info['yield_loss']:.0f}% loss")

                        for name, r, pond, note in rows:
                            if r is None:
                                continue
                            for k in ("applied", "pumped", "water_in", "brine", "salt_brine",
                                      "salt_field", "salt_total", "ecw"):
                                v = r[k]
                                if not math.isfinite(v) or v < -1e-9:
                                    problems.append(f"{tag} {name}: {k}={v}")
                            # lr is either a valid fraction, or inf meaning "no leaching
                            # can keep this crop within tolerance" (flagged, never used)
                            if not (0 <= r["lr"] < 1 or r["lr"] == float("inf")):
                                problems.append(f"{tag} {name}: lr={r['lr']}")
                            if r["lr"] == float("inf") and name.startswith("B"):
                                problems.append(f"{tag} {name}: recommended despite infeasible lr")
                            # bought-in water: no pumping, no brine, all salt goes to the field
                            if source in ("tse", "municipal") and (r["pumped"] != 0 or r["brine"] != 0):
                                problems.append(f"{tag} {name}: external water shows pumping/brine")
                            # salt conservation: brine + field = total
                            if abs(r["salt_brine"] + r["salt_field"] - r["salt_total"]) > 1e-6:
                                problems.append(f"{tag} {name}: salt not conserved")

print(f"{runs} runs, {len(problems)} problems")
for p in problems[:30]:
    print("  ", p)
sys.exit(1 if problems else 0)
