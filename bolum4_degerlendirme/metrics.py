"""
Bölüm 4: Değerlendirme ve Metrikler
TSR, Token Expenditure, WCL, OQS, CEI ve Maliyet hesaplamaları.
"""

import sys
import json
import csv
from pathlib import Path
from typing import Optional
import statistics

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "bolum2_orkestrasyon"))

RESULTS_DIR = Path(__file__).parent / "results"
RESULTS_DIR.mkdir(exist_ok=True)


# ─── Fiyatlandırma (USD) ──────────────────────────────────────────────────────
# Gemini 2.0 Flash (ücretsiz tier için referans değerler)
# Kaynak: https://ai.google.dev/pricing (Mart 2026 yaklaşık değerleri)

PRICING = {
    "gemini-2.0-flash": {"input": 0.075 / 1_000_000, "output": 0.30 / 1_000_000},
    # GPT-4o referans (karşılaştırma için)
    "gpt-4o":           {"input": 2.50  / 1_000_000, "output": 10.00 / 1_000_000},
}

DEFAULT_MODEL = "gemini-2.0-flash"


# ─── 1. TSR — Task Success Rate ───────────────────────────────────────────────

def compute_tsr(results: list[dict]) -> dict[str, float]:
    """
    TSR: Doğru tamamlanan görev yüzdesi.
    T1-T2 için expected_answer ile karşılaştırma,
    T3-T4 için OQS >= 6 eşiği kullanılır.
    """
    strategy_data: dict[str, dict] = {}

    for r in results:
        if "error" in r:
            continue
        strat = r["strategy"]
        if strat not in strategy_data:
            strategy_data[strat] = {"total": 0, "success": 0}

        strategy_data[strat]["total"] += 1
        tier     = r.get("tier", 1)
        expected = r.get("expected_answer")
        answer   = str(r.get("final_answer", "")).strip().lower()

        if tier in (1, 2) and expected:
            # Tam eşleşme veya içerme kontrolü
            exp_clean = str(expected).strip().lower()
            success   = (exp_clean in answer) or (answer in exp_clean)
        else:
            # T3-T4: OQS tabanlı değerlendirme
            oqs     = r.get("oqs_score", _quick_oqs(r.get("final_answer", ""), tier))
            success = oqs >= 6.0

        if success:
            strategy_data[strat]["success"] += 1

    tsr = {}
    for strat, d in strategy_data.items():
        tsr[strat] = round(d["success"] / max(d["total"], 1) * 100, 2)
    return tsr


# ─── 2. Token Expenditure ─────────────────────────────────────────────────────

def compute_token_expenditure(results: list[dict]) -> dict[str, float]:
    """TE: Strateji başına ortalama token kullanımı."""
    strategy_tokens: dict[str, list[int]] = {}

    for r in results:
        if "error" in r:
            continue
        strat = r["strategy"]
        tokens = r.get("total_tokens", 0)
        strategy_tokens.setdefault(strat, []).append(tokens)

    return {
        strat: round(statistics.mean(tokens), 1)
        for strat, tokens in strategy_tokens.items()
    }


# ─── 3. Wall-Clock Latency ────────────────────────────────────────────────────

def compute_wcl(results: list[dict]) -> dict[str, float]:
    """WCL: Strateji başına ortalama çalışma süresi (saniye)."""
    strategy_times: dict[str, list[float]] = {}

    for r in results:
        if "error" in r:
            continue
        strat   = r["strategy"]
        elapsed = r.get("elapsed_time", 0.0)
        strategy_times.setdefault(strat, []).append(elapsed)

    return {
        strat: round(statistics.mean(times), 3)
        for strat, times in strategy_times.items()
    }


# ─── 4. OQS — Output Quality Score ───────────────────────────────────────────

def _quick_oqs(answer: str, tier: int) -> float:
    """
    Hızlı otomatik OQS hesabı (LLM tabanlı değerlendirme yoksa kullanılır).
    Kelime sayısı, çeşitlilik ve yapı gibi basit heuristikler.
    """
    if not answer:
        return 0.0

    words   = answer.split()
    n_words = len(words)
    unique  = len(set(w.lower() for w in words))
    div     = unique / max(n_words, 1)  # Kelime çeşitliliği

    # Alt puanlar (0-2 arası her biri)
    # 1. Doğruluk/İlgililik — kelime sayısı tabanlı (T1 için daha az kelime OK)
    tier_min = {1: 5, 2: 30, 3: 50, 4: 80}
    min_words = tier_min.get(tier, 20)
    accuracy  = min(2.0, n_words / min_words * 2)

    # 2. Bütünlük/Tamlık — uzunlukla yaklaşık
    completeness = min(2.0, n_words / (min_words * 2) * 2)

    # 3. Tutarlılık — çeşitlilik + yapı göstergesi
    consistency = min(2.0, div * 4)

    # 4. Derinlik/Yaratıcılık — paragraf/cümle yapısı
    sentences = max(1, answer.count(".") + answer.count("!") + answer.count("?"))
    depth     = min(2.0, sentences / 3 * 2) if tier >= 3 else min(2.0, sentences / 2 * 2)

    # 5. Kısıt uyumu — T1 için kısa, T4 için uzun bekleniyoruz
    if tier == 1:
        constraint = 2.0 if n_words <= 20 else max(0.0, 2.0 - (n_words - 20) / 20)
    else:
        constraint = min(2.0, n_words / min_words * 1.5)

    total = accuracy + completeness + consistency + depth + constraint
    return round(min(10.0, total), 2)


def compute_oqs(results: list[dict]) -> dict:
    """
    OQS: Her sonuç için kalite puanı hesaplar (1-10 arası).
    T1-T2 için doğruluk tabanlı, T3-T4 için rubric tabanlı.

    Returns:
        {
          "per_result": {task_id+strategy: score},
          "per_strategy": {strategy: mean_score}
        }
    """
    per_result: dict[str, float] = {}
    strategy_scores: dict[str, list[float]] = {}

    for r in results:
        if "error" in r:
            continue

        key    = f"{r.get('task_id', '?')}_{r['strategy']}"
        tier   = r.get("tier", 1)
        answer = r.get("final_answer", "")

        score = _quick_oqs(answer, tier)
        per_result[key] = score
        strategy_scores.setdefault(r["strategy"], []).append(score)

    per_strategy = {
        strat: round(statistics.mean(scores), 2)
        for strat, scores in strategy_scores.items()
    }

    return {"per_result": per_result, "per_strategy": per_strategy}


# ─── 5. CEI — Collaboration Efficiency Index ──────────────────────────────────

WEIGHT_PROFILES = {
    "balanced": {
        "w1": 0.25, "w2": 0.25, "w3": 0.25, "w4": 0.25,
        "label": "Dengeli (w=0.25 her biri)"
    },
    "quality": {
        "w1": 0.40, "w2": 0.30, "w3": 0.15, "w4": 0.15,
        "label": "Kalite Odaklı (TSR+OQS ağırlıklı)"
    },
    "cost": {
        "w1": 0.20, "w2": 0.20, "w3": 0.30, "w4": 0.30,
        "label": "Maliyet Odaklı (Token+Latency ağırlıklı)"
    },
}


def _minmax_norm(values: dict[str, float]) -> dict[str, float]:
    """Min-max normalizasyon (0-1 arası)."""
    if not values:
        return {}
    mn = min(values.values())
    mx = max(values.values())
    span = mx - mn
    if span == 0:
        return {k: 0.5 for k in values}
    return {k: (v - mn) / span for k, v in values.items()}


def compute_cei(
    tsr:  dict[str, float],
    oqs:  dict[str, float],
    te:   dict[str, float],
    wcl:  dict[str, float],
) -> dict[str, dict[str, float]]:
    """
    CEI = w1·TSR_norm + w2·OQS_norm − w3·TE_norm − w4·WCL_norm

    Returns:
        { profile_name: { strategy: cei_score } }
    """
    # Normalizasyon (yüksek TSR/OQS iyi, yüksek TE/WCL kötü)
    tsr_norm = _minmax_norm(tsr)
    oqs_norm = _minmax_norm(oqs)
    te_norm  = _minmax_norm(te)
    wcl_norm = _minmax_norm(wcl)

    strategies = set(tsr.keys()) | set(oqs.keys()) | set(te.keys()) | set(wcl.keys())
    cei_results: dict[str, dict[str, float]] = {}

    for profile_name, weights in WEIGHT_PROFILES.items():
        w1, w2, w3, w4 = weights["w1"], weights["w2"], weights["w3"], weights["w4"]
        scores: dict[str, float] = {}
        for strat in strategies:
            t = tsr_norm.get(strat, 0.5)
            o = oqs_norm.get(strat, 0.5)
            e = te_norm.get(strat, 0.5)
            l = wcl_norm.get(strat, 0.5)
            cei = w1 * t + w2 * o - w3 * e - w4 * l
            scores[strat] = round(cei, 4)
        cei_results[profile_name] = scores

    return cei_results


# ─── 6. Maliyet Hesabı ────────────────────────────────────────────────────────

def compute_cost(
    results: list[dict],
    model:   str = DEFAULT_MODEL,
) -> dict[str, dict]:
    """
    Her strateji için tahmini USD maliyet ve başarı başına maliyet hesaplar.
    Cost_per_success = (Total_tokens × Price) / Number_of_successes
    """
    pricing  = PRICING.get(model, PRICING[DEFAULT_MODEL])
    # Token başına ortalama fiyat (input+output karışımı 50/50 varsayımı)
    avg_price = (pricing["input"] + pricing["output"]) / 2

    strategy_data: dict[str, dict] = {}

    for r in results:
        if "error" in r:
            continue
        strat  = r["strategy"]
        tokens = r.get("total_tokens", 0)
        tier   = r.get("tier", 1)
        answer = r.get("final_answer", "")

        if strat not in strategy_data:
            strategy_data[strat] = {
                "total_tokens":  0,
                "total_cost":    0.0,
                "total_tasks":   0,
                "success_count": 0,
            }

        d = strategy_data[strat]
        cost = tokens * avg_price
        d["total_tokens"]  += tokens
        d["total_cost"]    += cost
        d["total_tasks"]   += 1

        # Başarı kontrolü
        expected = r.get("expected_answer")
        if tier in (1, 2) and expected:
            success = str(expected).lower() in answer.lower()
        else:
            oqs_score = _quick_oqs(answer, tier)
            success   = oqs_score >= 6.0
        if success:
            d["success_count"] += 1

    result_table: dict[str, dict] = {}
    for strat, d in strategy_data.items():
        avg_cost  = d["total_cost"] / max(d["total_tasks"], 1)
        cps       = d["total_cost"] / max(d["success_count"], 1)
        result_table[strat] = {
            "model":              model,
            "total_tokens":       d["total_tokens"],
            "total_cost_usd":     round(d["total_cost"], 6),
            "avg_cost_per_task":  round(avg_cost, 6),
            "cost_per_success":   round(cps, 6),
            "success_count":      d["success_count"],
            "total_tasks":        d["total_tasks"],
        }

    return result_table


# ─── Tam Metrik Raporu ────────────────────────────────────────────────────────

def generate_full_report(results: list[dict], model: str = DEFAULT_MODEL) -> dict:
    """
    Tüm metrikleri hesaplar ve birleşik bir rapor döndürür.
    """
    tsr_scores  = compute_tsr(results)
    te_scores   = compute_token_expenditure(results)
    wcl_scores  = compute_wcl(results)
    oqs_data    = compute_oqs(results)
    oqs_scores  = oqs_data["per_strategy"]
    cei_scores  = compute_cei(tsr_scores, oqs_scores, te_scores, wcl_scores)
    cost_data   = compute_cost(results, model=model)

    report = {
        "summary": {
            "total_results":  len([r for r in results if "error" not in r]),
            "strategies":     list(tsr_scores.keys()),
            "model":          model,
        },
        "tsr":  tsr_scores,
        "te":   te_scores,
        "wcl":  wcl_scores,
        "oqs":  oqs_scores,
        "oqs_per_result": oqs_data["per_result"],
        "cei":  cei_scores,
        "cost": cost_data,
    }

    return report


def save_report(report: dict, filename: str = "full_metrics_report.json") -> Path:
    path = RESULTS_DIR / filename
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return path


def print_report(report: dict) -> None:
    """Raporu okunabilir formatta terminale yazdırır."""
    print("\n" + "=" * 65)
    print("METRİK RAPORU")
    print("=" * 65)

    strategies = report["summary"]["strategies"]

    # TSR
    print("\n📊 TSR (Task Success Rate) [%]")
    for s in strategies:
        bar = "█" * int(report["tsr"].get(s, 0) / 5)
        print(f"  {s:<25} {report['tsr'].get(s, 0):6.1f}%  {bar}")

    # Token Expenditure
    print("\n🪙  Token Expenditure (ortalama)")
    for s in strategies:
        print(f"  {s:<25} {report['te'].get(s, 0):8.0f} token")

    # WCL
    print("\n⏱️  Wall-Clock Latency (ortalama saniye)")
    for s in strategies:
        print(f"  {s:<25} {report['wcl'].get(s, 0):6.3f}s")

    # OQS
    print("\n⭐ OQS (Output Quality Score) [0-10]")
    for s in strategies:
        print(f"  {s:<25} {report['oqs'].get(s, 0):5.2f}")

    # CEI
    print("\n🏆 CEI (Collaboration Efficiency Index)")
    for profile, scores in report["cei"].items():
        info = WEIGHT_PROFILES[profile]
        print(f"\n  [{profile.upper()}] {info['label']}")
        sorted_strats = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        for rank, (strat, score) in enumerate(sorted_strats, 1):
            medal = ["🥇","🥈","🥉","  ","  ","  "][min(rank-1, 5)]
            print(f"    {medal} {strat:<25} {score:+.4f}")

    # Cost
    print("\n💰 Maliyet Analizi")
    print(f"  {'Strateji':<25} {'Toplam ($)':<12} {'Görev başı ($)':<16} {'Başarı başı ($)'}")
    for s in strategies:
        c = report["cost"].get(s, {})
        print(f"  {s:<25} {c.get('total_cost_usd', 0):<12.6f} "
              f"{c.get('avg_cost_per_task', 0):<16.6f} "
              f"{c.get('cost_per_success', 0):.6f}")


# ─── Main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import glob

    # Son benchmark sonucunu bul
    json_files = sorted(glob.glob(str(RESULTS_DIR / "benchmark_*.json")))

    if not json_files:
        print("Benchmark sonucu bulunamadı. Önce benchmark_runner.py çalıştırın.")
        sys.exit(1)

    latest = json_files[-1]
    print(f"Yükleniyor: {latest}")

    with open(latest, encoding="utf-8") as f:
        results = json.load(f)

    report = generate_full_report(results)
    print_report(report)

    path = save_report(report)
    print(f"\n✅ Rapor kaydedildi: {path}")
