"""Senaryo tanımları: görev bir veri tanımıdır, motor aynı kalır (K-031).

Bir senaryo şunları tanımlar: problem (Kiko'nun sistem talimatındaki ortam), hedef yanılgı,
derinlik aşamasında beklenen ilişki (iki tank aynı derinlikte mi, iki ölçüm farklı derinlikte
mi), sıvı eşanlamlıları ("deniz" = tuzlu su), Kiko'nun senaryoya özgü sabit cümleleri ve model
hedefleri, öğretmene giden "Sonraki adım" metinleri. Durum makinesi, denetim, değerlendirici ve
kavram denetleyicileri (derinlik, yoğunluk) bütün senaryolarda ortaktır.

Senaryo metni öğretmen ya da içerik ekibi tarafından yazılır ve gözden geçirilir; model
senaryoyu üretmez. Yeni metinlerin her biri Kiko denetiminden geçmek zorundadır (test).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Literal

from app.ai.kiko_prompt import DEFAULT_SETTING, ReplyIntent
from app.models import Topic

DepthRelation = Literal["equal", "deeper"]


@dataclass(frozen=True)
class ScenarioSpec:
    scenario_id: str
    title: str
    topic: Topic
    target_misconception: str  # KNOWN_MISCONCEPTIONS içinden
    setting: str  # Kiko'nun sistem talimatındaki senaryo cümlesi
    # "equal": iki kap aynı derinlikte (sonuç: basınç aynı). "deeper": aynı sıvıda iki farklı
    # derinlik (sonuç: derindeki basınç fazla).
    depth_relation: DepthRelation
    goals: Mapping[ReplyIntent, str] = field(default_factory=lambda: MappingProxyType({}))
    replies: Mapping[ReplyIntent, tuple[str, ...]] = field(
        default_factory=lambda: MappingProxyType({})
    )
    next_steps: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))
    # Yoğunluk aşamasında sıvı eşanlamlıları (küçük harfli ham metinde, ekleriyle).
    liquid_aliases: tuple[tuple[str, str], ...] = ()
    other_ids: frozenset[str] = frozenset()  # aynı tanımı kullanan kimlikler (destekli sürüm)

    def normalize_liquids(self, text: str) -> str:
        out = text
        for pattern, repl in self.liquid_aliases:
            out = re.sub(pattern, repl, out, flags=re.IGNORECASE)
        return out


# "deniz suyundan" → "tuzlu sudan": tamlama ekleri yalın sıvı adının ekine çevrilir.
_COMPOUND_SUFFIXES = (
    ("suyundan", "sudan"),
    ("suyunda", "suda"),
    ("suyuna", "suya"),
    ("suyunun", "suyun"),
    ("suyunu", "suyu"),
    ("suyu", "su"),
    ("su", "su"),
)
_PLACE_SUFFIXES = (
    ("de", "suda"),
    ("da", "suda"),
    ("in", "suyun"),
    ("ün", "suyun"),
    ("e", "suya"),
    ("a", "suya"),
    ("den", "sudan"),
    ("dan", "sudan"),
    ("", "su"),
)


def _liquid_aliases(place: str, adjective: str) -> tuple[tuple[str, str], ...]:
    """Yer adını ("deniz", "göl") sıvı adına ("tuzlu su", "tatlı su") ekleriyle çevirir."""
    compound = tuple(
        (rf"\b{place}\s+{form}\b", f"{adjective} {target}") for form, target in _COMPOUND_SUFFIXES
    )
    bare = tuple(
        (rf"\b{place}{suffix}\b", f"{adjective} {target}") for suffix, target in _PLACE_SUFFIXES
    )
    return compound + bare


DERIN_DENIZ = ScenarioSpec(
    scenario_id="derin_deniz_baraj_01",
    other_ids=frozenset({"derin_deniz_destekli_01"}),
    title="Derin Deniz: İki tank, bir tahmin",
    topic=Topic.sivi_basinci,
    target_misconception="sivi_basinci_kap_sekline_baglidir",
    setting=DEFAULT_SETTING,
    depth_relation="equal",
)

# Dalgıç Selin aynı gölde iki derinlikte ölçüm yapar (F3.2: farklı yaşam bağlamı). Kiko'nun
# yanılgısı: basınç suyun toplam miktarına bağlıdır, iki noktada aynıdır.
DALGIC = ScenarioSpec(
    scenario_id="dalgic_gol_01",
    title="Dalgıç: Gölün iki derinliği",
    topic=Topic.sivi_basinci,
    target_misconception="sivi_basinci_sivi_miktarina_baglidir",
    setting=(
        "Dalgıç Selin aynı gölde iki noktada basınç ölçüyor: biri 2 metre, diğeri 8 metre "
        "derinlikte. İki ölçüm de aynı göldeki aynı suyun içinde."
    ),
    depth_relation="deeper",
    liquid_aliases=_liquid_aliases("deniz", "tuzlu") + _liquid_aliases("göl", "tatlı"),
    goals=MappingProxyType(
        {
            ReplyIntent.defend_misconception: (
                "Hâlâ 'iki ölçüm aynı göldeki aynı miktarda suyun içinde, o yüzden basınç iki "
                "derinlikte de aynı' diye tahmin ediyorsun ve henüz ikna olmadın. Bu fikri "
                "söylerken 'bence' ya da 'tahminim' de; kesin bilgi gibi söyleme. İkna olduğunu "
                "söyleme, öğrenciyi övme. Kendi fikrini bir cümleyle savun, sonra öğrenciye "
                "yalnız tek bir şey sor: neden öyle düşündüğünü. Örnek biçim (aynısını yazma): "
                "'Bence iki nokta da aynı göldeki aynı suyun içinde, o yüzden basınç aynı olmalı. "
                "Sen neden farklı düşünüyorsun?'"
            ),
            ReplyIntent.probe_depth: (
                "Öğrencinin söyledikleri seni biraz düşündürdü ama hâlâ emin değilsin; ikna "
                "olduğunu söyleme, öğrenciyi övme, onun fikrini kendi cümlenle tekrar etme. "
                "Öğrenciye yalnız tek bir soru sor: bir yüzme havuzunun sığ ucu ile derin "
                "ucundan hangisinin dibinde basınç daha fazla olur?"
            ),
            ReplyIntent.concede_and_transfer: (
                "Fikrini değiştiren sensin: öğrenci seni ikna etti. Sadece “Teşekkür ederim!” "
                "de. Kuralı tekrar etme. Sonra yalnız şu soruyu öğrenciye 'sen' diye hitap "
                "ederek sor: 'Selin aynı 8 metre derinlikte biri tatlı su gölünde, biri tuzlu "
                "denizde ölçüm yapıyor; basınç için ne düşünüyorsun?'"
            ),
        }
    ),
    replies=MappingProxyType(
        {
            ReplyIntent.opening_misconception: (
                "Merhaba, ben Kiko! Dalgıç Selin aynı gölde iki noktada basınç ölçüyor: biri 2 "
                "metre, diğeri 8 metre derinlikte. Benim bir tahminim var ama emin değilim. Bence "
                "iki noktada da basınç aynıdır, çünkü ikisi de aynı göldeki aynı miktarda suyun "
                "içinde. Sen ne düşünüyorsun?",
            ),
            ReplyIntent.defend_misconception: (
                "Hmm, bence göldeki su miktarı iki noktada da aynı. Sence basınç neden farklı "
                "olsun?",
                "İlginç bir fikir! Bunu bana bir havuz ya da bir bardak gibi bir örnekle anlatır "
                "mısın?",
                "Bunu test etmek için aklına gelen basit bir deney var mı?",
            ),
            ReplyIntent.probe_depth: (
                "Dikkatimi çeken bir şey söyledin. Bir yüzme havuzunun sığ ucunu ve derin ucunu "
                "düşün. Hangisinin dibinde basınç daha fazla olurdu sence?",
                "Biraz kafam karıştı! Selin'in iki ölçümünü düşünürken bana yardım etmek için "
                "bir örnek verir misin?",
            ),
            ReplyIntent.concede_and_transfer: (
                "Tamam, beni ikna ettin, teşekkürler! Şimdi yeni bir durum: Selin aynı 8 metre "
                "derinlikte biri tatlı su gölünde, biri tuzlu denizde ölçüm yapıyor. Basınç için "
                "ne tahmin ediyorsun?",
                "Düşüncemi değiştirdim, sağ ol! Peki Selin göl yerine aynı derinlikte tuzlu "
                "denizde ölçse basınç sence nasıl değişir?",
            ),
            ReplyIntent.ask_full_density: (
                "Hmm, bir düşünelim. Tahminini ve nedenini tuzlu deniz için tek bir cümlede "
                "yazar mısın?",
                'Şöyle başlayabilirsin: "Tuzlu su … olduğu için denizdeki basınç …" Bu cümleyi '
                "sen tamamlar mısın?",
            ),
            ReplyIntent.restate_transfer: (
                "Evet, derinlik konusunda anlaştık! Şimdi yeni duruma bakalım: aynı 8 metre "
                "derinlikte biri tatlı su gölü, biri tuzlu deniz. Basınç için ne düşünüyorsun?",
                "Derinlikte haklısın, buna katılıyorum. Peki aynı derinlikte tatlı su yerine "
                "tuzlu su olsaydı basınç sence nasıl olurdu?",
            ),
            ReplyIntent.answer_request_transfer: (
                "Bunu ben de bilmiyorum, bu yeni bir durum! Tuzlu denizde 8 metredeki basınç "
                "için senin tahminin ne?",
                "Ben de merak ediyorum! Tatlı su yerine tuzlu su olsa basınç sence ne olur?",
            ),
            ReplyIntent.easy_hint_depth: (
                "Hmm, ben de takıldım. Bir şey fark ettim: Selin 8 metredeyken üstünde 8 metre "
                "su var, 2 metredeyken yalnız 2 metre. Bu fark basınç hakkında sana ne "
                "düşündürüyor?",
                "Bir ipucu buldum: havuzun derin ucuna daldıkça kulaklarımız daha çok zorlanır. "
                "Bunu Selin'in iki ölçümüne uygularsak sen ne düşünürsün?",
            ),
            ReplyIntent.easy_hint_density: (
                "Bir ipucu vereyim: tuz suda çözündüğü için bir bardak dolusu tuzlu su, aynı "
                "bardak dolusu tatlı sudan daha ağırdır. Bu fazladan ağırlık denizdeki ölçümde "
                "sence neyi değiştirir?",
                "Bir şey hatırladım: yumurta tatlı suda batar ama tuzlu suda yüzer, çünkü tuzlu "
                "su daha yoğundur. Bu fark denizdeki basıncı sence nasıl etkiler?",
            ),
            ReplyIntent.teach_depth: (
                "Galiba tahminim yanlışmış, araştırıp öğrendim: sıvının içindeki basınç suyun "
                "toplam miktarına değil, ne kadar derinde olduğuna bağlıymış. Buna göre Selin'in "
                "iki ölçümü için ne söylersin, neden?",
            ),
            ReplyIntent.teach_density: (
                "Sana öğrendiğim bir şeyi anlatayım: aynı derinlikte, yoğunluğu fazla olan sıvı "
                "daha çok basınç yapar. Tuzlu su da tatlı sudan daha yoğundur. Buna göre "
                "denizdeki ölçüm için ne söylersin, neden?",
            ),
            ReplyIntent.after_evaluation: (
                "Dalgıç görevi tamamlandı. Öğretmenin düşüncelerine birazdan göz atacak, ben de "
                "sabırsızlıkla bekliyorum!",
            ),
        }
    ),
    next_steps=MappingProxyType(
        {
            "independent": (
                " Sonraki adım: farklı bir bağlamda ipucusuz kısa bir doğrulama yapın (ör. "
                "genişliği farklı, su yüksekliği aynı iki tank); tahminini ve gerekçesini "
                "birlikte isteyin."
            ),
            "depth_support": (
                "derinlik karşılaştırmasını aynı sudaki iki farklı derinlikle (ör. havuzun sığ "
                "ve derin ucu) görsel olarak yeniden ele alın"
            ),
            "no_depth": (
                " Sonraki adım: aynı göldeki 2 m ve 8 m ölçümlerini karşılaştırırken neyin "
                "değiştiğini ipucu vermeden sorun."
            ),
        }
    ),
)

SCENARIOS: Mapping[str, ScenarioSpec] = MappingProxyType(
    {sid: spec for spec in (DERIN_DENIZ, DALGIC) for sid in (spec.scenario_id, *spec.other_ids)}
)


def get_scenario(scenario_id: str) -> ScenarioSpec:
    """Bilinmeyen kimlik KeyError: sessiz varsayılana düşülmez."""
    return SCENARIOS[scenario_id]
