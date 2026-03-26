"""
Bölüm 2: Agent Sınıfı
Gemini API entegrasyonlu LLM ajanı. (google-genai SDK)
"""

import os
import time
import random
from dataclasses import dataclass, field
from typing import Optional

try:
    from google import genai
    from google.genai import types as genai_types
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

GEMINI_MODEL   = "gemini-2.5-flash"
_gemini_client = None


def setup_gemini(api_key: Optional[str] = None) -> bool:
    global _gemini_client
    if not GEMINI_AVAILABLE:
        return False
    key = api_key or os.environ.get("GEMINI_API_KEY", "")
    if not key:
        return False
    _gemini_client = genai.Client(api_key=key)
    return True


@dataclass
class AgentMessage:
    agent_name: str
    role:       str
    content:    str
    tokens:     int = 0
    timestamp:  float = field(default_factory=time.time)


class Agent:
    def __init__(self, name, role, system_prompt, use_llm=True, temperature=0.7):
        self.name          = name
        self.role          = role
        self.system_prompt = system_prompt
        self.use_llm       = use_llm and GEMINI_AVAILABLE and (_gemini_client is not None)
        self.temperature   = temperature
        self._message_log  = []

    def respond(self, prompt: str, context: str = "") -> str:
        full_prompt = (context + "\n\n" + prompt).strip() if context else prompt
        if self.use_llm:
            return self._llm_respond(full_prompt)
        return self._simulated_respond(full_prompt)

    def _llm_respond(self, prompt: str) -> str:
        global _gemini_client
        try:
            config = genai_types.GenerateContentConfig(
                system_instruction=self.system_prompt,
                temperature=self.temperature,
            )
            response = _gemini_client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config=config,
            )
            text = response.text.strip() if response.text else ""
            tokens = 0
            if hasattr(response, "usage_metadata") and response.usage_metadata:
                tokens = getattr(response.usage_metadata, "total_token_count", 0) or len(text.split()) * 2
            else:
                tokens = len(text.split()) * 2
            self._message_log.append(AgentMessage(agent_name=self.name, role=self.role, content=text, tokens=tokens))
            return text
        except Exception as e:
            print("  [API hata - simülasyona geciliyor: " + str(e) + "]")
            return self._simulated_respond(prompt)

    def _simulated_respond(self, prompt: str) -> str:
        time.sleep(random.uniform(0.05, 0.15))
        prompt_lower = prompt.lower()
        role_lower   = self.role.lower()

        if any(k in prompt_lower for k in ["kac", "kaç", "hesapla", "toplam", "matematik"]):
            t = self.name + " Matematiksel analiz: Problemi adım adım çözüyorum. Sistematik yaklaşımla doğru cevaba ulaşıyorum."
        elif any(k in prompt_lower for k in ["çevir", "translate", "ingilizce", "turkce", "türkçe"]):
            t = self.name + " Çeviri görevi: Metni kaynak dilden hedef dile çevirirken anlam bütünlüğünü koruyorum."
        elif any(k in prompt_lower for k in ["özetle", "özet", "summarize"]):
            t = self.name + " Metin analizi tamamlandı. Ana temalar belirlendi, destekleyici kanıtlar değerlendirildi, sonuçlar sentezlendi."
        elif any(k in prompt_lower for k in ["duygu", "sentiment", "pozitif", "negatif"]):
            t = self.name + " Duygu analizi: Metin pozitif duygusal yük taşımaktadır. Güven skoru 0.78. Tespit edilen duygular: memnuniyet, umut."
        elif any(k in role_lower for k in ["hakem", "arbitrator", "judge"]):
            t = self.name + " Hakemlik değerlendirmesi: Argümanları inceledim. Her iki tarafın güçlü ve zayıf yönlerini değerlendirerek nesnel karar veriyorum."
        else:
            choices = [
                self.name + " (" + self.role + " rolünde) Görev analiz edildi. Kapsamlı yanıt hazırlandı. Tutarlı ve doğrulanabilir çözüm sunuluyor.",
                self.name + " Değerlendirme tamamlandı. Yapısal analiz, bağlamsal değerlendirme ve sentez aşamaları uygulandı.",
                self.name + " Sonuç: Görev başarıyla işlendi. Çoklu değerlendirme kriterleri gözetilerek optimum yanıt üretildi.",
            ]
            t = random.choice(choices)

        tokens = len(t.split()) + len(prompt.split())
        self._message_log.append(AgentMessage(agent_name=self.name, role=self.role, content=t, tokens=tokens))
        return t

    def get_log(self):
        return self._message_log.copy()

    def clear_log(self):
        self._message_log.clear()

    def __repr__(self):
        return "Agent(name=" + self.name + ", role=" + self.role + ", llm=" + str(self.use_llm) + ")"


if __name__ == "__main__":
    llm_active = setup_gemini()
    print("Gemini API aktif: " + str(llm_active))
    agent = Agent("TestAjan", "Analist", "Sen yardımcı bir analistsin. Türkçe yanıt ver.", use_llm=llm_active)
    yanit = agent.respond("Python listeler hakkında kısaca açıkla.")
    print("Yanıt:\n" + yanit)
