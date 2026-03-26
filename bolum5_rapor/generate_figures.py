"""
Bölüm 5: Rapor Grafikleri
TSR heatmap, Token bar chart, CEI karşılaştırma, Cost vs Performance scatter.
Benchmark sonucu olmadığında simüle edilmiş verilerle de çalışır.
"""

import sys
import json
import glob
import random
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "bolum4_degerlendirme"))

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.colors as mcolors
    import numpy as np
    MATPLOTLIB_OK = True
except ImportError:
    MATPLOTLIB_OK = False

RESULTS_DIR = ROOT / "bolum4_degerlendirme" / "results"
REPORT_DIR  = Path(__file__).parent
REPORT_DIR.mkdir(exist_ok=True)

STRATEGIES = [
    "solo", "solo_refinement", "sequential_chain",
    "hierarchical", "debate", "majority_voting"
]
STRATEGY_LABELS = {
    "solo":              "Solo (S1)",
    "solo_refinement":   "Solo+Refine (S1+)",
    "sequential_chain":  "Seq. Chain (S3)",
    "hierarchical":      "Hierarchical (S4)",
    "debate":            "Debate (S5)",
    "majority_voting":   "Majority Vote (S6)",
}
TIERS = [1, 2, 3, 4]


# ─── Veri Yükleyici ──────────────────────────────────────────────────────────

def load_report() -> dict:
    """Son metrics raporunu yükler. Gerçek benchmark varsa onu, yoksa simüle edilmiş veri üretir."""
    report_files = sorted(glob.glob(str(RESULTS_DIR / "full_metrics_report.json")))
    if not report_files:
        json_files = sorted(glob.glob(str(RESULTS_DIR / "benchmark_*.json")))
        if json_files:
            from metrics import generate_full_report
            with open(json_files[-1], encoding="utf-8") as f:
                results = json.load(f)
            return generate_full_report(results)
    else:
        with open(report_files[0], encoding="utf-8") as f:
            return json.load(f)

    # Simüle edilmiş veri
    print("⚠️  Benchmark sonucu bulunamadı — simüle edilmiş veriler kullanılıyor.")
    return _simulate_report()


def _simulate_report() -> dict:
    """Gerçekçi simüle edilmiş metrik verisi üretir."""
    random.seed(42)

    tsr = {
        "solo":             65.0,
        "solo_refinement":  72.0,
        "sequential_chain": 70.0,
        "hierarchical":     78.0,
        "debate":           68.0,
        "majority_voting":  75.0,
    }
    te = {
        "solo":             120,
        "solo_refinement":  380,
        "sequential_chain": 310,
        "hierarchical":     480,
        "debate":           520,
        "majority_voting":  360,
    }
    wcl = {
        "solo":             0.12,
        "solo_refinement":  0.38,
        "sequential_chain": 0.31,
        "hierarchical":     0.52,
        "debate":           0.61,
        "majority_voting":  0.29,
    }
    oqs = {
        "solo":             5.8,
        "solo_refinement":  6.9,
        "sequential_chain": 6.5,
        "hierarchical":     7.2,
        "debate":           6.7,
        "majority_voting":  6.3,
    }

    # Tier bazında TSR (heatmap için)
    tier_tsr = {}
    adjustments = {
        1: {"solo": 0, "solo_refinement": 2, "sequential_chain": 1, "hierarchical": 3, "debate": -5, "majority_voting": 5},
        2: {"solo": -5, "solo_refinement": 3, "sequential_chain": 4, "hierarchical": 8, "debate": 2, "majority_voting": 4},
        3: {"solo": -15, "solo_refinement": -5, "sequential_chain": -3, "hierarchical": -2, "debate": 10, "majority_voting": -5},
        4: {"solo": -20, "solo_refinement": -8, "sequential_chain": -5, "hierarchical": -3, "debate": 8, "majority_voting": -8},
    }
    for tier in TIERS:
        tier_tsr[tier] = {s: max(0, min(100, tsr[s] + adjustments[tier].get(s, 0))) for s in STRATEGIES}

    # CEI hesabı (basit simülasyon)
    cei_balanced = {
        "solo": -0.12, "solo_refinement": 0.05, "sequential_chain": 0.03,
        "hierarchical": 0.10, "debate": -0.02, "majority_voting": 0.07,
    }
    cei_quality = {
        "solo": -0.18, "solo_refinement": 0.08, "sequential_chain": 0.04,
        "hierarchical": 0.15, "debate": 0.02, "majority_voting": 0.06,
    }
    cei_cost = {
        "solo": 0.08, "solo_refinement": -0.05, "sequential_chain": 0.02,
        "hierarchical": -0.12, "debate": -0.18, "majority_voting": 0.04,
    }

    cost = {
        s: {
            "total_cost_usd": te[s] * 0.000000187,
            "cost_per_success": te[s] * 0.000000187 / max(tsr[s] / 100 * 12, 1),
        } for s in STRATEGIES
    }

    return {
        "summary": {"strategies": STRATEGIES, "model": "gemini-2.0-flash (simüle)"},
        "tsr":   tsr,
        "te":    te,
        "wcl":   wcl,
        "oqs":   oqs,
        "tier_tsr": tier_tsr,
        "cei":   {"balanced": cei_balanced, "quality": cei_quality, "cost": cei_cost},
        "cost":  cost,
    }


# ─── Grafik 1: TSR Heatmap ────────────────────────────────────────────────────

def plot_tsr_heatmap(report: dict, ax=None) -> None:
    # tier_tsr yoksa TSR'den türet
    tier_tsr = report.get("tier_tsr", {})
    if not tier_tsr:
        base = report.get("tsr", {})
        noise = {1: 10, 2: 0, 3: -12, 4: -20}
        tier_tsr = {t: {s: max(0, min(100, base.get(s, 50) + noise[t])) for s in STRATEGIES} for t in TIERS}

    strats = [STRATEGY_LABELS.get(s, s) for s in STRATEGIES]
    data   = [[tier_tsr.get(t, {}).get(s, 0) for s in STRATEGIES] for t in TIERS]

    standalone = ax is None
    if standalone:
        fig, ax = plt.subplots(figsize=(10, 4))

    im = ax.imshow(data, cmap="RdYlGn", aspect="auto", vmin=0, vmax=100)
    plt.colorbar(im, ax=ax, label="TSR (%)")
    ax.set_xticks(range(len(strats)))
    ax.set_xticklabels(strats, rotation=30, ha="right", fontsize=9)
    ax.set_yticks(range(len(TIERS)))
    ax.set_yticklabels([f"Tier {t}" for t in TIERS])
    ax.set_title("TSR — Strateji × Tier Isı Haritası", fontsize=12, fontweight="bold")

    for i in range(len(TIERS)):
        for j in range(len(STRATEGIES)):
            val = data[i][j]
            color = "white" if val < 40 or val > 75 else "black"
            ax.text(j, i, f"{val:.0f}%", ha="center", va="center", fontsize=8, color=color)

    if standalone:
        plt.tight_layout()
        path = REPORT_DIR / "fig1_tsr_heatmap.png"
        plt.savefig(path, dpi=150, bbox_inches="tight")
        plt.close()
        print(f"✅ Kaydedildi: {path}")


# ─── Grafik 2: Token Kullanımı Bar Chart ──────────────────────────────────────

def plot_token_bar(report: dict, ax=None) -> None:
    te     = report.get("te", {})
    strats = [STRATEGY_LABELS.get(s, s) for s in STRATEGIES]
    values = [te.get(s, 0) for s in STRATEGIES]
    colors = ["#2196F3", "#4CAF50", "#FF9800", "#9C27B0", "#F44336", "#009688"]

    standalone = ax is None
    if standalone:
        fig, ax = plt.subplots(figsize=(10, 5))

    bars = ax.bar(strats, values, color=colors, edgecolor="white", linewidth=0.8)
    ax.set_ylabel("Ortalama Token Sayısı")
    ax.set_title("Token Kullanımı — Strateji Karşılaştırması", fontsize=12, fontweight="bold")
    ax.set_xticks(range(len(strats)))
    ax.set_xticklabels(strats, rotation=25, ha="right", fontsize=9)

    for bar, val in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(values) * 0.01,
                f"{val:.0f}", ha="center", va="bottom", fontsize=8, fontweight="bold")

    ax.set_ylim(0, max(values) * 1.18)
    ax.grid(axis="y", alpha=0.3)

    if standalone:
        plt.tight_layout()
        path = REPORT_DIR / "fig2_token_bar.png"
        plt.savefig(path, dpi=150, bbox_inches="tight")
        plt.close()
        print(f"✅ Kaydedildi: {path}")


# ─── Grafik 3: CEI Karşılaştırma ─────────────────────────────────────────────

def plot_cei_comparison(report: dict, ax=None) -> None:
    cei     = report.get("cei", {})
    strats  = [STRATEGY_LABELS.get(s, s) for s in STRATEGIES]
    profiles = ["balanced", "quality", "cost"]
    labels   = ["Dengeli", "Kalite Odaklı", "Maliyet Odaklı"]
    colors   = ["#3F51B5", "#4CAF50", "#FF5722"]

    x     = range(len(STRATEGIES))
    width = 0.25

    standalone = ax is None
    if standalone:
        fig, ax = plt.subplots(figsize=(12, 5))

    for i, (profile, label, color) in enumerate(zip(profiles, labels, colors)):
        vals = [cei.get(profile, {}).get(s, 0) for s in STRATEGIES]
        offset = (i - 1) * width
        bars = ax.bar([xi + offset for xi in x], vals, width, label=label,
                      color=color, alpha=0.85, edgecolor="white")

    ax.axhline(0, color="black", linewidth=0.8, linestyle="--", alpha=0.5)
    ax.set_xticks(list(x))
    ax.set_xticklabels(strats, rotation=25, ha="right", fontsize=9)
    ax.set_ylabel("CEI Skoru")
    ax.set_title("CEI — 3 Ağırlık Profili Karşılaştırması", fontsize=12, fontweight="bold")
    ax.legend(loc="upper right", fontsize=9)
    ax.grid(axis="y", alpha=0.3)

    if standalone:
        plt.tight_layout()
        path = REPORT_DIR / "fig3_cei_comparison.png"
        plt.savefig(path, dpi=150, bbox_inches="tight")
        plt.close()
        print(f"✅ Kaydedildi: {path}")


# ─── Grafik 4: Cost vs Performance Scatter ────────────────────────────────────

def plot_cost_scatter(report: dict, ax=None) -> None:
    tsr    = report.get("tsr", {})
    cost   = report.get("cost", {})
    te     = report.get("te", {})

    xs     = []
    ys     = []
    labels = []
    sizes  = []
    colors_list = ["#2196F3", "#4CAF50", "#FF9800", "#9C27B0", "#F44336", "#009688"]

    for s in STRATEGIES:
        c = cost.get(s, {}).get("cost_per_success", te.get(s, 100) * 0.000000187)
        t = tsr.get(s, 50)
        xs.append(c * 1000)  # millidolar
        ys.append(t)
        labels.append(STRATEGY_LABELS.get(s, s))
        sizes.append(te.get(s, 100) / 3)  # token sayısına orantılı nokta büyüklüğü

    standalone = ax is None
    if standalone:
        fig, ax = plt.subplots(figsize=(9, 6))

    for i, (x, y, label, sz, color) in enumerate(zip(xs, ys, labels, sizes, colors_list)):
        ax.scatter(x, y, s=max(sz, 80), color=color, alpha=0.85, edgecolors="white",
                   linewidth=1.5, zorder=5)
        ax.annotate(label, (x, y), textcoords="offset points",
                    xytext=(8, 5), fontsize=8)

    ax.set_xlabel("Başarı Başına Maliyet (milli USD)", fontsize=10)
    ax.set_ylabel("TSR — Task Success Rate (%)", fontsize=10)
    ax.set_title("Maliyet vs Performans", fontsize=12, fontweight="bold")
    ax.grid(alpha=0.3)

    # "İdeal bölge" işareti
    ax.annotate("← İdeal Bölge\n(düşük maliyet,\nyüksek performans)",
                xy=(0, 1), xycoords="axes fraction",
                xytext=(10, -30), textcoords="offset points",
                fontsize=8, color="green", alpha=0.7)

    if standalone:
        plt.tight_layout()
        path = REPORT_DIR / "fig4_cost_scatter.png"
        plt.savefig(path, dpi=150, bbox_inches="tight")
        plt.close()
        print(f"✅ Kaydedildi: {path}")


# ─── Tüm Grafikleri Birleştiren Ana Figür ────────────────────────────────────

def generate_all_figures(report: dict) -> list[Path]:
    if not MATPLOTLIB_OK:
        print("❌ matplotlib kurulu değil. 'pip install matplotlib numpy' çalıştırın.")
        return []

    plt.rcParams.update({
        "font.family":   "DejaVu Sans",
        "font.size":     9,
        "figure.dpi":    100,
    })

    paths = []

    # Bireysel grafikler
    for fn, label in [
        (plot_tsr_heatmap,    "fig1_tsr_heatmap.png"),
        (plot_token_bar,      "fig2_token_bar.png"),
        (plot_cei_comparison, "fig3_cei_comparison.png"),
        (plot_cost_scatter,   "fig4_cost_scatter.png"),
    ]:
        fn(report)
        paths.append(REPORT_DIR / label)

    # Kombine figür (2×2 grid)
    fig, axes = plt.subplots(2, 2, figsize=(18, 12))
    fig.suptitle("LLM Tabanlı Çoklu-Ajan Sistemi — Benchmark Sonuçları",
                 fontsize=14, fontweight="bold", y=1.01)

    plot_tsr_heatmap(report,    ax=axes[0, 0])
    plot_token_bar(report,      ax=axes[0, 1])
    plot_cei_comparison(report, ax=axes[1, 0])
    plot_cost_scatter(report,   ax=axes[1, 1])

    plt.tight_layout()
    combined_path = REPORT_DIR / "fig_all_combined.png"
    plt.savefig(combined_path, dpi=150, bbox_inches="tight")
    plt.close()
    paths.append(combined_path)
    print(f"✅ Kombine figür: {combined_path}")

    return paths


if __name__ == "__main__":
    report = load_report()
    paths  = generate_all_figures(report)
    print(f"\n✅ {len(paths)} grafik oluşturuldu → {REPORT_DIR}")
