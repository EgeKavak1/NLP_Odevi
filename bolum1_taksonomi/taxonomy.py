"""
Bölüm 1: LLM Tabanlı Çoklu-Ajan Sistemleri Taksonomisi
4 boyutlu taksonomi: Topology, CommunicationProtocol, ConflictResolution, TaskDecomposition
"""

from enum import Enum
from dataclasses import dataclass
from typing import Optional


# ─── Boyut 1: Topoloji ───────────────────────────────────────────────────────

class Topology(Enum):
    CENTRALIZED         = "Centralized"
    DECENTRALIZED_FLAT  = "Decentralized-Flat"
    HIERARCHICAL        = "Hierarchical"
    DYNAMIC             = "Dynamic"


# ─── Boyut 2: İletişim Protokolü ─────────────────────────────────────────────

class CommunicationProtocol(Enum):
    NATURAL_LANGUAGE     = "NaturalLanguage"
    STRUCTURED_ARTIFACTS = "StructuredArtifacts"
    SHARED_MEMORY        = "SharedMemory"
    EVENT_BUS            = "EventBus"


# ─── Boyut 3: Çakışma Çözümü ─────────────────────────────────────────────────

class ConflictResolution(Enum):
    ARBITRATOR    = "Arbitrator"
    VOTING        = "Voting"
    DEBATE        = "Debate"
    CONSENSUS     = "Consensus"
    METACOGNITIVE = "Metacognitive"


# ─── Boyut 4: Görev Ayrıştırma ───────────────────────────────────────────────

class TaskDecomposition(Enum):
    NONE        = "None"
    PREDEFINED  = "Predefined"
    LLM_PLANNED = "LLMPlanned"
    ADAPTIVE    = "Adaptive"


# ─── Strategy Dataclass ──────────────────────────────────────────────────────

@dataclass
class Strategy:
    name:          str
    topology:      Topology
    communication: CommunicationProtocol
    resolution:    ConflictResolution
    decomposition: TaskDecomposition
    description:   Optional[str] = None

    def __repr__(self):
        return (
            f"Strategy(name={self.name!r}, "
            f"topology={self.topology}, "
            f"communication={self.communication}, "
            f"resolution={self.resolution}, "
            f"decomposition={self.decomposition})"
        )


# ─── Tez Önerisindeki 9 Strateji (S1–S9) ────────────────────────────────────

STRATEGIES: dict[str, Strategy] = {
    "S1": Strategy(
        name="Solo",
        topology=Topology.CENTRALIZED,
        communication=CommunicationProtocol.NATURAL_LANGUAGE,
        resolution=ConflictResolution.ARBITRATOR,
        decomposition=TaskDecomposition.NONE,
        description="Tek ajan, tek seferde yanıt üretir. Baseline."
    ),
    "S1+": Strategy(
        name="Solo+SelfRefinement",
        topology=Topology.CENTRALIZED,
        communication=CommunicationProtocol.NATURAL_LANGUAGE,
        resolution=ConflictResolution.METACOGNITIVE,
        decomposition=TaskDecomposition.ADAPTIVE,
        description="Tek ajan, kendi çıktısını iteratif olarak iyileştirir."
    ),
    "S2": Strategy(
        name="ParallelIndependent",
        topology=Topology.DECENTRALIZED_FLAT,
        communication=CommunicationProtocol.NATURAL_LANGUAGE,
        resolution=ConflictResolution.VOTING,
        decomposition=TaskDecomposition.NONE,
        description="N ajan paralel bağımsız çalışır, basit birleştirme."
    ),
    "S3": Strategy(
        name="SequentialChain",
        topology=Topology.CENTRALIZED,
        communication=CommunicationProtocol.STRUCTURED_ARTIFACTS,
        resolution=ConflictResolution.CONSENSUS,
        decomposition=TaskDecomposition.PREDEFINED,
        description="Ajanlar sırayla çalışır, her biri öncekinin çıktısını alır."
    ),
    "S4": Strategy(
        name="Hierarchical",
        topology=Topology.HIERARCHICAL,
        communication=CommunicationProtocol.STRUCTURED_ARTIFACTS,
        resolution=ConflictResolution.ARBITRATOR,
        decomposition=TaskDecomposition.LLM_PLANNED,
        description="Lider ajan görevi alt-ajanlara dağıtır, sonuçları birleştirir."
    ),
    "S5": Strategy(
        name="Debate",
        topology=Topology.DECENTRALIZED_FLAT,
        communication=CommunicationProtocol.NATURAL_LANGUAGE,
        resolution=ConflictResolution.DEBATE,
        decomposition=TaskDecomposition.NONE,
        description="İki ajan karşılıklı argüman üretir, bir hakem karar verir."
    ),
    "S6": Strategy(
        name="MajorityVoting",
        topology=Topology.DECENTRALIZED_FLAT,
        communication=CommunicationProtocol.NATURAL_LANGUAGE,
        resolution=ConflictResolution.VOTING,
        decomposition=TaskDecomposition.NONE,
        description="N ajan bağımsız yanıt verir, çoğunluk oyu ile seçilir."
    ),
    "S7": Strategy(
        name="SharedMemoryConsensus",
        topology=Topology.DECENTRALIZED_FLAT,
        communication=CommunicationProtocol.SHARED_MEMORY,
        resolution=ConflictResolution.CONSENSUS,
        decomposition=TaskDecomposition.ADAPTIVE,
        description="Ajanlar ortak belleği okuyup yazarak konsensüse ulaşır."
    ),
    "S8": Strategy(
        name="EventDrivenDynamic",
        topology=Topology.DYNAMIC,
        communication=CommunicationProtocol.EVENT_BUS,
        resolution=ConflictResolution.METACOGNITIVE,
        decomposition=TaskDecomposition.ADAPTIVE,
        description="Olay tabanlı dinamik ajan aktivasyonu, meta-bilişsel çözüm."
    ),
    "S9": Strategy(
        name="HybridHierarchicalDebate",
        topology=Topology.HIERARCHICAL,
        communication=CommunicationProtocol.STRUCTURED_ARTIFACTS,
        resolution=ConflictResolution.DEBATE,
        decomposition=TaskDecomposition.LLM_PLANNED,
        description="Hiyerarşik yapı içinde tartışma tabanlı çakışma çözümü."
    ),
}


# ─── Framework Sınıflandırma Sözlüğü ─────────────────────────────────────────

FRAMEWORK_CLASSIFICATIONS: dict[str, Strategy] = {
    "MetaGPT": Strategy(
        name="MetaGPT",
        topology=Topology.HIERARCHICAL,
        communication=CommunicationProtocol.STRUCTURED_ARTIFACTS,
        resolution=ConflictResolution.ARBITRATOR,
        decomposition=TaskDecomposition.PREDEFINED,
        description="Yazılım mühendisliği rollerine dayalı hiyerarşik yapı."
    ),
    "AutoGen": Strategy(
        name="AutoGen",
        topology=Topology.DYNAMIC,
        communication=CommunicationProtocol.NATURAL_LANGUAGE,
        resolution=ConflictResolution.CONSENSUS,
        decomposition=TaskDecomposition.LLM_PLANNED,
        description="Çok-tur doğal dil konuşmaları, dinamik ajan aktivasyonu."
    ),
    "CrewAI": Strategy(
        name="CrewAI",
        topology=Topology.HIERARCHICAL,
        communication=CommunicationProtocol.STRUCTURED_ARTIFACTS,
        resolution=ConflictResolution.ARBITRATOR,
        decomposition=TaskDecomposition.PREDEFINED,
        description="Rol tabanlı mürettebat yapısı, sıralı görev delegasyonu."
    ),
    "LangGraph": Strategy(
        name="LangGraph",
        topology=Topology.DYNAMIC,
        communication=CommunicationProtocol.SHARED_MEMORY,
        resolution=ConflictResolution.METACOGNITIVE,
        decomposition=TaskDecomposition.ADAPTIVE,
        description="Graf tabanlı durum makinesi, koşullu kenar yönlendirmesi."
    ),
    "ChatDev": Strategy(
        name="ChatDev",
        topology=Topology.HIERARCHICAL,
        communication=CommunicationProtocol.NATURAL_LANGUAGE,
        resolution=ConflictResolution.DEBATE,
        decomposition=TaskDecomposition.PREDEFINED,
        description="Yazılım şirketi simülasyonu, rol tabanlı sohbet zincirleri."
    ),
    "CAMEL": Strategy(
        name="CAMEL",
        topology=Topology.DECENTRALIZED_FLAT,
        communication=CommunicationProtocol.NATURAL_LANGUAGE,
        resolution=ConflictResolution.CONSENSUS,
        decomposition=TaskDecomposition.LLM_PLANNED,
        description="İki ajan rol oyunu, görev odaklı işbirliği."
    ),
    "AgentVerse": Strategy(
        name="AgentVerse",
        topology=Topology.DYNAMIC,
        communication=CommunicationProtocol.EVENT_BUS,
        resolution=ConflictResolution.VOTING,
        decomposition=TaskDecomposition.ADAPTIVE,
        description="Çok-ajan simülasyon ortamı, dinamik takım oluşturma."
    ),
}


# ─── classify() Fonksiyonu ───────────────────────────────────────────────────

def classify(framework_name: str) -> Strategy:
    """
    Verilen bir framework adı için taksonomi eşleştirmesini döndürür.

    Args:
        framework_name: Framework adı (büyük/küçük harf duyarsız)

    Returns:
        Strategy dataclass'ı

    Raises:
        ValueError: Desteklenmeyen framework adı girilirse
    """
    normalized = framework_name.strip()
    # Büyük/küçük harf duyarsız arama
    for key, strategy in FRAMEWORK_CLASSIFICATIONS.items():
        if key.lower() == normalized.lower():
            return strategy

    supported = ", ".join(FRAMEWORK_CLASSIFICATIONS.keys())
    raise ValueError(
        f"'{framework_name}' desteklenmiyor. "
        f"Desteklenen framework'ler: {supported}"
    )


def list_strategies() -> None:
    """Tüm S1-S9 stratejilerini yazdırır."""
    print("=" * 60)
    print("TANIMLI STRATEJİLER (S1–S9)")
    print("=" * 60)
    for sid, strategy in STRATEGIES.items():
        print(f"\n[{sid}] {strategy.name}")
        print(f"  Topoloji     : {strategy.topology.value}")
        print(f"  İletişim     : {strategy.communication.value}")
        print(f"  Çakışma Çöz. : {strategy.resolution.value}")
        print(f"  Görev Ayrıştırma: {strategy.decomposition.value}")
        if strategy.description:
            print(f"  Açıklama     : {strategy.description}")


# ─── Demo ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=== classify() Demosu ===\n")

    test_frameworks = ["MetaGPT", "AutoGen", "CrewAI", "LangGraph", "ChatDev", "CAMEL", "AgentVerse"]
    for fw in test_frameworks:
        result = classify(fw)
        print(f"classify({fw!r}):")
        print(f"  {result}\n")

    print("\n")
    list_strategies()

    # Hata testi
    print("\n=== Hata Testi ===")
    try:
        classify("UnknownFramework")
    except ValueError as e:
        print(f"ValueError: {e}")
