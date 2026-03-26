"""
Bölüm 3: Benchmark Runner
Tüm görevleri tüm stratejiler üzerinde çalıştırır ve sonuçları CSV/JSON'a kaydeder.
"""

import sys
import json
import csv
import time
from pathlib import Path
from datetime import datetime

# Proje kök dizini
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "bolum2_orkestrasyon"))

from agent import setup_gemini
from orchestrator import Orchestrator

# ─── Yollar ──────────────────────────────────────────────────────────────────

TASKS_FILE   = Path(__file__).parent / "tasks.json"
RESULTS_DIR  = ROOT / "bolum4_degerlendirme" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


# ─── Görev Yükleyici ─────────────────────────────────────────────────────────

def load_tasks() -> list[dict]:
    with open(TASKS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


# ─── Strateji Listesi ─────────────────────────────────────────────────────────

ALL_STRATEGIES = [
    "solo",
    "solo_refinement",
    "sequential_chain",
    "hierarchical",
    "debate",
    "majority_voting",
]


# ─── Benchmark Runner ─────────────────────────────────────────────────────────

def run_benchmark(
    strategies:  list[str]  = None,
    task_filter: list[str]  = None,
    use_llm:     bool       = True,
    agent_count: int        = 3,
    verbose:     bool       = True,
) -> list[dict]:
    """
    Tüm görevleri tüm stratejiler üzerinde çalıştırır.

    Args:
        strategies:  Çalıştırılacak stratejiler (None = tümü)
        task_filter: Sadece belirli task_id'ler (None = tümü)
        use_llm:     Gemini API kullanılsın mı?
        agent_count: Ajan sayısı
        verbose:     İlerleme çıktısı

    Returns:
        Tüm çalıştırma sonuçlarını içeren liste
    """
    tasks      = load_tasks()
    strats     = strategies or ALL_STRATEGIES
    all_results = []

    if task_filter:
        tasks = [t for t in tasks if t["task_id"] in task_filter]

    total = len(tasks) * len(strats)
    done  = 0

    if verbose:
        print(f"\n{'='*60}")
        print(f"BENCHMARK BAŞLIYOR")
        print(f"Görev sayısı : {len(tasks)}")
        print(f"Strateji sayısı: {len(strats)}")
        print(f"Toplam çalıştırma: {total}")
        print(f"LLM modu     : {'Gemini API' if use_llm else 'Simülasyon'}")
        print(f"{'='*60}\n")

    for task_data in tasks:
        for strategy in strats:
            done += 1
            if verbose:
                print(f"[{done}/{total}] Görev: {task_data['task_id']} | Strateji: {strategy}")

            try:
                orch   = Orchestrator(strategy=strategy, use_llm=use_llm,
                                      agent_count=agent_count, save_logs=True)
                t0     = time.time()
                result = orch.run(task_data["prompt"])
                elapsed = time.time() - t0

                row = {
                    "task_id":       task_data["task_id"],
                    "tier":          task_data["tier"],
                    "domain":        task_data["domain"],
                    "strategy":      strategy,
                    "prompt":        task_data["prompt"][:100] + "...",
                    "final_answer":  result.final_answer,
                    "expected_answer": task_data.get("expected_answer"),
                    "total_tokens":  result.total_tokens,
                    "elapsed_time":  round(elapsed, 3),
                    "agent_count":   result.agent_count,
                    "log_steps":     len(result.agent_logs),
                    "timestamp":     datetime.now().isoformat(),
                }

                all_results.append(row)

                if verbose:
                    print(f"  ✓ Tokens: {result.total_tokens:4d} | Süre: {elapsed:.2f}s | "
                          f"Yanıt: {result.final_answer[:60]}...")

            except Exception as e:
                if verbose:
                    print(f"  ✗ HATA: {e}")
                all_results.append({
                    "task_id":    task_data["task_id"],
                    "tier":       task_data["tier"],
                    "domain":     task_data["domain"],
                    "strategy":   strategy,
                    "error":      str(e),
                    "timestamp":  datetime.now().isoformat(),
                })

    return all_results


def save_results(results: list[dict], prefix: str = "benchmark") -> tuple[Path, Path]:
    """Sonuçları CSV ve JSON formatında kaydeder."""
    ts        = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = RESULTS_DIR / f"{prefix}_{ts}.json"
    csv_path  = RESULTS_DIR / f"{prefix}_{ts}.csv"

    # JSON kayıt
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    # CSV kayıt
    if results:
        fieldnames = list(results[0].keys())
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in results:
                # Tüm key'leri yaz (eksik olanlar için boş bırak)
                writer.writerow({k: row.get(k, "") for k in fieldnames})

    return json_path, csv_path


# ─── Main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    use_llm = setup_gemini()
    print(f"Gemini API: {'aktif' if use_llm else 'simülasyon modu'}")

    # Tam benchmark
    results = run_benchmark(use_llm=use_llm, agent_count=3, verbose=True)

    # Kaydet
    json_path, csv_path = save_results(results, prefix="benchmark")
    print(f"\n{'='*60}")
    print(f"BENCHMARK TAMAMLANDI")
    print(f"Toplam çalıştırma: {len(results)}")
    print(f"JSON: {json_path}")
    print(f"CSV : {csv_path}")
    print(f"{'='*60}")
