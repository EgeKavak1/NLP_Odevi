"""
Ana Çalıştırıcı Script
Tek komutla tüm pipeline'ı çalıştırır:
1. Benchmark çalıştırır
2. Metrikleri hesaplar
3. Grafikleri üretir
4. (Opsiyonel) Scaling deneyini çalıştırır
"""

import sys
import os
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).parent

def main():
    parser = argparse.ArgumentParser(
        description="LLM Çoklu-Ajan Benchmark Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Örnekler:
  python run_all.py                          # Tüm pipeline (simülasyon)
  python run_all.py --llm                    # Gemini API ile
  python run_all.py --llm --scaling          # Scaling deneyi de
  python run_all.py --quick                  # Hızlı test (2 strateji)
  GEMINI_API_KEY=xxx python run_all.py --llm # API anahtarı ile
        """
    )
    parser.add_argument("--llm",      action="store_true", help="Gemini API kullan (GEMINI_API_KEY gerekli)")
    parser.add_argument("--scaling",  action="store_true", help="Scaling deneyini çalıştır (+bonus)")
    parser.add_argument("--quick",    action="store_true", help="Hızlı test modu (solo + debate)")
    parser.add_argument("--figures",  action="store_true", help="Sadece grafikleri üret (benchmark atla)")
    parser.add_argument("--agents",   type=int, default=3,  help="Ajan sayısı (varsayılan: 3)")
    args = parser.parse_args()

    # ── 1. Gemini API kurulumu
    sys.path.insert(0, str(ROOT / "bolum2_orkestrasyon"))
    from agent import setup_gemini
    use_llm = args.llm and setup_gemini()
    print(f"\n🔧 LLM Modu: {'Gemini API (' + os.environ.get('GEMINI_API_KEY', '')[:8] + '...)' if use_llm else 'Simülasyon'}")

    if not args.figures:
        # ── 2. Benchmark
        sys.path.insert(0, str(ROOT / "bolum3_benchmark"))
        from benchmark_runner import run_benchmark, save_results, ALL_STRATEGIES

        strategies = (["solo", "debate"] if args.quick else None)
        print(f"\n{'='*55}\n📋 BENCHMARK BAŞLIYOR\n{'='*55}")
        results = run_benchmark(
            strategies=strategies,
            use_llm=use_llm,
            agent_count=args.agents,
            verbose=True,
        )
        json_path, csv_path = save_results(results)
        print(f"\n💾 Sonuçlar kaydedildi:\n   JSON: {json_path}\n   CSV : {csv_path}")

        # ── 3. Metrikler
        sys.path.insert(0, str(ROOT / "bolum4_degerlendirme"))
        from metrics import generate_full_report, save_report, print_report

        report = generate_full_report(results)
        rpath  = save_report(report)
        print_report(report)
        print(f"\n💾 Metrik raporu: {rpath}")

    else:
        # Sadece grafik modunda mevcut raporu yükle
        sys.path.insert(0, str(ROOT / "bolum4_degerlendirme"))
        sys.path.insert(0, str(ROOT / "bolum3_benchmark"))

    # ── 4. Grafikler
    sys.path.insert(0, str(ROOT / "bolum5_rapor"))
    from generate_figures import load_report, generate_all_figures

    print(f"\n{'='*55}\n📊 GRAFİKLER ÜRETİLİYOR\n{'='*55}")
    fig_report = load_report()
    fig_paths  = generate_all_figures(fig_report)
    print(f"✅ {len(fig_paths)} grafik → bolum5_rapor/")

    # ── 5. Scaling deneyi (opsiyonel bonus)
    if args.scaling:
        print(f"\n{'='*55}\n🔬 SCALING DENEYİ\n{'='*55}")
        from scaling_experiment import run_scaling_experiment, analyze_scaling, print_scaling_analysis
        sc_results  = run_scaling_experiment(use_llm=use_llm, verbose=True)
        sc_analysis = analyze_scaling(sc_results)
        print_scaling_analysis(sc_analysis)

    print(f"\n{'='*55}")
    print(f"✅ TÜM PIPELINE TAMAMLANDI")
    print(f"{'='*55}")
    print(f"📁 Sonuçlar: {ROOT / 'bolum4_degerlendirme' / 'results'}")
    print(f"📊 Grafikler: {ROOT / 'bolum5_rapor'}")
    print(f"📝 Loglar   : {ROOT / 'logs'}")


if __name__ == "__main__":
    main()
