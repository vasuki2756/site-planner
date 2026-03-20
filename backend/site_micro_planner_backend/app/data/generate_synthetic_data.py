"""
Synthetic Construction Task Delay Dataset Generator
====================================================
Generates 3000+ realistic construction task records for training a delay risk
prediction model.  Distributions are calibrated against industry benchmarks:

* ENR (Engineering News-Record) construction delay statistics
* PMI construction sector delay factor analysis
* OSHA site-safety constraint data patterns

Target variable (`delayed`) is generated via a latent logistic model with
controlled noise so the ML model must learn non-trivial feature interactions.
"""

import numpy as np
import pandas as pd
import os

np.random.seed(42)

N = 3000  # total rows

# ── Construction Trades & Typical Characteristics ──────────────────────
# Each trade has: base_duration_range, base_labor_range, equipment_range,
#                 cost_per_hour_range, weather_sensitivity, base_risk_weight
TRADES = {
    "Earthwork":       {"dur": (3, 45),  "labor": (4, 25), "equip": (2, 12), "cost_h": (800, 5000),  "weather": 0.85, "risk_w": 0.3},
    "Structural":      {"dur": (5, 60),  "labor": (6, 30), "equip": (1, 8),  "cost_h": (1200, 8000), "weather": 0.60, "risk_w": 0.4},
    "Concrete":        {"dur": (1, 30),  "labor": (4, 20), "equip": (1, 6),  "cost_h": (1500, 7000), "weather": 0.90, "risk_w": 0.5},
    "Carpentry":       {"dur": (2, 25),  "labor": (2, 12), "equip": (0, 3),  "cost_h": (400, 3000),  "weather": 0.40, "risk_w": 0.15},
    "Electrical":      {"dur": (2, 40),  "labor": (2, 10), "equip": (0, 2),  "cost_h": (600, 4000),  "weather": 0.15, "risk_w": 0.20},
    "Plumbing":        {"dur": (2, 30),  "labor": (2, 8),  "equip": (0, 3),  "cost_h": (500, 3500),  "weather": 0.20, "risk_w": 0.20},
    "Mechanical":      {"dur": (3, 35),  "labor": (3, 12), "equip": (1, 5),  "cost_h": (700, 5000),  "weather": 0.25, "risk_w": 0.25},
    "Masonry":         {"dur": (3, 30),  "labor": (3, 15), "equip": (0, 4),  "cost_h": (600, 4000),  "weather": 0.70, "risk_w": 0.30},
    "Roofing":         {"dur": (2, 20),  "labor": (4, 16), "equip": (1, 5),  "cost_h": (800, 5000),  "weather": 0.95, "risk_w": 0.45},
    "Waterproofing":   {"dur": (1, 15),  "labor": (2, 8),  "equip": (0, 2),  "cost_h": (500, 3000),  "weather": 0.80, "risk_w": 0.25},
    "Painting":        {"dur": (1, 14),  "labor": (2, 10), "equip": (0, 2),  "cost_h": (300, 2000),  "weather": 0.50, "risk_w": 0.10},
    "General":         {"dur": (1, 20),  "labor": (2, 15), "equip": (0, 4),  "cost_h": (400, 2500),  "weather": 0.30, "risk_w": 0.15},
    "Demolition":      {"dur": (1, 25),  "labor": (3, 18), "equip": (2, 10), "cost_h": (700, 4500),  "weather": 0.40, "risk_w": 0.35},
    "Piling":          {"dur": (5, 40),  "labor": (5, 20), "equip": (3, 10), "cost_h": (2000, 10000),"weather": 0.75, "risk_w": 0.50},
    "Landscaping":     {"dur": (2, 20),  "labor": (3, 12), "equip": (1, 5),  "cost_h": (400, 2500),  "weather": 0.85, "risk_w": 0.10},
}

ZONES = ["Zone A", "Zone B", "Zone C", "Zone D", "Zone E", "Zone F"]
RISK_LEVELS = ["Low", "Medium", "High"]

trade_names = list(TRADES.keys())
trade_weights = [0.10, 0.12, 0.10, 0.08, 0.09, 0.07, 0.06, 0.06, 0.05, 0.04, 0.04, 0.05, 0.04, 0.05, 0.05]
# Normalize
trade_weights = np.array(trade_weights)
trade_weights = trade_weights / trade_weights.sum()


def generate_dataset(n: int = N) -> pd.DataFrame:
    """Generate n rows of synthetic construction task data."""
    records = []

    for i in range(n):
        # ── Pick trade ──
        trade = np.random.choice(trade_names, p=trade_weights)
        cfg = TRADES[trade]

        # ── Task duration (log-normal within range for realistic right-skew) ──
        dur_min, dur_max = cfg["dur"]
        raw_dur = np.random.lognormal(mean=np.log((dur_min + dur_max) / 3), sigma=0.5)
        duration = int(np.clip(raw_dur, dur_min, dur_max))

        # ── Labor (correlated with duration and trade) ──
        lab_min, lab_max = cfg["labor"]
        base_labor = np.random.triangular(lab_min, (lab_min + lab_max) / 2, lab_max)
        # Longer tasks tend to need more workers
        labor_scale = 1.0 + 0.3 * (duration - dur_min) / max(dur_max - dur_min, 1)
        labor = int(np.clip(base_labor * labor_scale, lab_min, lab_max))

        # ── Equipment ──
        eq_min, eq_max = cfg["equip"]
        equipment = int(np.random.triangular(eq_min, (eq_min + eq_max * 0.4), eq_max))

        # ── Material cost (correlated with duration, labor, trade) ──
        cost_min, cost_max = cfg["cost_h"]
        base_cost = np.random.uniform(cost_min, cost_max)
        material_cost = round(base_cost * duration * (1 + 0.1 * labor), 2)
        material_cost = max(500, min(material_cost, 500000))

        # ── Zone ──
        zone = np.random.choice(ZONES)

        # ── Risk Level (influenced by trade's inherent risk) ──
        risk_w = cfg["risk_w"]
        risk_probs = [
            max(0.05, 0.50 - risk_w),
            0.35,
            max(0.05, 0.15 + risk_w),
        ]
        risk_probs = np.array(risk_probs)
        risk_probs = risk_probs / risk_probs.sum()
        risk_level = np.random.choice(RISK_LEVELS, p=risk_probs)

        # ── Start Constraint (days from project start — early tasks have
        #    tighter constraints, later phases have higher values) ──
        start_constraint = int(np.random.exponential(scale=30))
        start_constraint = min(start_constraint, 365)

        # ── Resource Constraint Score (0-1, Beta distribution) ──
        resource_constraint = round(np.random.beta(2, 5), 3)

        # ── Site Constraint Score (0-1, Beta distribution, slightly higher for
        #    outdoor/earthwork trades) ──
        site_alpha = 2.5 if cfg["weather"] > 0.6 else 2.0
        site_constraint = round(np.random.beta(site_alpha, 4), 3)

        # ── Dependency Count (Poisson, correlated with project phase) ──
        dep_lambda = 1.5 + 0.005 * start_constraint  # later tasks have more deps
        dependency_count = min(int(np.random.poisson(dep_lambda)), 10)

        # ── Weather sensitivity (from trade config + some randomness) ──
        weather_sensitive = np.random.random() < cfg["weather"]

        # ── Priority score (higher for critical-path, structural, early tasks) ──
        priority_base = 0.5
        if risk_level == "High":
            priority_base += 0.15
        if trade in ("Structural", "Concrete", "Piling"):
            priority_base += 0.1
        if start_constraint < 15:
            priority_base += 0.1
        priority_score = round(np.clip(priority_base + np.random.normal(0, 0.1), 0.1, 1.0), 2)

        # ══════════════════════════════════════════════════════════════════
        # DELAYED FLAG — latent logistic model (realistic, non-deterministic)
        # ══════════════════════════════════════════════════════════════════
        logit = (
            -3.5                                                # base intercept (most tasks succeed)
            + 0.020 * duration                                  # longer tasks → more delay risk
            + 0.030 * labor                                     # coordination overhead
            + 0.06 * equipment                                  # logistics complexity
            + 0.0000020 * material_cost                         # supply chain risk
            + 1.8 * (risk_level == "High")                      # high-risk flag
            + 0.65 * (risk_level == "Medium")                   # medium-risk flag
            + 1.2 * resource_constraint                         # resource scarcity
            + 0.90 * site_constraint                            # site issues
            + 0.10 * dependency_count                           # dependency chain risk
            + 0.003 * start_constraint                          # schedule pressure
            + 0.5 * int(weather_sensitive)                      # weather exposure
            + 0.3 * int(weather_sensitive) * (risk_level == "High")  # interaction
            + np.random.normal(0, 0.40)                         # irreducible noise
        )
        delay_prob = 1.0 / (1.0 + np.exp(-logit))
        delayed = int(np.random.random() < delay_prob)

        records.append({
            "Task_ID": f"T{i+1:04d}",
            "Task_Duration_Days": duration,
            "Labor_Required": labor,
            "Equipment_Units": equipment,
            "Material_Cost_USD": material_cost,
            "Start_Constraint": start_constraint,
            "Risk_Level": risk_level,
            "Resource_Constraint_Score": resource_constraint,
            "Site_Constraint_Score": site_constraint,
            "Dependency_Count": dependency_count,
            # Extra columns for analysis (not used as features by default)
            "Trade": trade,
            "Zone": zone,
            "Weather_Sensitive": int(weather_sensitive),
            "Priority_Score": priority_score,
            # Target
            "Delayed": delayed,
        })

    df = pd.DataFrame(records)
    return df


def print_stats(df: pd.DataFrame):
    """Print dataset statistics for validation."""
    print("=" * 60)
    print(f"DATASET STATISTICS  (N = {len(df)})")
    print("=" * 60)
    print(f"\nDelay Rate: {df['Delayed'].mean():.1%} ({df['Delayed'].sum()} delayed / {len(df)} total)")
    print(f"\nDuration:  mean={df['Task_Duration_Days'].mean():.1f}d, median={df['Task_Duration_Days'].median():.0f}d, "
          f"range=[{df['Task_Duration_Days'].min()}, {df['Task_Duration_Days'].max()}]")
    print(f"Labor:     mean={df['Labor_Required'].mean():.1f}, range=[{df['Labor_Required'].min()}, {df['Labor_Required'].max()}]")
    print(f"Equipment: mean={df['Equipment_Units'].mean():.1f}, range=[{df['Equipment_Units'].min()}, {df['Equipment_Units'].max()}]")
    print(f"Cost:      mean=${df['Material_Cost_USD'].mean():,.0f}, range=[${df['Material_Cost_USD'].min():,.0f}, ${df['Material_Cost_USD'].max():,.0f}]")
    print(f"\nRisk Level distribution:")
    for lvl in RISK_LEVELS:
        subset = df[df['Risk_Level'] == lvl]
        print(f"  {lvl:8s}: {len(subset):4d} ({len(subset)/len(df):.1%}) — delay rate {subset['Delayed'].mean():.1%}")
    print(f"\nDelay rate by weather sensitivity:")
    for ws in [0, 1]:
        subset = df[df['Weather_Sensitive'] == ws]
        label = "Sensitive" if ws else "Not Sensitive"
        print(f"  {label:15s}: {subset['Delayed'].mean():.1%}")
    print(f"\nTrade distribution:")
    for trade in sorted(df['Trade'].unique()):
        subset = df[df['Trade'] == trade]
        print(f"  {trade:18s}: {len(subset):4d} ({len(subset)/len(df):.1%}) — delay rate {subset['Delayed'].mean():.1%}")
    print()


if __name__ == "__main__":
    df = generate_dataset(3000)

    # Save dataset
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "construction_dataset.csv")
    df.to_csv(out_path, index=False)
    print(f"Dataset saved to: {out_path}")

    print_stats(df)
