# LLM Tabanlı Çoklu-Ajan İşbirliği Sistemi

**Ders:** Doğal Dil İşleme (NLP) — 4. Sınıf  
**Dönem:** 2025–2026 Bahar  
**Model:** Gemini 2.5 Flash  
**Programlama Dili:** Python 3.10+

---

## Proje Yapısı

```
NLP_Odevi/
├── run_all.py                        # Ana çalıştırıcı (tek komut)
├── scaling_experiment.py             # Bonus: Scaling deneyi
├── dashboard.py                      # Bonus: Gradio web arayüzü
├── baslat.bat                        # Windows: dashboard'u tek tıkla aç
├── requirements.txt
├── README.md
├── bolum1_taksonomi/
│   └── taxonomy.py                   # Enum, Strategy, classify()
├── bolum2_orkestrasyon/
│   ├── agent.py                      # Agent sınıfı (Gemini entegrasyonlu)
│   ├── strategies.py                 # S1, S1+, S3, S4, S5, S6
│   └── orchestrator.py              # Orchestrator sınıfı
├── bolum3_benchmark/
│   ├── tasks.json                    # 12 görev (4 tier × 3)
│   └── benchmark_runner.py
├── bolum4_degerlendirme/
│   ├── metrics.py                    # TSR, OQS, CEI, Cost
│   └── results/                      # Çıktı dosyaları
├── bolum5_rapor/
│   ├── generate_figures.py           # 4 grafik üretici
│   └── *.png                         # Üretilen grafikler
└── logs/                             # JSON ajan iletişim logları
```

---

## Kurulum

```bash
# 1. Sanal ortam (önerilir)
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Bağımlılıklar
pip install -r requirements.txt

# 3. Gemini API anahtarı (ücretsiz)
# https://aistudio.google.com/apikey adresinden alın
export GEMINI_API_KEY="your_api_key_here"   # Linux/Mac
# set GEMINI_API_KEY=your_api_key_here       # Windows CMD
```

---

## Çalıştırma

### Dashboard (Önerilen)
```bash
# Windows: baslat.bat'a çift tıklayın
# Linux/Mac:
export GEMINI_API_KEY="..."
python dashboard.py
```
Tarayıcıda `http://localhost:7860` adresinde açılır.

### Komut Satırı

```bash
# Tüm pipeline (simülasyon modu)
python run_all.py

# Gemini API ile gerçek LLM
python run_all.py --llm

# Hızlı test (Solo + Debate, 24 çalıştırma)
python run_all.py --llm --quick

# Scaling deneyi dahil (bonus)
python run_all.py --llm --scaling

# Sadece grafikleri üret
python run_all.py --figures
```

---

## Bölüm Bölüm Çalıştırma

```bash
# Bölüm 1 — Taksonomi
cd bolum1_taksonomi && python taxonomy.py

# Bölüm 2 — Orkestrasyon
cd bolum2_orkestrasyon && python orchestrator.py

# Bölüm 3 — Benchmark
cd bolum3_benchmark && python benchmark_runner.py

# Bölüm 4 — Metrikler
cd bolum4_degerlendirme && python metrics.py

# Bölüm 5 — Grafikler
cd bolum5_rapor && python generate_figures.py

# Bonus — Scaling
python scaling_experiment.py
```

---

## Uygulanan Stratejiler

| Kod | Strateji | Açıklama | Ajan Sayısı |
|-----|----------|----------|-------------|
| S1  | Solo | Tek ajan, tek geçiş | 1 |
| S1+ | Solo+Refinement | 3 iteratif iyileştirme | 1 |
| S3  | Sequential Chain | Pipeline zinciri | N |
| S4  | Hierarchical | Lider + worker ajanlar | N+1 |
| S5  | Debate | 2 ajan + hakem | 3 |
| S6  | Majority Voting | N bağımsız ajan + oylama | N |

---

## Benchmark Görevleri

| Tier | Seviye | Görev Sayısı | Örnek |
|------|--------|-------------|-------|
| T1 | Atomik | 3 | 15+27=? |
| T2 | Bileşik | 3 | Özet + duygu analizi |
| T3 | Çelişkili | 3 | Mantık tuzağı çürütme |
| T4 | Yaratıcı | 3 | Hikaye yazma |

---

## Beklenen Çıktılar

| Dosya | Açıklama |
|-------|----------|
| `bolum4_degerlendirme/results/benchmark_*.json` | Ham benchmark sonuçları |
| `bolum4_degerlendirme/results/benchmark_*.csv` | CSV formatında sonuçlar |
| `bolum4_degerlendirme/results/full_metrics_report.json` | TSR, OQS, CEI, Cost |
| `bolum5_rapor/fig*.png` | Benchmark grafikleri |
| `logs/*.json` | Ajan iletişim logları |

---

## Bonus Özellikler

- **Gerçek LLM Entegrasyonu** (+5): Gemini 2.5 Flash API
- **Scaling Deneyi** (+5): 3/5/7 ajan karşılaştırması
- **Web Arayüzü** (+5): Gradio dashboard (4 sekme)

---

## Akademik Dürüstlük Beyanı

Bu projede Claude (Anthropic) yapay zeka aracından yararlanılmıştır:
- Kod iskeleti oluşturma ve hata ayıklamada yardım alınmıştır.
- Tüm kod incelenmiş, anlaşılmış ve gerektiğinde değiştirilmiştir.
- Rapor içeriği (analiz, tartışma, sonuçlar) özgün olarak yazılmıştır.

---

## Referanslar

- AutoGen: https://microsoft.github.io/autogen/
- LangGraph: https://langchain-ai.github.io/langgraph/
- CrewAI: https://docs.crewai.com/
- Google Gemini API: https://ai.google.dev/
