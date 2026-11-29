"""Deterministik Kiko cevapları ve ruh hâli eşlemesi (SEMRA-AI-02/03).

LLM kapalıyken (MOCK_MODE), hata/timeout sonrası (DEMO_FALLBACK) veya çıktı denetimi
başarısız olduğunda kullanılır. Her cevap `kiko_guard.check_reply` denetiminden geçmek
zorundadır (testle zorlanır). Seçim deterministiktir: aynı anahtar → aynı cevap.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence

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
    # Karar A (K-019 eki): gerekçe tek başına görevi bitirmez; Kiko onaylamadan (gerekçe yanlış
    # da olabilir) tahmini ve nedeni tek cümlede ister. Aynı gerekçeyi soran ipucu yerine gelir.
    ReplyIntent.ask_full_density: (
        "Hmm, bir düşünelim. Tahminini ve nedenini tuzlu su tankı için tek bir cümlede yazar "
        "mısın?",
        # İkinci istek cümle kalıbı verir; boşluklar cevabı açık etmez.
        'Şöyle başlayabilirsin: "Tuzlu su … olduğu için tuzlu su tankının dibindeki basınç …" '
        "Bu cümleyi sen tamamlar mısın?",
    ),
    # Y2.4: derinlik tekrarına ipucu yerine aynı soru; ipucu sayılmaz.
    ReplyIntent.restate_transfer: (
        "Evet, derinlik konusunda anlaştık! Şimdi yeni duruma bakalım: aynı derinlikte biri "
        "tatlı, biri tuzlu su dolu iki tank var. Dipteki basınç için ne düşünüyorsun?",
        "Derinlikte haklısın, buna katılıyorum. Peki aynı yükseklikte tatlı su ve tuzlu su "
        "olsaydı dipteki basınç sence nasıl olurdu?",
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
    # Basamaklar (UX H6, K-019). Kolay ipucu sonucu söylemez; anlatım kuralı verir ama iki tank
    # için sonucu öğrenciye bırakır ("aynı" demez).
    ReplyIntent.easy_hint_depth: (
        "Hmm, ben de takıldım. Bir şey fark ettim: tankların genişliği çok farklı ama ikisinde de "
        "su 5 metre yüksekliğinde. Bu benzerlik dipteki basınç hakkında sana ne düşündürüyor?",
        "Bir ipucu buldum: denizde daha derine daldıkça kulaklarımız daha çok zorlanır. Bunu iki "
        "tanka uygularsak sen ne düşünürsün?",
    ),
    ReplyIntent.easy_hint_density: (
        "Bir ipucu vereyim: tuz suda çözündüğü için bir bardak dolusu tuzlu su, aynı bardak "
        "dolusu tatlı sudan daha ağırdır. Bu fazladan ağırlık tankın dibinde sence neyi "
        "değiştirir?",
        "Bir şey hatırladım: yumurta tatlı suda batar ama tuzlu suda yüzer, çünkü tuzlu su daha "
        "yoğundur. Bu fark dipteki basıncı sence nasıl etkiler?",
    ),
    ReplyIntent.teach_depth: (
        "Galiba tahminim yanlışmış, araştırıp öğrendim: sıvının dibindeki basınç kabın "
        "genişliğine değil, suyun ne kadar derin olduğuna bağlıymış. Buna göre iki tankın "
        "dibindeki basınç için ne söylersin, neden?",
        "Bir şey öğrendim: dalgıç daha derine indikçe üstündeki su yükseldiği için basınç artar; "
        "kabın ne kadar geniş olduğu önemli değilmiş. O zaman bizim iki tankın dibi için ne "
        "dersin, neden?",
    ),
    ReplyIntent.teach_density: (
        "Sana öğrendiğim bir şeyi anlatayım: aynı derinlikte, yoğunluğu fazla olan sıvı dibe daha "
        "çok basınç yapar. Tuzlu su da tatlı sudan daha yoğundur. Buna göre tuzlu su tankının "
        "dibi için ne söylersin, neden?",
        "Öğrendiğim bir bilgi var: sıvı ne kadar yoğunsa aynı derinlikte dibe o kadar çok basınç "
        "yapar. Tuzlu su da tatlı sudan daha yoğun. Bu durumda iki tankın dibini nasıl "
        "karşılaştırırsın, neden?",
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
    ReplyIntent.ask_full_density: KikoMood.thinking,
    ReplyIntent.restate_transfer: KikoMood.curious,
    ReplyIntent.answer_request: KikoMood.thinking,
    ReplyIntent.answer_request_transfer: KikoMood.thinking,
    ReplyIntent.easy_hint_depth: KikoMood.thinking,
    ReplyIntent.easy_hint_density: KikoMood.thinking,
    ReplyIntent.teach_depth: KikoMood.curious,
    ReplyIntent.teach_density: KikoMood.curious,
    ReplyIntent.wrap_up: KikoMood.happy,
    ReplyIntent.after_evaluation: KikoMood.happy,
}


# Basamak replikleri sırayla verilir (K-019): önce senaryodaki bilgiye dikkat çeken ipucu, önce
# "tahminim yanlışmış" diyen anlatım. Hepsi kullanıldıysa bir önceki mesaj dışında baştan döner.
ORDERED_INTENTS: frozenset[ReplyIntent] = frozenset(
    {
        ReplyIntent.ask_full_density,
        ReplyIntent.easy_hint_depth,
        ReplyIntent.easy_hint_density,
        ReplyIntent.teach_depth,
        ReplyIntent.teach_density,
    }
)


def reply_options(
    intent: ReplyIntent, overrides: Mapping[ReplyIntent, tuple[str, ...]] | None = None
) -> tuple[str, ...]:
    """Senaryonun kendi cümleleri varsa onlar, yoksa ortak (Derin Deniz) cümleler."""
    if overrides and intent in overrides:
        return overrides[intent]
    return DETERMINISTIC_REPLIES[intent]


def ordered_reply(
    intent: ReplyIntent,
    previous_kiko: Sequence[str],
    overrides: Mapping[ReplyIntent, tuple[str, ...]] | None = None,
) -> str:
    """Bu konuşmada henüz kullanılmamış ilk replik; hepsi kullanıldıysa sonuncusu dışındaki ilk."""
    options = reply_options(intent, overrides)
    unused = [o for o in options if o not in previous_kiko]
    if unused:
        return unused[0]
    return next((o for o in options if o not in previous_kiko[-1:]), options[0])


def deterministic_reply(
    intent: ReplyIntent,
    key: str,
    avoid: Sequence[str] = (),
    overrides: Mapping[ReplyIntent, tuple[str, ...]] | None = None,
) -> str:
    """Aynı (intent, key) için hep aynı cevabı döndürür; anahtar değişince çeşitlilik sağlar.

    `key` örn. f"{session_id}:{turn}". Python'un `hash()`ı süreçler arası sabit olmadığı için
    sha256 kullanılır.

    `avoid`: Kiko'nun bir önceki mesajı; seçenek varsa aynısı art arda gönderilmez (AI-07
    denetimi: arka arkaya cevap isteyen öğrenci aynı cümleyi görüyordu).
    """
    options = reply_options(intent, overrides)
    digest = hashlib.sha256(f"{intent.value}:{key}".encode()).digest()
    start = digest[0] % len(options)
    for offset in range(len(options)):
        candidate = options[(start + offset) % len(options)]
        if candidate not in avoid:
            return candidate
    return options[start]
