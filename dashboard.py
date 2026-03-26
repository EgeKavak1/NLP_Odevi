"""
NLP Ödevi — Çoklu-Ajan Sistemi Gradio Dashboard
Görev girişi, strateji seçimi, canlı ajan konuşmaları, benchmark grafikleri
"""

import sys
import os
import json
import time
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "bolum2_orkestrasyon"))
sys.path.insert(0, str(ROOT / "bolum4_degerlendirme"))

import gradio as gr
from agent import setup_gemini
from orchestrator import Orchestrator

# ─── Sabitler ────────────────────────────────────────────────────────────────

STRATEGIES = {
    "🤖 Solo (S1) — Tek ajan":                    "solo",
    "🔄 Solo + Self-Refinement (S1+)":             "solo_refinement",
    "🔗 Sequential Chain (S3) — Zincir":          "sequential_chain",
    "🏛️ Hierarchical (S4) — Hiyerarşik":          "hierarchical",
    "⚔️ Debate (S5) — Tartışma":                  "debate",
    "🗳️ Majority Voting (S6) — Çoğunluk Oyu":    "majority_voting",
}

STRATEGY_DESCRIPTIONS = {
    "solo":             "Tek ajan görevi doğrudan çözer. En hızlı ve en ucuz strateji.",
    "solo_refinement":  "Tek ajan yanıtını 3 kez iteratif olarak iyileştirir.",
    "sequential_chain": "3 ajan sırayla çalışır: Araştırmacı → Analist → Editör.",
    "hierarchical":     "Lider ajan görevi alt-ajanlara böler, sonuçları sentezler.",
    "debate":           "Savunucu ve Muhalif ajan tartışır, Hakem karar verir.",
    "majority_voting":  "3 bağımsız ajan yanıt üretir, en kaliteli yanıt seçilir.",
}

EXAMPLE_TASKS_BY_TIER = {
    "T1 - Atomik (Kesin Cevaplı)": [
        "15 ile 27'yi topla. Sadece sayısal sonucu ver.",
        "'The quick brown fox jumps over the lazy dog' cumlesini Turkceye cevir.",
        "Python'da bir listenin uzunlugunu donduran fonksiyon hangisidir?",
    ],
    "T2 - Bilesik (Cok Adimli)": [
        "Su metni oncelikle ozetle, ardindan duygusal tonunu analiz et: 'Yillarca calistim, projem kabul edildi ama cok yorgunum.'",
        "E-ticaret sitesi icin musteri memnuniyetini arttiracak 3 somut oneri gelistir.",
        "Python'da en sik gecen kelimeyi bulan bir fonksiyon yaz ve test et.",
    ],
    "T3 - Celiskili (Elestirel Dusunce)": [
        "Su argumandaki mantik hatasini bul: '80 saat calismak 40 saate gore 2x daha verimlidir.'",
        "Yapay zekanin is kayiplarini arttiracagini ve azaltacagini soyleyen iki farkli kaynaği degerlendirip sentezle.",
        "Bir sirketin calisanlarini riza almadan izlemesini etik, hukuki ve pratik acilardan degerlendir.",
    ],
    "T4 - Yaratici (Acik Uclu)": [
        "2075 yilinda, insanlarin bilincini yukleyebildigi bir dunyada yasanan etik ikilem iceren 200 kelimelik bir hikaye yaz.",
        "Iklim degisiikligiyle mucadelede bireysel mi yoksa kurumsal sorumluluk mu daha onemli? Her iki taraf icin de arguman gelistir.",
        "Istanbul yasayan bir organizma olsaydi, hangi canli olurdu? Bu metaforu kullanarak tarihini ve guncel sorunlarini acikla.",
    ],
}
EXAMPLE_TASKS = [t for tasks in EXAMPLE_TASKS_BY_TIER.values() for t in tasks]

# Gemini API durumu
USE_LLM = setup_gemini()


# ─── Yardımcı Fonksiyonlar ───────────────────────────────────────────────────

def format_agent_logs(logs: list) -> str:
    """Ajan konuşmalarını okunabilir formata çevirir."""
    if not logs:
        return "Log bulunamadı."
    
    lines = []
    for log in logs:
        agent = log.get("agent", "?")
        role  = log.get("role", "")
        round_n = log.get("round", "")
        msg   = log.get("message", "")
        phase = log.get("phase", "")
        
        header = f"{'─'*50}"
        agent_line = f"🤖 {agent} | Rol: {role}"
        if phase:
            agent_line += f" | Aşama: {phase}"
        if round_n:
            agent_line += f" | Tur: {round_n}"
        
        lines.append(header)
        lines.append(agent_line)
        lines.append(f"💬 {msg}")
    
    lines.append("─" * 50)
    return "\n".join(lines)


def get_results_files():
    """Mevcut benchmark sonuç dosyalarını listeler."""
    results_dir = ROOT / "bolum4_degerlendirme" / "results"
    files = sorted(results_dir.glob("benchmark_*.json"), reverse=True)
    return [str(f) for f in files]


def load_metrics():
    """Son metrics raporunu yükler."""
    report_path = ROOT / "bolum4_degerlendirme" / "results" / "full_metrics_report.json"
    if report_path.exists():
        with open(report_path, encoding="utf-8") as f:
            return json.load(f)
    return None


# ─── Tab 1: Görev Çalıştır ───────────────────────────────────────────────────

def run_single_task(task: str, strategy_label: str, agent_count: int):
    """Tek görevi seçili stratejiyle çalıştırır."""
    if not task.strip():
        return "❌ Lütfen bir görev girin.", "", "", ""
    
    strategy = STRATEGIES.get(strategy_label, "solo")
    desc = STRATEGY_DESCRIPTIONS.get(strategy, "")
    
    status = f"⏳ Çalışıyor: {strategy_label}\n📋 Görev: {task[:80]}..."
    
    try:
        orch = Orchestrator(
            strategy=strategy,
            use_llm=USE_LLM,
            agent_count=int(agent_count),
            save_logs=True,
        )
        result = orch.run(task)
        
        llm_status = "🟢 Gemini API" if USE_LLM else "🟡 Simülasyon Modu"
        
        info = (
            f"✅ Tamamlandı\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🔧 Mod: {llm_status}\n"
            f"📊 Strateji: {strategy}\n"
            f"👥 Ajan Sayısı: {result.agent_count}\n"
            f"🪙 Toplam Token: {result.total_tokens}\n"
            f"⏱️ Süre: {result.elapsed_time}s\n"
            f"📝 Log Adımı: {len(result.agent_logs)}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"ℹ️ {desc}"
        )
        
        logs_text = format_agent_logs(result.agent_logs)
        final_answer = result.final_answer
        
        return info, final_answer, logs_text, f"✅ Başarıyla tamamlandı ({result.elapsed_time}s)"
    
    except Exception as e:
        return f"❌ Hata: {str(e)}", "", "", "❌ Hata oluştu"


# ─── Tab 2: Strateji Karşılaştırma ───────────────────────────────────────────

def compare_strategies(task: str, selected_strategies: list, agent_count: int = 3):
    """Aynı görevi birden fazla stratejiyle çalıştırır."""
    if not task.strip():
        return "❌ Lütfen görev girin.", ""
    if not selected_strategies:
        return "❌ En az bir strateji seçin.", ""
    
    results_text = []
    comparison_table = [["Strateji", "Token", "Süre (s)", "Yanıt (özet)"]]
    
    for strategy_label in selected_strategies:
        strategy = STRATEGIES.get(strategy_label, "solo")
        try:
            orch = Orchestrator(strategy=strategy, use_llm=USE_LLM,
                                agent_count=int(agent_count), save_logs=False)
            result = orch.run(task)
            
            results_text.append(
                f"\n{'═'*55}\n"
                f"📊 {strategy_label}\n"
                f"{'─'*55}\n"
                f"🪙 Token: {result.total_tokens} | ⏱️ Süre: {result.elapsed_time}s | "
                f"👥 Ajan: {result.agent_count}\n"
                f"{'─'*55}\n"
                f"💬 Yanıt:\n{result.final_answer}\n"
            )
            
            comparison_table.append([
                strategy_label.split("—")[0].strip(),
                str(result.total_tokens),
                str(result.elapsed_time),
                result.final_answer[:80] + "..." if len(result.final_answer) > 80 else result.final_answer,
            ])
            
        except Exception as e:
            results_text.append(f"\n❌ {strategy_label}: Hata — {e}\n")
    
    # Karşılaştırma tablosu
    table_lines = []
    for row in comparison_table:
        table_lines.append(" | ".join(str(c) for c in row))
    table_text = "\n".join(table_lines)
    
    return "\n".join(results_text), table_text


# ─── Tab 3: Benchmark Grafikleri ─────────────────────────────────────────────

def load_benchmark_charts():
    """Mevcut benchmark grafiklerini döndürür."""
    fig_dir = ROOT / "bolum5_rapor"
    charts = []
    for name in ["fig1_tsr_heatmap.png", "fig2_token_bar.png",
                 "fig3_cei_comparison.png", "fig4_cost_scatter.png"]:
        path = fig_dir / name
        if path.exists():
            charts.append(str(path))
    return charts


def get_metrics_summary():
    """Metrik özetini döndürür."""
    metrics = load_metrics()
    if not metrics:
        return "⚠️ Henüz benchmark çalıştırılmamış. 'Görev Çalıştır' sekmesinden başlayın."
    
    strategies = metrics.get("summary", {}).get("strategies", [])
    tsr  = metrics.get("tsr", {})
    te   = metrics.get("te", {})
    oqs  = metrics.get("oqs", {})
    
    lines = [
        "📊 BENCHMARK ÖZET TABLOSU",
        "━" * 55,
        f"{'Strateji':<22} {'TSR%':>6} {'Token':>8} {'OQS':>6}",
        "─" * 55,
    ]
    
    for s in strategies:
        label = s.replace("_", " ").title()[:20]
        lines.append(
            f"{label:<22} {tsr.get(s, 0):>5.1f}% "
            f"{te.get(s, 0):>8.0f} "
            f"{oqs.get(s, 0):>6.2f}"
        )
    
    lines.append("━" * 55)
    
    # CEI kazananı
    cei = metrics.get("cei", {}).get("balanced", {})
    if cei:
        best = max(cei.items(), key=lambda x: x[1])
        lines.append(f"\n🏆 En İyi CEI (Dengeli): {best[0]} ({best[1]:+.3f})")
    
    return "\n".join(lines)


def regenerate_charts():
    """Grafikleri yeniden üretir."""
    try:
        sys.path.insert(0, str(ROOT / "bolum5_rapor"))
        from generate_figures import generate_all_figures
        
        metrics = load_metrics()
        if not metrics:
            return "⚠️ Önce benchmark çalıştırın.", []
        
        generate_all_figures(metrics)
        charts = load_benchmark_charts()
        return f"✅ {len(charts)} grafik yeniden üretildi.", charts
    except Exception as e:
        return f"❌ Hata: {e}", []


# ─── Gradio Arayüzü ──────────────────────────────────────────────────────────

def build_ui():
    llm_badge = "🟢 Gemini API Aktif" if USE_LLM else "🟡 Simülasyon Modu (GEMINI_API_KEY eksik)"

    with gr.Blocks(
        title="Çoklu-Ajan Sistemi Dashboard",
        theme=gr.themes.Soft(primary_hue="blue"),
    ) as demo:

        # Başlık
        gr.Markdown(f"""
        # 🤖 LLM Tabanlı Çoklu-Ajan Sistemi Dashboard
        **NLP Dersi Dönem Ödevi** | Durum: **{llm_badge}**
        
        Bu dashboard, farklı çoklu-ajan stratejilerini interaktif olarak test etmenizi sağlar.
        """)

        with gr.Tabs():

            # ── Tab 1: Görev Çalıştır ─────────────────────────────────────
            with gr.Tab("🚀 Görev Çalıştır"):
                gr.Markdown("### Bir görev girin ve strateji seçin")

                with gr.Row():
                    with gr.Column(scale=2):
                        task_input = gr.Textbox(
                            label="📋 Görev",
                            placeholder="Örnek: Yapay zekanın eğitime etkilerini analiz et...",
                            lines=3,
                        )
                        tier_filter = gr.Dropdown(
                            choices=["Tümü"] + list(EXAMPLE_TASKS_BY_TIER.keys()),
                            value="Tümü",
                            label="🏷️ Tier Filtresi",
                        )
                        gr.Examples(
                            examples=[[t] for t in EXAMPLE_TASKS],
                            inputs=[task_input],
                            label="📚 Örnek Görevler (Tier seçince filtreler)",
                        )

                    with gr.Column(scale=1):
                        strategy_select = gr.Dropdown(
                            choices=list(STRATEGIES.keys()),
                            value=list(STRATEGIES.keys())[0],
                            label="⚙️ Strateji",
                        )
                        agent_count = gr.Slider(
                            minimum=2, maximum=7, value=3, step=1,
                            label="👥 Ajan Sayısı",
                        )
                        run_btn = gr.Button("▶️ Çalıştır", variant="primary", size="lg")

                with gr.Row():
                    with gr.Column():
                        info_output = gr.Textbox(
                            label="📊 Çalışma Bilgisi",
                            lines=10, interactive=False,
                        )
                    with gr.Column():
                        answer_output = gr.Textbox(
                            label="💡 Nihai Yanıt",
                            lines=10, interactive=False,
                        )

                status_bar = gr.Textbox(label="Durum", interactive=False, lines=1)
                logs_output = gr.Textbox(
                    label="🗣️ Ajan Konuşma Logları",
                    lines=15, interactive=False,
                )

                run_btn.click(
                    fn=run_single_task,
                    inputs=[task_input, strategy_select, agent_count],
                    outputs=[info_output, answer_output, logs_output, status_bar],
                )

            # ── Tab 2: Strateji Karşılaştırma ─────────────────────────────
            with gr.Tab("⚖️ Strateji Karşılaştır"):
                gr.Markdown("### Aynı görevi farklı stratejilerle çalıştır")

                with gr.Row():
                    with gr.Column(scale=2):
                        compare_task = gr.Textbox(
                            label="📋 Karşılaştırılacak Görev",
                            placeholder="Örnek: Makine öğrenmesinde overfitting nedir?",
                            lines=3,
                        )
                    with gr.Column(scale=1):
                        strategy_checkboxes = gr.CheckboxGroup(
                            choices=list(STRATEGIES.keys()),
                            value=list(STRATEGIES.keys())[:3],
                            label="⚙️ Karşılaştırılacak Stratejiler",
                        )

                compare_agent_count = gr.Slider(
                            minimum=2, maximum=7, value=3, step=1,
                            label="👥 Ajan Sayısı (Majority Voting, Hierarchical, Chain için)",
                        )
                compare_btn = gr.Button("⚖️ Karşılaştır", variant="primary", size="lg")

                with gr.Row():
                    with gr.Column():
                        compare_results = gr.Textbox(
                            label="📄 Detaylı Sonuçlar",
                            lines=20, interactive=False,
                        )
                    with gr.Column():
                        compare_table = gr.Textbox(
                            label="📊 Karşılaştırma Tablosu",
                            lines=10, interactive=False,
                        )

                compare_btn.click(
                    fn=compare_strategies,
                    inputs=[compare_task, strategy_checkboxes, compare_agent_count],
                    outputs=[compare_results, compare_table],
                )

            # ── Tab 3: Benchmark Grafikleri ───────────────────────────────
            with gr.Tab("📈 Benchmark Sonuçları"):
                gr.Markdown("### Benchmark metrikleri ve görselleştirmeler")

                with gr.Row():
                    metrics_btn = gr.Button("📊 Metrik Özeti Göster", variant="secondary")
                    regen_btn   = gr.Button("🔄 Grafikleri Yenile", variant="secondary")

                metrics_output = gr.Textbox(
                    label="📊 Metrik Özeti",
                    value=get_metrics_summary(),
                    lines=15, interactive=False,
                )
                regen_status = gr.Textbox(label="Durum", interactive=False, lines=1)

                gr.Markdown("### 📊 Grafikler")
                charts = load_benchmark_charts()
                if charts:
                    gallery = gr.Gallery(
                        value=charts,
                        label="Benchmark Grafikleri",
                        columns=2,
                        height=500,
                    )
                else:
                    gr.Markdown("⚠️ Henüz grafik üretilmemiş. Önce benchmark çalıştırın.")
                    gallery = gr.Gallery(label="Benchmark Grafikleri", columns=2, height=500)

                metrics_btn.click(fn=get_metrics_summary, outputs=[metrics_output])
                regen_btn.click(fn=regenerate_charts, outputs=[regen_status, gallery])

            # ── Tab 4: Sistem Hakkında ────────────────────────────────────
            with gr.Tab("ℹ️ Sistem Hakkında"):
                gr.Markdown(f"""
                ## Sistem Bilgisi
                
                | Özellik | Değer |
                |---------|-------|
                | LLM Modu | {llm_badge} |
                | Model | Gemini 2.5 Flash |
                | Desteklenen Strateji | 6 (S1, S1+, S3, S4, S5, S6) |
                | Benchmark Görev Sayısı | 12 (4 Tier × 3) |
                
                ## Görev Tier Açıklamaları
                
                | Tier | Seviye | Açıklama | Örnek |
                |------|--------|----------|-------|
                | T1 | Atomik | Tek adımlı, kesin cevaplı | 15+27=? |
                | T2 | Bileşik | Çok adımlı, birden fazla beceri | Özet + duygu analizi |
                | T3 | Çelişkili | Yanıltıcı bilgi, eleştirel düşünce | Mantık tuzağı |
                | T4 | Yaratıcı | Açık uçlu, subjektif | Hikaye yazma |
                
                ## Strateji Açıklamaları
                
                | Strateji | Açıklama | Token Maliyeti |
                |----------|----------|----------------|
                | Solo (S1) | Tek ajan, tek geçiş | En düşük |
                | Solo+Refine (S1+) | 3 iteratif iyileştirme | Orta |
                | Sequential Chain (S3) | Pipeline zinciri | Orta |
                | Hierarchical (S4) | Lider + workerlar | Yüksek |
                | Debate (S5) | 2 ajan + hakem | En yüksek |
                | Majority Voting (S6) | N bağımsız ajan | Orta-düşük |
                
                ## API Anahtarı Ayarlama
                
                ```bash
                # Windows CMD
                set GEMINI_API_KEY=AIza...
                python dashboard.py
                
                # Linux/Mac
                export GEMINI_API_KEY=AIza...
                python dashboard.py
                ```
                
                Ücretsiz API anahtarı: https://aistudio.google.com/apikey
                """)

    return demo


# ─── Main ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("Dashboard başlatılıyor...")
    print(f"LLM Modu: {'Gemini API' if USE_LLM else 'Simülasyon'}")
    
    demo = build_ui()
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        inbrowser=True,
    )
