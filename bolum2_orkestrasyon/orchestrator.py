"""
Bölüm 2: Orkestratör
Strateji adı alır, uygun ajan konfigürasyonunu kurar ve çalıştırır.
JSON formatında ajan iletişim logları kaydeder.
"""

import json
import os
import time
from datetime import datetime
from pathlib import Path

from agent import Agent, setup_gemini
from strategies import (
    OrchestratorResult,
    run_solo,
    run_solo_refinement,
    run_sequential_chain,
    run_hierarchical,
    run_debate,
    run_majority_voting,
)

# Log dizini
LOG_DIR = Path(__file__).parent.parent / "logs"
LOG_DIR.mkdir(exist_ok=True)


# ─── Sistem Promptları ────────────────────────────────────────────────────────

def _make_agent(name: str, role: str, specialty: str, use_llm: bool) -> Agent:
    system_prompt = (
        f"Sen {role} rolünde çalışan bir yapay zeka ajanısın. "
        f"Uzmanlık alanın: {specialty}. "
        f"Her zaman Türkçe yanıt ver. "
        f"Yanıtların yapılandırılmış, açık ve kapsamlı olsun."
    )
    return Agent(name=name, role=role, system_prompt=system_prompt, use_llm=use_llm)


# ─── Orchestrator ─────────────────────────────────────────────────────────────

class Orchestrator:
    """
    Çoklu-ajan orkestrasyon motoru.
    Strateji adına göre uygun ajan konfigürasyonunu kurar ve çalıştırır.
    """

    SUPPORTED_STRATEGIES = {
        "solo", "solo_refinement", "sequential_chain",
        "hierarchical", "debate", "majority_voting",
    }

    def __init__(
        self,
        strategy:    str,
        use_llm:     bool = True,
        agent_count: int  = 3,
        save_logs:   bool = True,
    ):
        """
        Args:
            strategy:    Strateji adı (solo, debate, hierarchical, vb.)
            use_llm:     Gemini API kullanılsın mı?
            agent_count: Kullanılacak ajan sayısı (scaling deneyleri için)
            save_logs:   JSON log kaydedilsin mi?
        """
        strategy = strategy.lower().replace("-", "_").replace("+", "_refinement")
        if strategy not in self.SUPPORTED_STRATEGIES:
            raise ValueError(
                f"Desteklenmeyen strateji: {strategy!r}. "
                f"Desteklenenler: {self.SUPPORTED_STRATEGIES}"
            )

        self.strategy    = strategy
        self.use_llm     = use_llm
        self.agent_count = max(agent_count, 1)
        self.save_logs   = save_logs

    def run(self, task: str) -> OrchestratorResult:
        """
        Görevi seçili stratejiyle çalıştırır.

        Args:
            task: Çözülecek görev metni

        Returns:
            OrchestratorResult: final_answer, agent_logs, total_tokens, elapsed_time
        """
        # Her çalıştırmada ajanların loglarını temizlemek için yeni ajanlar oluştur
        result = self._dispatch(task)

        if self.save_logs:
            self._save_log(result)

        return result

    def _dispatch(self, task: str) -> OrchestratorResult:
        """Strateji adına göre ilgili runner fonksiyonunu çağırır."""
        ul = self.use_llm

        if self.strategy == "solo":
            agent = _make_agent("Ajan-Solo", "Genel Analist", "kapsamlı problem çözme", ul)
            return run_solo(agent, task)

        elif self.strategy == "solo_refinement":
            agent = _make_agent("Ajan-Refiner", "Öz-İyileştirici Analist",
                                "iteratif iyileştirme ve kalite artırma", ul)
            return run_solo_refinement(agent, task, iterations=3)

        elif self.strategy == "sequential_chain":
            agents = [
                _make_agent("Zincir-1-Araştırmacı", "Araştırmacı",
                            "bilgi toplama ve ön analiz", ul),
                _make_agent("Zincir-2-Analist", "Analist",
                            "derinlemesine analiz ve yorumlama", ul),
                _make_agent("Zincir-3-Editör", "Editör",
                            "metin kalitesi, netlik ve yapı", ul),
            ][:max(self.agent_count, 2)]
            return run_sequential_chain(agents, task)

        elif self.strategy == "hierarchical":
            leader = _make_agent("Lider", "Orkestratör",
                                 "görev planlama ve sonuç sentezi", ul)
            workers = [
                _make_agent(f"Worker-{i+1}", f"Uzman-{i+1}",
                            f"alan {i+1} analizi", ul)
                for i in range(max(self.agent_count - 1, 2))
            ]
            return run_hierarchical(leader, workers, task)

        elif self.strategy == "debate":
            proponent = _make_agent("Savunucu",  "Proponent",
                                    "güçlü argüman geliştirme ve savunma", ul)
            opponent  = _make_agent("Muhalif",   "Opponent",
                                    "eleştirel düşünce ve karşı argüman", ul)
            judge     = _make_agent("Hakem",     "Arbitrator",
                                    "nesnel değerlendirme ve karar verme", ul)
            return run_debate(proponent, opponent, judge, task, rounds=2)

        elif self.strategy == "majority_voting":
            n_agents = max(self.agent_count, 3)
            agents = [
                _make_agent(f"Voter-{i+1}", f"Değerlendirici-{i+1}",
                            f"bağımsız analiz perspektifi {i+1}", ul)
                for i in range(n_agents)
            ]
            return run_majority_voting(agents, task)

        else:
            raise RuntimeError(f"Dispatch hatası: {self.strategy}")

    def _save_log(self, result: OrchestratorResult) -> Path:
        """Sonucu JSON olarak logs/ dizinine kaydeder."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:18]
        filename  = f"{result.strategy}_{timestamp}.json"
        filepath  = LOG_DIR / filename

        log_data = {
            "strategy":        result.strategy,
            "task":            result.task,
            "rounds":          result.agent_logs,
            "final_answer":    result.final_answer,
            "total_tokens":    result.total_tokens,
            "elapsed_time_sec": result.elapsed_time,
            "agent_count":     result.agent_count,
            "timestamp":       timestamp,
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(log_data, f, ensure_ascii=False, indent=2)

        return filepath


# ─── Demo ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    use_llm = setup_gemini()
    print(f"Gemini API: {'aktif' if use_llm else 'simülasyon modu'}\n")

    task = "Makine öğrenmesinde overfitting sorununu açıkla ve çözüm yollarını sırala."

    strategies = ["solo", "solo_refinement", "sequential_chain", "hierarchical", "debate", "majority_voting"]

    for strat in strategies:
        print(f"\n{'='*50}")
        print(f"Strateji: {strat.upper()}")
        print(f"{'='*50}")

        orch = Orchestrator(strategy=strat, use_llm=use_llm, agent_count=3, save_logs=True)
        result = orch.run(task)

        print(f"Strateji     : {result.strategy}")
        print(f"Ajan Sayısı  : {result.agent_count}")
        print(f"Toplam Token : {result.total_tokens}")
        print(f"Süre         : {result.elapsed_time}s")
        print(f"Yanıt (özet) : {result.final_answer[:120]}...")
        print(f"Log adımları : {len(result.agent_logs)}")
