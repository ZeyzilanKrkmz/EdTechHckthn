"""Deterministik Kiko cevapları ve ruh hâli eşlemesi (SEMRA-AI-02/03).

LLM kapalıyken (MOCK_MODE), hata/timeout sonrası (DEMO_FALLBACK) veya çıktı denetimi
başarısız olduğunda kullanılır. Her cevap `kiko_guard.check_reply` denetiminden geçmek
zorundadır (testle zorlanır). Seçim deterministiktir: aynı anahtar → aynı cevap.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence

from app.ai.kiko_prompt import ReplyIntent
from app.models import KikoMood

DETERMINISTIC_REPLIES: dict[ReplyIntent, tuple[str, ...]] = {
    ReplyIntent.opening_misconception: (
        "Merhaba, ben Kiko! Derin Deniz Üssü'nde iki su tankı var: biri çok geniş, biri dar ama "
        "ikisinde de su 5 metre yüksekliğinde. Benim bir tahminim var ama emin değilim: geniş "
        "tankın dibine daha çok basınç biner, çünkü içinde çok daha fazla su var. Sen ne "
        "düşünüyorsun?",
    ),
    ReplyIntent.defend_misconception: (
        "Hmm, yine de geniş tankta tonlarca fazladan su var. O kadar suyun ağırlığı dibe hiç "
        "yansımıyor mu sence?",
        "İlginç bir fikir! Bunu bana bir havuz ve bir bardak gibi bir örnekle anlatır mısın?",
        "Bunu test etmek için aklına gelen basit bir deney var mı?",
    ),
    ReplyIntent.probe_depth: (
        "Dikkatimi çeken bir şey söyledin. Çok geniş ama sığ bir havuzla dar ama çok derin bir "
        "kuyuyu düşün. Hangisinin dibinde basınç daha fazla olurdu sence?",
        # "genişlik mi, yükseklik mi belirliyor?" ikilemi cevabı ima ettiği için çıkarıldı (K-012).
        "Biraz kafam karıştı! Bu iki tankı düşünürken bana yardım etmek için bir örnek verir "
        "misin?",
    ),
    ReplyIntent.concede_and_transfer: (
        "Tamam, beni ikna ettin, teşekkürler! Şimdi yeni bir durum: aynı derinlikte biri tatlı "
        "su, biri tuzlu su dolu iki tank var. Dipteki basınç için ne tahmin ediyorsun?",
        "Düşüncemi değiştirdim, sağ ol! Peki tanklardan birini su yerine aynı yüksekliğe kadar "
        "tuzlu suyla doldursak dipteki basınç sence nasıl değişir?",
    ),
    ReplyIntent.hint_density: (
        "Güzel düşünüyorsun. Aynı boy bardaklara tatlı su ve tuzlu su koyup tartsak hangisi daha "
        "ağır gelirdi sence?",
        "Sıvıyı değiştirdiğimizde, aynı hacimdeki iki sıvıdan hangisinin daha ağır olduğunu "
        "düşündün mü?",
    ),
    ReplyIntent.ask_density_reason: (
        "Bu ilginç bir tahmin! Sence tuzlu suyun dipte farklı bir etki yapmasının sebebi ne "
        "olabilir?",
        "Tahminini merak ettim. Tuzlu suyu tatlı sudan farklı kılan şey sence ne?",
    ),
    ReplyIntent.answer_request: (
        "Ben de emin değilim, elimde sadece bir tahmin var! Sence tahminim doğru mu, yanlış mı?",
        "Cevabı ben de bilmiyorum, o yüzden senin fikrin çok önemli. Sen ne düşünüyorsun?",
    ),
    ReplyIntent.answer_request_transfer: (
        "Bunu ben de bilmiyorum, bu yeni bir durum! Tuzlu suyla dolu tankta dipteki basınç için "
        "senin tahminin ne?",
        "Ben de merak ediyorum! Tatlı su yerine tuzlu su olsa dipte ne değişir sence?",
    ),
    ReplyIntent.wrap_up: (
        "Harika bir akıl yürütmeydi, birlikte çok güzel düşündük! Şimdi düşüncelerini "
        "öğretmenine göstermek için değerlendirmeye geçiyoruz.",
    ),
    ReplyIntent.after_evaluation: (
        "Derin Deniz Üssü görevi tamamlandı. Öğretmenin düşüncelerine birazdan göz atacak, "
        "ben de sabırsızlıkla bekliyorum!",
    ),
}

MOODS: dict[ReplyIntent, KikoMood] = {
    ReplyIntent.opening_misconception: KikoMood.curious,
    ReplyIntent.defend_misconception: KikoMood.curious,
    ReplyIntent.probe_depth: KikoMood.thinking,
    ReplyIntent.concede_and_transfer: KikoMood.happy,
    ReplyIntent.hint_density: KikoMood.thinking,
    ReplyIntent.ask_density_reason: KikoMood.curious,
    ReplyIntent.answer_request: KikoMood.thinking,
    ReplyIntent.answer_request_transfer: KikoMood.thinking,
    ReplyIntent.wrap_up: KikoMood.happy,
    ReplyIntent.after_evaluation: KikoMood.happy,
}


def deterministic_reply(intent: ReplyIntent, key: str, avoid: Sequence[str] = ()) -> str:
    """Aynı (intent, key) için hep aynı cevabı döndürür; anahtar değişince çeşitlilik sağlar.

    `key` örn. f"{session_id}:{turn}". Python'un `hash()`ı süreçler arası sabit olmadığı için
    sha256 kullanılır.

    `avoid`: Kiko'nun bir önceki mesajı; seçenek varsa aynısı art arda gönderilmez (AI-07
    denetimi: arka arkaya cevap isteyen öğrenci aynı cümleyi görüyordu).
    """
    options = DETERMINISTIC_REPLIES[intent]
    digest = hashlib.sha256(f"{intent.value}:{key}".encode()).digest()
    start = digest[0] % len(options)
    for offset in range(len(options)):
        candidate = options[(start + offset) % len(options)]
        if candidate not in avoid:
            return candidate
    return options[start]
