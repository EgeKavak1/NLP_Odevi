"""
BONUS: Scaling Deneyi
Aynı stratejiyi 3, 5, 7 ajan ile çalıştırıp ajan sayısının etkisini analiz eder.
"""

import sys
import json
import time
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "bolum2_orkestrasyon"))

from agent import setup_gemini
from orchestrator import Orchestrator

RESULTS_DIR = ROOT / "bolum4_degerlendirme" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# Scaling deneyi için görevler
SCALING_TASKS = [
    "Küresel iklim değişikliğinin ekonomik etkilerini kapsamlı biçimde analiz et.",
    "Python'da bir web scraper tasarımı için mimari önerilerde bulun.",
    "Yapay zekanın tıp alanındaki uygulamalarını değerlendir ve gelecek projeksiyonları yap.",
]

# Test edilecek ajan sayıları
AGENT_COUNTS = [3, 5, 7]

# Scaling için en uygun stratejiler
SCALING_STRATEGIES = ["majority_voting", "hierarchical", "sequential_chain"]


def run_scaling_experiment(
    use_llm:    bool = True,
    verbose:    bool = True,
) -> list[dict]:
    """
    Her stratejiyi 3, 5, 7 ajan ile çalıştırır ve karşılaştırır.
    """
    results = []

    total = len(SCALING_STRATEGIES) * len(AGENT_COUNTS) * len(SCALING_TASKS)
    done  = 0

    if verbose:
        print(f"\n{'='*60}")
        print(f"SCALING DENEYİ BAŞLIYOR")
        print(f"Stratejiler : {SCALING_STRATEGIES}")
        print(f"Ajan sayıları: {AGENT_COUNTS}")
        print(f"Toplam çalıştırma: {total}")
        print(f"{'='*60}\n")

    for strategy in SCALING_STRATEGIES:
        for n_agents in AGENT_COUNTS:
            for task in SCALING_TASKS:
                done += 1
                if verbose:
                    print(f"[{done}/{total}] {strategy} | {n_agents} ajan | Görev: {task[:50]}...")

                try:
                    orch = Orchestrator(
                        strategy=strategy,
                        use_llm=use_llm,
                        agent_count=n_agents,
                        save_logs=False,  # Scaling deneyi logları ayrı kaydedilecek
                    )
                    t0     = time.time()
                    result = orch.run(task)
                    elapsed = time.time() - t0

                    # Kalite skoru (kelime sayısı ve çeşitlilik tabanlı heuristic)
                    words   = result.final_answer.split()
                    unique  = len(set(w.lower() for w in words))
                    quality = min(10.0, (len(words) * 0.3 + unique * 0.7) / 10)

                    row = {
                        "experiment":   "scaling",
                        "strategy":     strategy,
                        "agent_count":  n_agents,
                        "task":         task[:80] + "...",
                        "total_tokens": result.total_tokens,
                        "elapsed_time": round(elapsed, 3),
                        "quality_heuristic": round(quality, 2),
                        "tokens_per_agent": round(result.total_tokens / n_agents, 1),
                        "answer_length": len(words),
                        "timestamp":    datetime.now().isoformat(),
                    }
                    results.append(row)

                    if verbose:
                        print(f"  ✓ Tokens: {result.total_tokens:4d} | "
                              f"Süre: {elapsed:.2f}s | "
                              f"Kalite: {quality:.1f}/10")

                except Exception as e:
                    if verbose:
                        print(f"  ✗ HATA: {e}")
                    results.append({
                        "experiment":  "scaling",
                        "strategy":    strategy,
                        "agent_count": n_agents,
                        "error":       str(e),
                        "timestamp":   datetime.now().isoformat(),
                    })

    return results


def analyze_scaling(results: list[dict]) -> dict:
    """Scaling sonuçlarını analiz eder."""
    analysis: dict = {}

    for strategy in SCALING_STRATEGIES:
        strat_results = [r for r in results if r.get("strategy") == strategy and "error" not in r]
        analysis[strategy] = {}

        for n in AGENT_COUNTS:
            n_results = [r for r in strat_results if r.get("agent_count") == n]
            if not n_results:
                continue

            avg_tokens  = sum(r["total_tokens"] for r in n_results) / len(n_results)
            avg_time    = sum(r["elapsed_time"] for r in n_results) / len(n_results)
            avg_quality = sum(r["quality_heuristic"] for r in n_results) / len(n_results)
            avg_tpa     = sum(r["tokens_per_agent"] for r in n_results) / len(n_results)

            analysis[strategy][n] = {
                "avg_tokens":         round(avg_tokens, 1),
                "avg_time_sec":       round(avg_time, 3),
                "avg_quality":        round(avg_quality, 2),
                "tokens_per_agent":   round(avg_tpa, 1),
                "efficiency":         round(avg_quality / max(avg_tokens / 1000, 0.1), 3),
            }

    return analysis


def print_scaling_analysis(analysis: dict) -> None:
    print("\n" + "=" * 65)
    print("SCALING ANALİZİ — Ajan Sayısının Etkisi")
    print("=" * 65)

    for strategy, counts in analysis.items():
        print(f"\n📊 Strateji: {strategy.upper()}")
        print(f"  {'Ajan':<6} {'Tokens':>8} {'Süre':>8} {'Kalite':>8} {'Verimlilik':>12}")
        print(f"  {'-'*50}")
        for n in sorted(counts.keys()):
            d = counts[n]
            print(f"  {n:<6} {d['avg_tokens']:>8.0f} {d['avg_time_sec']:>7.2f}s "
                  f"{d['avg_quality']:>8.2f} {d['efficiency']:>12.3f}")

    # En verimli konfigürasyonlar
    print(f"\n🏆 En Verimli Konfigürasyonlar (kalite/token oranı)")
    best = []
    for strategy, counts in analysis.items():
        for n, d in counts.items():
            best.append((d["efficiency"], strategy, n))
    best.sort(reverse=True)
    for rank, (eff, strat, n) in enumerate(best[:5], 1):
        print(f"  {rank}. {strat} ({n} ajan) — verimlilik: {eff:.3f}")


if __name__ == "__main__":
    use_llm = setup_gemini()
    print(f"Gemini API: {'aktif' if use_llm else 'simülasyon modu'}")

    results  = run_scaling_experiment(use_llm=use_llm, verbose=True)
    analysis = analyze_scaling(results)
    print_scaling_analysis(analysis)

    # Kaydet
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = RESULTS_DIR / f"scaling_results_{ts}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"results": results, "analysis": analysis}, f, ensure_ascii=False, indent=2)
    print(f"\n✅ Scaling sonuçları kaydedildi: {out_path}")
