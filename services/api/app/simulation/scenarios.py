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
from app.simulation.concepts import Concept, concept

# Kiko denetiminin hangi cevabı "sızıntı" sayacağı (kiko_guard): Derin Deniz'de "basınç aynı",
# dalgıçta "derinde basınç fazla" hedef cevaptır.
GuardProfile = Literal["tank", "diver", "concepts"]
StageRole = Literal["explains", "partial", "predicts", "mentions", "restates"]


@dataclass(frozen=True)
class StageSpec:
    """Bir aşamanın kavram denetleyicileri (adla, `concepts.CONCEPTS`) ve öğretmen dili.

    Kontrat iki aşama adı taşır (`depth_probe`, `density_transfer`); her senaryo bu iki yuvaya
    kendi kavramını koyar. Roller: `explains` aşamayı geçirir; `partial` (1. aşama) yönlendirici
    soru; `predicts` (2. aşama) gerekçesiz doğru yön → "neden?"; `mentions` (2. aşama) kavram var
    ama tam açıklama yok → "tek cümle yaz"; `restates` (2. aşama) 1. aşamayı tekrar → aynı soru.
    `blockers` doğruysa açıklama ve gerekçesiz tahmin sayılmaz.
    """

    explains: str
    # Öğretmen metninde aşamanın adı ve ekli biçimleri (Türkçe ek üretmek yerine elle yazılır).
    title: str  # "Derinlik"
    with_phrase: str = ""  # 1. aşama: "derinlikle" (yanılgıyı … düzeltti)
    at_phrase: str = ""  # 1. aşama: "Derinlikte" (… 1 yönlendirici soru soruldu)
    for_phrase: str = ""  # 1. aşama: "derinlik için" (… N yönlendirici sorudan)
    question_phrase: str = ""  # 2. aşama: "yoğunluk sorusunu"
    hint_phrase: str = ""  # 2. aşama: "yoğunluk ipucu sorusundan"
    partial: str = "never"
    predicts: str = "never"
    mentions: str = "never"
    restates: str = "never"
    blockers: tuple[str, ...] = ()
    # Kiko denetimi ("concepts" profili): aşamanın kuralını ya da sonucunu söyleyen cümle
    # (`leak`) ve kural anlatımında bile söylenmeyecek sonuç (`conclusion`).
    leak: str = "never"
    conclusion: str = "never"

    def __post_init__(self) -> None:
        for name in (
            self.explains,
            self.partial,
            self.predicts,
            self.mentions,
            self.restates,
            self.leak,
            self.conclusion,
        ):
            concept(name)  # bilinmeyen ad yüklemede hata verir
        for name in self.blockers:
            concept(name)

    def holds(self, role: StageRole, text: str) -> bool:
        return concept(getattr(self, role))(text)


@dataclass(frozen=True)
class ScenarioSpec:
    scenario_id: str
    title: str
    topic: Topic
    target_misconception: str  # KNOWN_MISCONCEPTIONS içinden
    setting: str  # Kiko'nun sistem talimatındaki senaryo cümlesi
    first: StageSpec  # kontratta `depth_probe`
    second: StageSpec  # kontratta `density_transfer`
    misconception: str  # öğrencinin yanılgıyı savunduğunu tanıyan denetleyici (öğretmen olgusu)
    guard_profile: GuardProfile = "tank"
    # Bağımsız çözümde "gaz basıncına hazır" önerisi (TeacherFlag.ready_for_gaz_basinci) yalnız
    # sıvı basıncı görevinde anlamlıdır; diğer konularda öğretmen incelemesi önerilir.
    suggests_gas_next: bool = False
    # "concepts" profilinde niyetin konusu (regex, küçük harf): yoksa cevap hedeften sapmıştır.
    required_topics: Mapping[ReplyIntent, str] = field(default_factory=lambda: MappingProxyType({}))
    goals: Mapping[ReplyIntent, str] = field(default_factory=lambda: MappingProxyType({}))
    replies: Mapping[ReplyIntent, tuple[str, ...]] = field(
        default_factory=lambda: MappingProxyType({})
    )
    next_steps: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))
    # 2. aşamada sıvı/yer eşanlamlıları (küçük harfli ham metinde, ekleriyle).
    liquid_aliases: tuple[tuple[str, str], ...] = ()
    other_ids: frozenset[str] = frozenset()  # aynı tanımı kullanan kimlikler (destekli sürüm)

    def __post_init__(self) -> None:
        concept(self.misconception)
        missing = [
            name
            for stage, names in (
                (self.first, ("with_phrase", "at_phrase", "for_phrase")),
                (self.second, ("question_phrase", "hint_phrase")),
            )
            for name in names
            if not getattr(stage, name)
        ]
        if missing:
            raise ValueError(f"{self.scenario_id}: aşama ifadeleri eksik: {missing}")

    def concept(self, name: str) -> Concept:
        return concept(name)

    def holds(self, name: Literal["misconception"], text: str) -> bool:
        return concept(getattr(self, name))(text)

    def normalize_liquids(self, text: str) -> str:
        out = text
        for pattern, repl in self.liquid_aliases:
            out = re.sub(pattern, repl, out, flags=re.IGNORECASE)
        return out


# Sıvı basıncı aşamaları. Derinlik ilişkisi aşamanın kavramıdır: aynı derinlikteki iki kap
# (`depth_equal`) ya da aynı suda iki derinlik (`depth_increase`).
def _depth_stage(explains: str) -> StageSpec:
    return StageSpec(
        explains=explains,
        partial="depth_partial",
        title="Derinlik",
        with_phrase="derinlikle",
        at_phrase="Derinlikte",
        for_phrase="derinlik için",
    )


def _density_stage(restates: str, blockers: tuple[str, ...] = ()) -> StageSpec:
    return StageSpec(
        explains="density_salt",
        predicts="density_salt_direction",
        mentions="density_mentioned",
        restates=restates,
        blockers=blockers,
        title="Yoğunluk",
        question_phrase="yoğunluk sorusunu",
        hint_phrase="yoğunluk ipucu sorusundan",
    )


_TANK_DEPTH = _depth_stage("depth_equal")
_DIVER_DEPTH = _depth_stage("depth_increase")
_SALT_DENSITY = _density_stage("depth_equal_restated")
_DIVER_DENSITY = _density_stage("depth_increase_restated", blockers=("lake_size_reason",))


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
    first=_TANK_DEPTH,
    second=_SALT_DENSITY,
    misconception="tank_shape_misconception",
    suggests_gas_next=True,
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
    first=_DIVER_DEPTH,
    second=_DIVER_DENSITY,
    misconception="equal_pressure_misconception",
    suggests_gas_next=True,
    guard_profile="diver",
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

# --- Katı basıncı: Bataklık Geçidi (SEMRA-AI-09) -----------------------------------------------
# Yanılgı: basınç yalnız ağırlığa bağlıdır. 1. aşama: aynı ağırlıkta botlu Ada, kar ayakkabılı
# Efe. 2. aşama (aktarım): aynı kuvvetle çakılan sivri ve küt çivi.
_Q_NAIL = "aynı kuvvetle çakılan sivri ve küt iki çividen hangisi tahtaya daha kolay girer sence?"
BATAKLIK = ScenarioSpec(
    scenario_id="bataklik_kar_ayakkabisi_01",
    title="Bataklık Geçidi: Bot mu, kar ayakkabısı mı?",
    topic=Topic.kati_basinci,
    target_misconception="kati_basinci_sadece_agirliga_baglidir",
    setting=(
        "Bataklık Geçidi'nde aynı ağırlıktaki iki kâşif yürüyor: Ada normal botlarla, Efe geniş "
        "tabanlı kar ayakkabılarıyla. Çamura ne kadar batacaklarına bakıyoruz."
    ),
    first=StageSpec(
        explains="area",
        partial="area_partial",
        leak="area_leak",
        conclusion="area_conclusion",
        title="Yüzey alanı",
        with_phrase="yüzey alanıyla",
        at_phrase="Yüzey alanı aşamasında",
        for_phrase="yüzey alanı için",
    ),
    second=StageSpec(
        explains="nail",
        predicts="nail_direction",
        mentions="area_mentioned",
        restates="area_restated",
        leak="nail_leak",
        conclusion="nail_conclusion",
        title="Sivri uç",
        question_phrase="çivi sorusunu",
        hint_phrase="çivi ipucu sorusundan",
    ),
    misconception="weight_only_misconception",
    guard_profile="concepts",
    required_topics=MappingProxyType(
        {
            ReplyIntent.concede_and_transfer: r"çivi",
            ReplyIntent.hint_density: r"çivi|sivri|küt|uç|kalem|iğne",
            ReplyIntent.ask_density_reason: r"çivi|sivri|küt|neden|niçin|sebep",
            ReplyIntent.ask_full_density: r"sivri|çivi",
            ReplyIntent.restate_transfer: r"çivi",
        }
    ),
    goals=MappingProxyType(
        {
            ReplyIntent.defend_misconception: (
                "Hâlâ 'ağırlıkları aynı olduğu için ikisi de çamura aynı basıncı yapar ve aynı "
                "derinliğe batar' diye tahmin ediyorsun ve henüz ikna olmadın. Bu fikri söylerken "
                "'bence' ya da 'tahminim' de; kesin bilgi gibi söyleme. İkna olduğunu söyleme, "
                "öğrenciyi övme. Kendi fikrini bir cümleyle savun, sonra öğrenciye yalnız tek bir "
                "şey sor: neden öyle düşündüğünü. Örnek biçim (aynısını yazma): 'Bence ağırlıkları "
                "aynı olduğu için ikisi de aynı batar. Sen neden farklı düşünüyorsun?'"
            ),
            ReplyIntent.probe_depth: (
                "Öğrencinin söyledikleri seni biraz düşündürdü ama hâlâ emin değilsin; ikna "
                "olduğunu söyleme, öğrenciyi övme, onun fikrini kendi cümlenle tekrar etme. "
                "Öğrenciye yalnız tek bir soru sor: karda ince topuklu bir ayakkabı ile kalın "
                "tabanlı bir bottan hangisiyle daha çok batılır?"
            ),
            ReplyIntent.concede_and_transfer: (
                "Fikrini değiştiren sensin: öğrenci seni ikna etti. Sadece “Teşekkür ederim!” "
                "de. Kuralı tekrar etme. Sonra yalnız şu soruyu öğrenciye 'sen' diye hitap "
                f"ederek sor: 'Peki {_Q_NAIL}'"
            ),
            ReplyIntent.hint_density: (
                "Öğrenci çivi sorusunu henüz çözemedi. Cevabı verme, öğrenciyi 'doğru' diye "
                "onaylama ve önceki mesajlarını tekrarlama. Yalnız tek bir kısa ipucu sorusu sor: "
                "çivinin tahtaya değen ucu sivri çivide mi, küt çivide mi daha küçük?"
            ),
        }
    ),
    replies=MappingProxyType(
        {
            ReplyIntent.opening_misconception: (
                "Merhaba, ben Kiko! Bataklık Geçidi'nde Ada normal botlarla, Efe geniş tabanlı "
                "kar ayakkabılarıyla yürüyor; ikisi aynı ağırlıkta. Benim bir tahminim var ama "
                "emin değilim. Bence ikisi çamura aynı basıncı yapar ve aynı derinliğe batar, "
                "çünkü ağırlıkları aynı. Sen ne düşünüyorsun?",
            ),
            ReplyIntent.defend_misconception: (
                "Hmm, bence ağırlıkları aynı olduğu için çamura aynı basıncı yaparlar. Sence "
                "neden farklı olsun?",
                "İlginç bir fikir! Bunu bana kumda ya da karda yürümek gibi bir örnekle anlatır "
                "mısın?",
                "Bunu test etmek için aklına gelen basit bir deney var mı?",
            ),
            ReplyIntent.probe_depth: (
                "Dikkatimi çeken bir şey söyledin. Karda ince topuklu bir ayakkabıyla ve kalın "
                "tabanlı bir botla yürüdüğünü düşün. Hangisinde daha çok batarsın sence?",
                "Biraz kafam karıştı! Ada ile Efe'yi düşünürken bana yardım etmek için bir örnek "
                "verir misin?",
            ),
            ReplyIntent.concede_and_transfer: (
                "Tamam, beni ikna ettin, teşekkürler! Şimdi yeni bir durum: kamp için tahtaya "
                f"çivi çakıyoruz. Peki {_Q_NAIL}",
                f"Düşüncemi değiştirdim, sağ ol! Peki {_Q_NAIL}",
            ),
            ReplyIntent.hint_density: (
                "Güzel düşünüyorsun. Çivinin tahtaya değen ucunu düşün: bu uç sivri çivide mi, "
                "küt çivide mi daha küçük?",
                "Elini bir kalemin sivri ucuna ve düz arka ucuna aynı kuvvetle bastırdığını "
                "düşün. Hangisi elini daha çok acıtır sence?",
            ),
            ReplyIntent.ask_density_reason: (
                "Bu ilginç bir tahmin! Sence iki çivinin tahtaya farklı girmesinin sebebi ne "
                "olabilir?",
                "Tahminini merak ettim. Sivri çiviyi küt çividen farklı kılan şey sence ne?",
            ),
            ReplyIntent.ask_full_density: (
                "Hmm, bir düşünelim. Tahminini ve nedenini sivri çivi için tek bir cümlede yazar "
                "mısın?",
                'Şöyle başlayabilirsin: "Sivri çivinin ucu … olduğu için …" Bu cümleyi sen '
                "tamamlar mısın?",
            ),
            ReplyIntent.restate_transfer: (
                f"Evet, kar ayakkabısı konusunda anlaştık! Şimdi yeni duruma bakalım: {_Q_NAIL}",
                f"Ayakkabılarda haklısın, buna katılıyorum. Peki {_Q_NAIL}",
            ),
            ReplyIntent.answer_request_transfer: (
                "Bunu ben de bilmiyorum, bu yeni bir durum! Sivri ve küt çivi için senin "
                "tahminin ne?",
                "Ben de merak ediyorum! Aynı kuvvetle çakınca çivinin ucu sence neyi değiştirir?",
            ),
            ReplyIntent.easy_hint_depth: (
                "Hmm, ben de takıldım. Bir şey fark ettim: Efe'nin kar ayakkabısı çamura "
                "Ada'nın botundan çok daha geniş bir yerden değiyor. Bu fark batma hakkında sana "
                "ne düşündürüyor?",
                "Bir ipucu buldum: kayak yapanlar karda neredeyse hiç batmaz, ama aynı kişi botla "
                "yürürken diz boyu batabilir. Bunu Ada ile Efe'ye uygularsak sen ne düşünürsün?",
            ),
            ReplyIntent.easy_hint_density: (
                "Bir ipucu vereyim: iğne kumaşa kolayca girer, ama aynı kuvvetle bastırılan bir "
                "düğme girmez. Bu fark çiviler için sence neyi değiştirir?",
                "Bir şey hatırladım: bıçağın keskin tarafı ekmeği kolayca keser, kör tarafı "
                "kesmez. Bu fark çivilerin ucu için sence ne anlatıyor?",
            ),
            ReplyIntent.teach_depth: (
                "Galiba tahminim yanlışmış, araştırıp öğrendim: aynı ağırlık daha geniş bir "
                "yüzeye yayılınca çamura yapılan basınç azalırmış. Buna göre Ada ile Efe için ne "
                "söylersin, neden?",
            ),
            ReplyIntent.teach_density: (
                "Sana öğrendiğim bir şeyi anlatayım: aynı kuvvet daha küçük bir yüzeye "
                "uygulanınca basınç artar. Buna göre sivri ve küt çivi için ne söylersin, neden?",
            ),
            ReplyIntent.after_evaluation: (
                "Bataklık görevi tamamlandı. Öğretmenin düşüncelerine birazdan göz atacak, ben de "
                "sabırsızlıkla bekliyorum!",
            ),
        }
    ),
    next_steps=MappingProxyType(
        {
            "independent": (
                " Sonraki adım: farklı bir bağlamda ipucusuz kısa bir doğrulama yapın (ör. sırt "
                "çantasının ince ve geniş askısı); tahminini ve gerekçesini birlikte isteyin."
            ),
            "depth_support": (
                "yüzey alanı karşılaştırmasını aynı ağırlıkta, tabanı farklı iki cisimle (ör. kum "
                "üstünde dik ve yatık tuğla) görsel olarak yeniden ele alın"
            ),
            "density_support": (
                "küçük uç ve basınç ilişkisini aynı kuvvetle bastırılan sivri ve küt kalemle "
                "görsel bir örnekte yeniden ele alın"
            ),
            "no_depth": (
                " Sonraki adım: aynı ağırlıktaki iki kâşifin çamura batmasını karşılaştırırken "
                "neyin farklı olduğunu ipucu vermeden sorun."
            ),
            "no_density": (
                " Sonraki adım: aynı kuvvetle çakılan sivri ve küt çivi için tahminini ve "
                "gerekçesini ipucu vermeden isteyin."
            ),
        }
    ),
)

# --- Gaz basıncı: Zirve Kampı (SEMRA-AI-09) -------------------------------------------------------
# Yanılgı: gaz basıncı yalnız yukarı etki eder. 1. aşama: şişen balon. 2. aşama (aktarım): dağın
# eteğinde kapatılan cips paketi zirvede şişkin (açık hava basıncı yükseldikçe azalır).
_Q_BAG = "dağın eteğinde ağzını kapattığımız cips paketi zirvede şişkin görünüyor. Sence neden?"
ZIRVE = ScenarioSpec(
    scenario_id="zirve_balon_01",
    title="Zirve Kampı: Balon nasıl şişer?",
    topic=Topic.gaz_basinci,
    target_misconception="gaz_basinci_sadece_yukari_etki_eder",
    setting=(
        "Zirve Kampı'nda bir balonu şişiriyoruz; balon şiştikçe biçimini izliyoruz. Kamp "
        "dağın zirvesinde."
    ),
    first=StageSpec(
        explains="all_directions",
        partial="directions_partial",
        leak="directions_leak",
        title="Yön",
        with_phrase="havanın her yöne ittiğini söyleyerek",
        at_phrase="Yön aşamasında",
        for_phrase="yön için",
    ),
    second=StageSpec(
        explains="summit",
        predicts="summit_altitude_only",
        mentions="air_pressure_mentioned",
        restates="directions_restated",
        leak="summit_leak",
        title="Açık hava basıncı",
        question_phrase="zirve sorusunu",
        hint_phrase="zirve ipucu sorusundan",
    ),
    misconception="upward_misconception",
    guard_profile="concepts",
    required_topics=MappingProxyType(
        {
            ReplyIntent.concede_and_transfer: r"paket|zirve",
            ReplyIntent.hint_density: r"paket|zirve|dağ|hava|kulak",
            ReplyIntent.ask_density_reason: r"zirve|paket|yüksek|hava|neden|sebep",
            ReplyIntent.ask_full_density: r"zirve|paket",
            ReplyIntent.restate_transfer: r"paket",
        }
    ),
    goals=MappingProxyType(
        {
            ReplyIntent.defend_misconception: (
                "Hâlâ 'içerideki hava yalnız yukarı iter, balon sadece yukarı doğru uzar' diye "
                "tahmin ediyorsun ve henüz ikna olmadın. Bu fikri söylerken 'bence' ya da "
                "'tahminim' de; kesin bilgi gibi söyleme. İkna olduğunu söyleme, öğrenciyi övme. "
                "Kendi fikrini bir cümleyle savun, sonra öğrenciye yalnız tek bir şey sor: neden "
                "öyle düşündüğünü. Örnek biçim (aynısını yazma): 'Bence hava yukarı gitmek ister, "
                "o yüzden balon yukarı uzar. Sen neden farklı düşünüyorsun?'"
            ),
            ReplyIntent.probe_depth: (
                "Öğrencinin söyledikleri seni biraz düşündürdü ama hâlâ emin değilsin; ikna "
                "olduğunu söyleme, öğrenciyi övme, onun fikrini kendi cümlenle tekrar etme. "
                "Öğrenciye yalnız tek bir soru sor: şişen bir balonu yandan izlesek hangi "
                "yönlerde büyüdüğünü görürüz?"
            ),
            ReplyIntent.concede_and_transfer: (
                "Fikrini değiştiren sensin: öğrenci seni ikna etti. Sadece “Teşekkür ederim!” "
                "de. Kuralı tekrar etme. Sonra yalnız şu durumu anlat ve öğrenciye 'sen' diye "
                f"hitap ederek sor: 'Şimdi {_Q_BAG}'"
            ),
            ReplyIntent.hint_density: (
                "Öğrenci paket sorusunu henüz çözemedi. Cevabı verme, öğrenciyi 'doğru' diye "
                "onaylama ve önceki mesajlarını tekrarlama. Yalnız tek bir kısa ipucu sorusu sor: "
                "zirvede paketin dışındaki havada ne değişmiş olabilir?"
            ),
        }
    ),
    replies=MappingProxyType(
        {
            ReplyIntent.opening_misconception: (
                "Merhaba, ben Kiko! Zirve Kampı'nda bir balonu şişiriyoruz. Benim bir tahminim "
                "var ama emin değilim. Bence içerideki hava yalnız yukarı doğru iter, bu yüzden "
                "balon sadece yukarı doğru uzar. Sen ne düşünüyorsun?",
            ),
            ReplyIntent.defend_misconception: (
                "Hmm, bence hava hafif olduğu için hep yukarı gitmek ister. Sence neden başka "
                "yönlere de gitsin?",
                "İlginç bir fikir! Bunu bana bir top ya da sabun köpüğü gibi bir örnekle anlatır "
                "mısın?",
                "Bunu test etmek için aklına gelen basit bir deney var mı?",
            ),
            ReplyIntent.probe_depth: (
                "Dikkatimi çeken bir şey söyledin. Şişen bir balonu yandan izlesek, hangi "
                "yönlerde büyüdüğünü görürüz sence?",
                "Biraz kafam karıştı! Balonu düşünürken bana yardım etmek için bir örnek verir "
                "misin?",
            ),
            ReplyIntent.concede_and_transfer: (
                f"Tamam, beni ikna ettin, teşekkürler! Şimdi yeni bir durum: {_Q_BAG}",
                "Düşüncemi değiştirdim, sağ ol! Peki dağın eteğinde kapattığımız cips paketi "
                "zirveye çıkınca neden şişmiş olabilir?",
            ),
            ReplyIntent.hint_density: (
                "Güzel düşünüyorsun. Paketin içindeki hava dışarı, dışarıdaki hava da paketi "
                "içeri doğru iter. Zirvede dışarıdaki havada ne değişmiş olabilir sence?",
                "Dağa tırmanınca kulaklarımız neden tıkanır, hiç düşündün mü?",
            ),
            ReplyIntent.ask_density_reason: (
                "Bu ilginç bir tahmin! Sence yükseğe çıkınca paketin çevresinde ne değişiyor "
                "olabilir?",
                "Tahminini merak ettim. Zirvedeki havayı dağın eteğindeki havadan farklı kılan "
                "şey sence ne?",
            ),
            ReplyIntent.ask_full_density: (
                "Hmm, bir düşünelim. Tahminini ve nedenini zirvedeki paket için tek bir cümlede "
                "yazar mısın?",
                'Şöyle başlayabilirsin: "Zirvede açık hava basıncı … olduğu için paket …" Bu '
                "cümleyi sen tamamlar mısın?",
            ),
            ReplyIntent.restate_transfer: (
                "Evet, balon konusunda anlaştık! Şimdi yeni duruma bakalım: dağın eteğinde "
                "kapattığımız cips paketi zirvede neden şişmiş olabilir?",
                "Balonda haklısın, buna katılıyorum. Peki kapalı cips paketi zirveye çıkınca "
                "neden şişiyor sence?",
            ),
            ReplyIntent.answer_request_transfer: (
                "Bunu ben de bilmiyorum, bu yeni bir durum! Zirvedeki paket için senin tahminin "
                "ne?",
                "Ben de merak ediyorum! Paket zirvede neden şişti sence?",
            ),
            ReplyIntent.easy_hint_depth: (
                "Hmm, ben de takıldım. Bir şey fark ettim: şişen balonun lastiği yalnız tepesinden "
                "değil, her yerinden geriliyor. Bu, içerideki hava hakkında sana ne düşündürüyor?",
                "Bir ipucu buldum: bisiklet lastiğini şişirince lastik yalnız üstten değil, "
                "yanlardan ve alttan da sertleşir. Bunu balona uygularsak sen ne düşünürsün?",
            ),
            ReplyIntent.easy_hint_density: (
                "Bir ipucu vereyim: havanın da ağırlığı vardır ve zirvede üstümüzdeki hava "
                "katmanı daha incedir. Bu fark paketin dışındaki itmeyi sence nasıl etkiler?",
                "Bir şey hatırladım: dağa tırmanırken kulaklarımız tıkanır, çünkü dışarıdaki hava "
                "değişir. Bu durum paket için sence ne anlatıyor?",
            ),
            ReplyIntent.teach_depth: (
                "Galiba tahminim yanlışmış, araştırıp öğrendim: kapalı bir kaptaki gaz, kabın "
                "bütün yüzeylerine basınç uygularmış. Buna göre balonun biçimi için ne "
                "söylersin, neden?",
            ),
            ReplyIntent.teach_density: (
                "Sana öğrendiğim bir şeyi anlatayım: yükseğe çıktıkça üstümüzdeki hava azalır, bu "
                "yüzden açık hava basıncı düşer. Buna göre zirvedeki paket için ne söylersin, "
                "neden?",
            ),
            ReplyIntent.after_evaluation: (
                "Zirve görevi tamamlandı. Öğretmenin düşüncelerine birazdan göz atacak, ben de "
                "sabırsızlıkla bekliyorum!",
            ),
        }
    ),
    next_steps=MappingProxyType(
        {
            "independent": (
                " Sonraki adım: farklı bir bağlamda ipucusuz kısa bir doğrulama yapın (ör. "
                "şişirilmiş bir topun her yerinin aynı sertlikte olması); tahminini ve "
                "gerekçesini birlikte isteyin."
            ),
            "depth_support": (
                "gazın her yöne bastırdığını balon ya da şişirilmiş bir eldivenle görsel olarak "
                "yeniden ele alın"
            ),
            "density_support": (
                "yükseklik ile açık hava basıncı ilişkisini kulak tıkanması ya da kapalı şişe "
                "örneğiyle yeniden ele alın"
            ),
            "no_depth": (
                " Sonraki adım: şişen balonun biçimini birlikte gözlemleyip havanın hangi "
                "yönlere ittiğini ipucu vermeden sorun."
            ),
            "no_density": (
                " Sonraki adım: zirvede şişen kapalı paket için tahminini ve gerekçesini ipucu "
                "vermeden isteyin."
            ),
        }
    ),
)

SCENARIOS: Mapping[str, ScenarioSpec] = MappingProxyType(
    {
        sid: spec
        for spec in (DERIN_DENIZ, DALGIC, BATAKLIK, ZIRVE)
        for sid in (spec.scenario_id, *spec.other_ids)
    }
)


def get_scenario(scenario_id: str) -> ScenarioSpec:
    """Bilinmeyen kimlik KeyError: sessiz varsayılana düşülmez."""
    return SCENARIOS[scenario_id]
