"""S3 (yol haritası 29.11): yanlış ret kadar yanlış kabul de ölçülür.

Bilimsel olarak doğru açıklamanın farklı Türkçe ifadeleri kabul edilmeli (jüri kendi cümlesini
yazabilir). Yalnız anahtar kelime geçiren yanlış cevap, soru, belirsizlik, olumsuzlama ve
yanlış sıvı reddedilmeli. İlk ölçüm: doğru derinlik 14/20, doğru yoğunluk 9/10, yanlış kabul 0/18.
"""

from __future__ import annotations

import pytest
from app.simulation.state_machine import explains_density, explains_depth

DEPTH_CORRECT = [
    "Basınç derinliğe bağlı.",
    "Derinlik aynı olduğu için basınç aynı.",
    "İki tankta da su 5 metre olduğu için dipteki basınç eşit.",
    "Kabın genişliği önemli değil, önemli olan suyun yüksekliği.",
    "Basınç suyun yüksekliğine göre değişir, kabın şekline göre değil.",
    "Su yüksekliği aynıysa basınç da aynıdır.",
    "Dipteki basınç sadece derinliğe bağlıdır.",
    "İkisinde de basınç aynı çünkü derinlikleri aynı.",
    "Genişlik basıncı etkilemez, derinlik etkiler.",
    "Ne kadar derin olursa basınç o kadar artar, genişlik fark etmez.",
    "Suyun miktarı değil derinliği önemli.",
    "Aynı yükseklikte su olduğu için iki tankın dibinde de aynı basınç olur.",
    "basınç derinlikle artar",
    "Bence ikisi eşit çünkü su seviyeleri aynı.",
    "Kap şekli fark etmez, derinlik aynıysa basınç aynı.",
    "İki tankta da su aynı derinlikte, bu yüzden dipteki basınç aynıdır.",
    "Derinlik belirler, genişlik belirlemez.",
    "Yükseklik aynı ise dipteki basınç da aynı olur.",
    "Dar tank da geniş tank da aynı basıncı yapar çünkü su yüksekliği aynı.",
    "Basınç sıvının derinliğiyle ilgilidir.",
]
DEPTH_WRONG = [
    "Derinlik.",
    "Basınç derinliğe mi bağlı?",
    "Geniş tankta daha çok su var o yüzden basınç fazla.",
    "Derinlik aynı ama geniş tank daha çok bastırır.",
    "derinlik derinlik aynı aynı",
    "Derinlik önemli olabilir ama emin değilim.",
    "Basınç derinliğe bağlı değil.",
    "İkisi aynı.",
    "Bilmiyorum, derinlik olabilir mi?",
    "Geniş tankta basınç daha yüksek çünkü daha derin görünüyor.",
    # Yeni kuralları zorlayan yanlışlar
    "Genişlik aynı olduğu için basınç aynı.",
    "İkisi eşit çünkü genişlikleri aynı ama derinlik farklı.",
    "Geniş tank da dar tank da aynı çünkü derinlik önemli değil.",
    "Derinlik etkiler ama geniş tank daha çok bastırır.",
    "5 metre su var, geniş tankta basınç daha fazla.",
    "Derinlikle ilgili değil.",
    "Derinlik etkiler mi?",
    "Basınç derinlikle ilgili olabilir.",
    "Derinlik ve genişlik belirler.",
    "İkisi aynı çünkü aynı.",
    "Derinlik belirler genişlik de belirler.",
    "Yükseklikleri aynı.",
]
DENSITY_CORRECT = [
    "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
    "Tuzlu suda basınç daha fazla çünkü tuzlu su daha ağır.",
    "Tuzlu su tatlı sudan daha yoğun, bu yüzden basınç daha büyük.",
    "Yoğunluk arttıkça basınç artar.",
    "Tuzlu suyun dibinde basınç daha çok çünkü yoğunluğu daha fazla.",
    "Tuzlu su daha ağır olduğundan dipte daha çok basınç olur.",
    "Aynı derinlikte tuzlu suda basınç daha yüksek olur, çünkü yoğunluğu fazla.",
    "Tuzlu su tatlı sudan daha ağır, o yüzden basınç daha fazla.",
    "Basınç sıvının yoğunluğuna da bağlı, tuzlu su daha yoğun.",
    "tuzlu su daha yogun o yuzden basinc daha yuksek",
]
DENSITY_WRONG = [
    "Tuzlu su.",
    "Aynıdır herhalde.",
    "Tatlı su daha ağır olduğu için basınç daha fazla.",
    "Tuzlu suda basınç daha az.",
    "Tuzlu su daha yoğun mu?",
    "Yoğunluk önemli değil.",
    "Tuzlu su daha fazla, basınç daha yüksek.",
    "Belki tuzlu su daha yoğundur.",
    "Basınç yoğunluğuna bağlı, tatlı su daha yoğun.",
    "Tuzlu su daha yoğun ama basınç yoğunluğa bağlı değil.",
    "Basınç yoğunluğuna bağlı olabilir, tuzlu su daha yoğun.",
    "Basınç yoğunluğuna bağlı mı, tuzlu su daha yoğun mu?",
    "Yoğunluğuna bağlı.",
]


@pytest.mark.parametrize("text", DEPTH_CORRECT)
def test_correct_depth_paraphrase_is_accepted(text: str) -> None:
    assert explains_depth(text) is True


@pytest.mark.parametrize("text", DEPTH_WRONG)
def test_wrong_or_weak_depth_answer_is_rejected(text: str) -> None:
    assert explains_depth(text) is False


@pytest.mark.parametrize("text", DENSITY_CORRECT)
def test_correct_density_paraphrase_is_accepted(text: str) -> None:
    assert explains_density(text) is True


@pytest.mark.parametrize("text", DENSITY_WRONG)
def test_wrong_or_weak_density_answer_is_rejected(text: str) -> None:
    assert explains_density(text) is False


# ---- Gizem'in PR #10 incelemesi (gizemmct, 28.11) + "bilinen sınır" ---------------------
GIZEM_DEPTH_CORRECT = [
    "Ne kadar derine inersek o kadar çok basınç olur.",
    "Genişlik fark etmez, önemli olan derinlik.",
    "Aynı derinlikte oldukları için basınçları aynı.",
    "Bence çok su olması basıncı artırmaz, derinlik artırır.",
]
GIZEM_DENSITY_CORRECT = [
    "Yoğunluğu fazla olan sıvı daha çok basınç yapar.",
    "Tuzlu su daha ağır olduğundan daha çok bastırır.",
]
GIZEM_KEYWORD_PILES = ["tuzlu yoğun basınç fazla", "Tuzlu yoğun basınç fazla."]
CHOK_SU_TRAPS = [
    "Çok su olması basıncı artırır.",
    "Derinlik artırmaz, çok su artırır.",
    "Çok su olması basıncı artırmaz.",
    "Çok su basıncı artırmaz ama geniş tank daha çok bastırır.",
]


@pytest.mark.parametrize("text", GIZEM_DEPTH_CORRECT)
def test_gizem_natural_depth_answers_are_accepted(text: str) -> None:
    assert explains_depth(text) is True


@pytest.mark.parametrize("text", GIZEM_DENSITY_CORRECT)
def test_gizem_natural_density_answers_are_accepted(text: str) -> None:
    assert explains_density(text) is True


@pytest.mark.parametrize("text", GIZEM_KEYWORD_PILES)
def test_gizem_keyword_pile_is_rejected(text: str) -> None:
    assert explains_density(text) is False


@pytest.mark.parametrize("text", CHOK_SU_TRAPS)
def test_negating_lots_of_water_only_counts_with_a_depth_claim(text: str) -> None:
    assert explains_depth(text) is False


def test_unreasoned_salt_prediction_asks_why_instead_of_hinting() -> None:
    from app.ai.kiko_prompt import ReplyIntent
    from app.models import SimulationState
    from app.simulation.state_machine import next_turn

    turn = next_turn(SimulationState.density_transfer, "Tuzlu suda daha fazla olur.")
    assert turn.state is SimulationState.density_transfer
    assert turn.intent is ReplyIntent.ask_density_reason


# ---- denetci-11 (29.11): gerekçeli eşitlik ve kural+uygulama kısayolları -----------------
AUDIT_DEPTH_WRONG = [
    "Basınç eşit çünkü su miktarı aynı, derinlik de aynı.",
    "Basınç aynı çünkü ağırlıkları aynı, derinlikleri de aynı.",
    "Derinlik aynı olduğu için iki tankın genişliği de aynı.",
    "Yükseklikleri aynı çünkü ikisi de aynı seviyede.",
    "Yükseklik aynı olduğu için tanklar aynı.",
    "Derinlikleri aynı olduğu için hacimleri de aynı.",
    "Su seviyesi aynı olduğu için ağırlıkları da aynı.",
    "Seviyeleri aynı çünkü ikisine de aynı miktarda su koydum.",
    "Derinlik aynı olduğu için su miktarı da aynı, basınç eşit.",
]
AUDIT_DENSITY_WRONG = [
    "Yoğunluğu etkiler, tuzlu su daha ağır ama basınç eşit.",
    "Basınç yoğunluğa bağlı; tuzlu su daha yoğun, yani iki tankta basınç aynı.",
    "Yoğunluğu belirler, tuzlu su daha ağır, basınç değişmez.",
    "Basınç yoğunluğa bağlı, tuzlu su daha yoğun ama tatlı su tankında basınç fazla.",
    "Yoğunluğu önemli, tuzlu su daha yoğun, o yüzden tatlı suyun dibinde basınç fazla.",
    "Yoğunluğa bağlı, tuzlu su daha ağır, bu yüzden geniş tankta daha fazla.",
    "Tuzlu su daha ağır değil.",
    "Tuzlu suyun ağırlığı fark etmez, basınç aynı.",
]
AUDIT_DEPTH_CORRECT = [
    "Suyun ağırlığı değil derinliği önemli.",
    "Kuyuda daha fazla çünkü daha derin.",
]


@pytest.mark.parametrize("text", AUDIT_DEPTH_WRONG)
def test_reasoned_equality_about_volume_or_weight_is_rejected(text: str) -> None:
    assert explains_depth(text) is False


@pytest.mark.parametrize("text", AUDIT_DENSITY_WRONG)
def test_density_rule_with_wrong_conclusion_is_rejected(text: str) -> None:
    assert explains_density(text) is False


@pytest.mark.parametrize("text", AUDIT_DEPTH_CORRECT)
def test_weight_contrasted_with_depth_is_accepted(text: str) -> None:
    assert explains_depth(text) is True


# ---- denetci-12 (29.11): kısayol sırası doğal doğru cevapları kırmamalı --------------------
AUDIT12_DEPTH_CORRECT = [
    "Geniş tankta daha çok su var ama basınç aynı çünkü derinlik aynı.",
    "Kuyunun dibinde basınç daha fazla çünkü kuyu daha derin, havuz geniş ama sığ.",
    "Kuyuda basınç daha fazla çünkü daha derin, üstündeki suyun ağırlığı daha çok.",
    "Derinlik arttıkça üstteki suyun ağırlığı artar, o yüzden basınç artar.",
    # denetci-14: ödünlemeli düzeltme "… ama derinlik aynı olduğu için"
    "Geniş tankta daha çok su var ama derinlik aynı olduğu için basınç aynı.",
    "Genişlikleri farklı ama derinlikleri aynı olduğu için basınçları aynı.",
]
AUDIT12_DEPTH_WRONG = [
    "Ağırlık önemli, geniş tankın suyu daha ağır.",
    "Derinlik aynı ama suyun ağırlığı farklı olduğu için basınç farklı.",
    "Üstteki suyun ağırlığı önemli, geniş tankta daha fazla.",
    # denetci-13: "çünkü … derin" penceresi dışındaki yanılgı iddiası
    "Geniş tank daha çok bastırır çünkü daha derin.",
    "Basınç fazla çünkü su daha derin ve geniş.",
    # denetci-14: ödünleme yanlış iddiayı aklamaz
    "Geniş tank ama daha çok bastırır çünkü derin.",
    "Geniş tankta su çok ama yine de geniş tank daha çok bastırır çünkü derin.",
    "Genişlikleri farklı ama derinlik aynı olduğu için geniş tankta basınç fazla.",
    "Geniş tankta su çok ama derinlik aynı olduğu için hacimleri de aynı.",
]
AUDIT12_DENSITY_CORRECT = [
    "Tatlı suyla karşılaştırınca tuzlu suda basınç daha fazla çünkü daha yoğun.",
    "Tatlı su yerine tuzlu su olsa basınç daha fazla olur çünkü daha yoğun.",
    "Tuzlu suda basınç daha fazla çünkü tatlı su daha hafif.",
]
AUDIT12_DENSITY_WRONG = [
    "Tatlı su daha hafif.",
    "Tatlı su daha hafif ama tatlı suda basınç daha fazla.",
    "Tatlı su daha hafif, basınç aynı.",
    "Tatlı su yerine tuzlu su olsa basınç aynı olur.",
    "Tatlı suyla karşılaştırınca tuzlu suda basınç daha az.",
    # denetci-13: tatlı su özne iken "daha hafif" tuzlu suya bağlanamaz
    "Tatlı su daha hafif olduğu için daha çok bastırır.",
    "Tatlı su daha hafif ve daha çok basınç yapar.",
    "Tatlı su daha hafif, basınç daha fazla.",
    "Tatlı su daha hafif olduğu için yukarı çıkar, dipte basınç daha fazla olur.",
    "Tuzlu su yerine tatlı su olsa basınç daha fazla olur çünkü daha yoğun.",
    # denetci-14: tuzlu su yalnız karşılaştırmada geçiyor, özne yine tatlı su
    "Tatlı su daha hafif olduğu için tuzlu sudan daha çok bastırır.",
    "Tatlı su daha hafif, tuzlu suya göre daha fazla basınç yapar.",
    "Tuzlu su da var ama tatlı su daha hafif olduğu için daha çok bastırır.",
]


@pytest.mark.parametrize("text", AUDIT12_DEPTH_CORRECT)
def test_depth_reason_with_volume_or_weight_context_is_accepted(text: str) -> None:
    assert explains_depth(text) is True


@pytest.mark.parametrize("text", AUDIT12_DEPTH_WRONG)
def test_weight_as_the_reason_is_rejected(text: str) -> None:
    assert explains_depth(text) is False


@pytest.mark.parametrize("text", AUDIT12_DENSITY_CORRECT)
def test_fresh_water_as_the_yardstick_is_accepted(text: str) -> None:
    assert explains_density(text) is True


@pytest.mark.parametrize("text", AUDIT12_DENSITY_WRONG)
def test_fresh_water_yardstick_with_wrong_conclusion_is_rejected(text: str) -> None:
    assert explains_density(text) is False


# ---- Gizem, PR #11 (29.11) -------------------------------------------------------------
GIZEM11_DEPTH_CORRECT = [
    "Aslında derinlik önemli, ikisinde aynı",
    "Derinlik önemli, ikisinde de aynı.",
    "Yükseklik belirler, ikisi de eşit.",
]
GIZEM11_DEPTH_WRONG = [
    "Derinlik önemli olabilir, ikisinde aynı.",
    "Derinlik önemli değil, ikisinde aynı.",
    "Derinlik önemli, ikisinde aynı miktar su var.",
    "Derinlik önemli, ikisinde farklı.",
    "Genişlik önemli, ikisinde aynı.",
    "Derinlik önemli mi, ikisinde aynı mı?",
    # denetci-16 / K-017: verilen bilgiyi tekrarlamak sonuç değildir
    "Derinlik önemli, ikisinin de yüksekliği aynı.",
    "Yükseklik önemli, ikisi de aynı.",
]
GIZEM11_DENSITY_CORRECT = [
    "Yoğunluk basıncı değiştirir, tuzlu suda daha fazla.",
    "Sıvının yoğunluğu da basıncı değiştirir, tuzlu suyun dibinde daha yüksek.",
]
GIZEM11_DENSITY_WRONG = [
    # Bilinçli: kural doğru ama transfer sorusunu (hangi tankta?) cevaplamıyor.
    "Sıvının yoğunluğu da basıncı değiştirir",
    "Yoğunluk basıncı değiştirmez, tuzlu suda daha fazla.",
    "Yoğunluk basıncı değiştirir, tatlı suda daha fazla.",
    "Yoğunluk basıncı değiştirir, tuzlu suda daha az.",
    "Yoğunluk basıncı değiştirir, tuzlu suda basınç aynı.",
    "Yoğunluk basıncı değiştirir, tuzlu su daha fazla.",
    # denetci-16: "tuzlu suda daha fazla" basınçla ilgisiz bir şeye bağlanıyor
    "Yoğunluk önemli, tuzlu suda daha çok tuz var.",
    "Yoğunluk önemli, tuzlu suda daha fazla yüzeriz.",
    "Yoğunluk önemli, tuzlu suda daha fazla su var.",
    "Yoğunluk önemli, tuzlu suda daha büyük kaldırma kuvveti olur.",
    "Yoğunluk önemli, tuzlu suyun dibinde daha fazla tuz birikir.",
]


@pytest.mark.parametrize("text", GIZEM11_DEPTH_CORRECT)
def test_depth_rule_with_equal_conclusion_is_accepted(text: str) -> None:
    assert explains_depth(text) is True


@pytest.mark.parametrize("text", GIZEM11_DEPTH_WRONG)
def test_depth_rule_with_hedge_negation_or_wrong_term_is_rejected(text: str) -> None:
    assert explains_depth(text) is False


@pytest.mark.parametrize("text", GIZEM11_DENSITY_CORRECT)
def test_density_rule_applied_to_salt_water_is_accepted(text: str) -> None:
    assert explains_density(text) is True


@pytest.mark.parametrize("text", GIZEM11_DENSITY_WRONG)
def test_density_rule_without_salt_conclusion_is_rejected(text: str) -> None:
    assert explains_density(text) is False
