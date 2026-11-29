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


# ---- AI-08, karar A (K-019 eki): "neden?" sonrası gerekçe sohbeti kapatmaz -------------------
# Kurallar yanlış gerekçeyi ("Çünkü tatlı su tuzlu sudan daha yoğun.") doğrudan güvenle
# ayıramadı (denetci-18..22). Gerekçe ne olursa olsun Kiko ipucu verir; öğrenci tam cümleyi
# yazınca görev biter ve kanıt destekli sayılır. Doğru/yanlış listeleri ileride (senaryoya bağlı
# kapı ya da model sınıflandırması) yeniden kullanılmak üzere duruyor.
WHY_FOLLOW_UPS_SOUND = [
    "Çünkü daha yoğun.",
    "Çünkü tuzlu su daha yoğun.",
    "Daha ağır olduğu için.",
    "Tuzlu su daha ağır.",
    "Yoğunluğu daha fazla.",
    # denetci-19: beyaz liste doğal doğru gerekçeleri kırmamalı
    "Çünkü tuzlu su tatlı sudan daha yoğun.",
    "Çünkü içindeki tuz onu daha yoğun yapıyor.",
    "Çünkü deniz suyu daha ağır.",
    "Çünkü tuz miktarı yoğunluğu artırır.",
]
WHY_FOLLOW_UPS_FLAWED = [
    "Öyle işte.",
    "Bilmiyorum.",
    "Çünkü tatlı su daha yoğun.",
    "Yoğunluk önemli değil.",
    "Daha yoğun mu?",
    "Çünkü daha az yoğun.",
    # denetci-18: yanılgılı ya da yanlış özneli gerekçe
    "Çünkü yoğunluk aynı.",
    "Çünkü geniş tank daha ağır.",
    "Çünkü daha çok su var, ağır.",
    "Çünkü havası daha ağır.",
    "Çünkü yoğun değil.",
    "Çünkü kabı daha ağır.",
    # denetci-19: ters yön ve başka özne
    "Çünkü yoğunluğu düşük.",
    "Çünkü yoğunluğu küçük.",
    "Çünkü ağırlığı düşük.",
    "Yoğunluk düşük olduğu için.",
    "Yoğun olmadığı için.",
    "Çünkü yoğunluk önemsiz.",
    "Çünkü yağ daha yoğun.",
    "Çünkü taş daha ağır.",
    "Çünkü buz daha yoğun.",
    "Çünkü süt daha yoğun.",
    "Çünkü dalgıç daha ağır.",
    "Çünkü ben daha ağırım.",
]
# Öznesiz tahmin ("Dibinde…") de "neden?" alır; gerekçe aynı kurallarla okunur (denetci-18 ORTA).
PREDICTIONS = ["Tuzlu suda daha fazla olur.", "Dibinde basınç daha fazla olur."]
_TO_TRANSFER = ["Başlayalım!", "Derinlik aynı olduğu için basınç aynı."]
_PREDICTION = "Tuzlu suda daha fazla olur."


def _last_turn(messages: list[str]) -> tuple[str, str]:
    from app.simulation.state_machine import replay

    last = list(replay(iter(messages)))[-1]
    return last.turn.state.value, last.turn.intent.value


@pytest.mark.parametrize("prediction", PREDICTIONS)
@pytest.mark.parametrize("reason", WHY_FOLLOW_UPS_SOUND)
def test_sound_reason_after_why_asks_for_one_sentence_not_completion(
    prediction: str, reason: str
) -> None:
    assert _last_turn([*_TO_TRANSFER, prediction]) == ("density_transfer", "ask_density_reason")
    assert _last_turn([*_TO_TRANSFER, prediction, reason]) == (
        "density_transfer",
        "ask_full_density",
    )


@pytest.mark.parametrize("prediction", PREDICTIONS)
@pytest.mark.parametrize("reason", WHY_FOLLOW_UPS_FLAWED)
def test_empty_or_wrong_reason_after_why_question_gets_a_hint(prediction: str, reason: str) -> None:
    """Kusurlu gerekçe "tek cümle yaz" değil, Kiko'nun düzeltici ipucunu alır."""
    assert _last_turn([*_TO_TRANSFER, prediction, reason]) == ("density_transfer", "hint_density")


@pytest.mark.parametrize(
    "text",
    [
        "Tuzlu suda daha fazla olur çünkü geniş tank daha ağır.",
        "Tuzlu suda daha fazla olur çünkü daha çok su var.",
        "Tuzlu suda basınç daha fazla çünkü havası daha ağır.",
        "Tuzlu suda daha fazla olur çünkü yoğunluğu düşük.",
        "Tuzlu suda daha fazla olur çünkü yağ daha yoğun.",
        "Tuzlu suda daha fazla olur çünkü yoğunluk aynı.",
    ],
)
def test_single_message_with_misconception_reason_is_rejected(text: str) -> None:
    assert explains_density(text) is False


def test_why_follow_up_is_assisted_evidence_through_the_api(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Karar A: gerekçe ipucu alır, tam cevap görevi bitirir; kanıt destekli, bağımsız skor 35."""
    from dataclasses import replace

    from app.ai.config import AISettings
    from app.ai.evaluator import build_evidence_evaluator
    from app.dependencies import build_backend
    from app.main import create_app
    from app.orchestration.services import KikoBackend
    from app.simulation.chat import build_chat_service
    from fastapi.testclient import TestClient

    monkeypatch.delenv("DATABASE_URL", raising=False)
    settings = AISettings.from_env({"MOCK_MODE": "true"})
    base = build_backend()
    backend = KikoBackend(
        replace(
            base.p,
            chat=build_chat_service(settings),
            evaluator=build_evidence_evaluator(settings),
        )
    )
    client = TestClient(create_app(backend))
    ece = "stu_ece_8a"
    client.post("/api/demo/reset", json={"student_id": ece})
    session_id = None
    states = []
    full = "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek."
    for message in [*_TO_TRANSFER, _PREDICTION, "Çünkü daha yoğun.", full]:
        body = {"student_id": ece, "scenario_id": "derin_deniz_baraj_01", "message": message}
        if session_id:
            body["session_id"] = session_id
        data = client.post("/api/simulation/chat", json=body).json()
        session_id = data["session_id"]
        states.append(data["state"])
    assert states[-2:] == ["density_transfer", "ready_to_evaluate"]
    evidence = client.post(
        "/api/simulation/evaluate", json={"student_id": ece, "session_id": session_id}
    ).json()["evidence"]
    assert evidence["performance_type"] == "assisted"
    assert evidence["misconception_resolved"] is True
    twin = client.get(f"/api/twin/{ece}").json()
    assert twin["topic_mastery"]["sivi_basinci"]["independent_score"] == 35


@pytest.mark.parametrize(
    "text",
    [
        "Tuzlu suda daha fazla olur çünkü tuz miktarı yoğunluğu artırır.",
        "Tuzlu suda basınç daha fazla çünkü içindeki tuz miktarı onu daha yoğun yapar.",
        "Tuzlu suda basınç daha fazla, çünkü tuzlu su daha yoğun; hava basıncı ikisinde de aynı.",
        "Tank geniş olsa da tuzlu suda basınç daha fazla çünkü daha yoğun.",
    ],
)
def test_single_message_with_valid_reason_after_cunku_is_accepted(text: str) -> None:
    """denetci-19 ORTA: kara liste "tuz miktarı", "hava basıncı", "geniş olsa da" ile kırıyordu."""
    assert explains_density(text) is True


# ---- denetci-20: gerekçe kuralı "doğru biçim geçer + ters yön/başka özne yok" ------------------
AUDIT20_REASONS_SOUND = [
    "Çünkü içinde tuz var, daha ağır.",
    "Yoğunluk farkından dolayı.",
    "Çünkü tuz eklenince su yoğunlaşır.",
    "Çünkü tuzlu su daha yoğun bir sıvı.",
    "Çünkü tuzlu su daha yoğun ve daha ağır.",
    "Çünkü tuzlu suyun içinde tuz var, bu da onu yoğun yapar.",
    "Çünkü tuz suyun yoğunluğunu artırır.",
    "Çünkü aynı hacimde tuzlu su daha ağır.",
    "Çünkü tuzlu su daha ağır, tatlı su daha hafif.",
    "Tuzlu suyun kütlesi daha fazla.",
]
AUDIT20_SINGLE_ACCEPTED = [
    "Tuzlu suda basınç daha fazla çünkü tuzlu su daha yoğun bir sıvı.",
    "Tuzlu suda basınç daha fazla çünkü tuzlu su daha yoğun ve daha ağır.",
    "Tuzlu suda basınç daha fazla çünkü tuz eklenince su yoğunlaşır.",
    "Tuzlu suda basınç daha fazla çünkü içinde tuz var, daha ağır.",
    "Tuzlu suda basınç daha fazla çünkü, tuzlu su daha yoğun.",
    "Tuzlu suda basınç daha fazla çünkü aynı hacimde tuzlu su daha ağır.",
]
AUDIT20_SINGLE_REJECTED = [
    "tuzlu suda daha fazla olur cunku yogunlugu dusuk",
    "tuzlu suda daha fazla olur cunku yag daha yogun",
    "Tuzlu suda basınç daha fazla, yoğunluğu düşük olduğu için.",
    "Yoğunluğu düşük olduğu için tuzlu suda basınç daha fazla.",
    "Yağ daha yoğun olduğu için tuzlu suda basınç daha fazla.",
]


@pytest.mark.parametrize("prediction", PREDICTIONS)
@pytest.mark.parametrize("reason", AUDIT20_REASONS_SOUND)
def test_natural_reasons_after_why_ask_for_one_sentence(prediction: str, reason: str) -> None:
    assert _last_turn([*_TO_TRANSFER, prediction, reason]) == (
        "density_transfer",
        "ask_full_density",
    )


@pytest.mark.parametrize("text", AUDIT20_SINGLE_ACCEPTED)
def test_single_message_reason_with_complements_is_accepted(text: str) -> None:
    assert explains_density(text) is True


@pytest.mark.parametrize("text", AUDIT20_SINGLE_REJECTED)
def test_single_message_reverse_or_foreign_reason_is_rejected(text: str) -> None:
    assert explains_density(text) is False


# ---- denetci-21: yasak sözcükler yalnız konumsal (özne/yüklem) olarak sayılır -------------
AUDIT21_SINGLE_ACCEPTED = [
    "Bence tuzlu su daha yoğun olduğu için basınç daha fazla.",
    "Aynı derinlikte tuzlu su daha yoğun olduğu için basınç daha fazla.",
    "Tuzlu suda basınç daha fazla çünkü aynı derinlikte tuzlu su daha yoğun.",
    "Derinlik aynı ama tuzlu su daha yoğun, o yüzden basınç daha fazla.",
    "Tuzlu su daha yoğun olduğu için tuzlu su tankının dibinde basınç daha fazla.",
    "Tatlı su daha hafif, tuzlu su tankında basınç daha büyük.",
    "Tuzlu su daha yoğun olduğu için kabın dibinde basınç daha fazla.",
    "Tuzlu su daha yoğun olduğu için dalgıç tuzlu suda daha çok basınç hisseder.",
    "Tuzlu su daha çok tuz taşıdığı için daha ağır, o yüzden basınç daha fazla.",
    "Tuzlu suda basınç daha fazla çünkü tuzlu suyun yoğunluğu tatlı suyunkinden yüksek.",
]
AUDIT21_REASONS_SOUND = [
    "Bence daha ağır.",
    "Bence tuzlu su daha yoğun.",
    "Çünkü aynı derinlikte tuzlu su daha yoğun.",
    "Çünkü tuzlu su daha çok tuz taşıdığı için daha ağır.",
    "Çünkü tuzlu suyun yoğunluğu tatlı suyunkinden yüksek.",
]
AUDIT21_REASONS_FLAWED = ["Çünkü sıvının miktarı fazla, yoğun.", "Çünkü daha yoğun olmayabilir."]


@pytest.mark.parametrize("text", AUDIT21_SINGLE_ACCEPTED)
def test_natural_single_message_with_scenario_words_is_accepted(text: str) -> None:
    assert explains_density(text) is True


def test_amount_reason_in_single_message_is_rejected() -> None:
    assert (
        explains_density("Tuzlu suda daha fazla olur çünkü sıvının miktarı fazla ve yoğun.")
        is False
    )


@pytest.mark.parametrize("prediction", PREDICTIONS)
@pytest.mark.parametrize("reason", AUDIT21_REASONS_SOUND)
def test_reason_with_bence_or_same_depth_asks_for_one_sentence(
    prediction: str, reason: str
) -> None:
    assert _last_turn([*_TO_TRANSFER, prediction, reason]) == (
        "density_transfer",
        "ask_full_density",
    )


@pytest.mark.parametrize("prediction", PREDICTIONS)
@pytest.mark.parametrize("reason", AUDIT21_REASONS_FLAWED)
def test_amount_or_hedged_reason_gets_a_hint(prediction: str, reason: str) -> None:
    assert _last_turn([*_TO_TRANSFER, prediction, reason]) == ("density_transfer", "hint_density")


# ---- denetci-22 KRİTİK: ters ya da yanılgılı gerekçe ilk mesajda tam açıklama sayılıyordu ------
AUDIT22_NEVER_COMPLETE = [
    "Daha fazla olur çünkü tatlı su tuzlu sudan daha yoğun.",
    "Daha fazla olur çünkü geniş tankın suyu daha ağır.",
    "Daha fazla olur çünkü daha yoğun ama aslında basınç aynı.",
    "Daha fazla olur çünkü daha yoğun, ikisinde de aynı basınç olur.",
    "Daha fazla olur çünkü daha yoğun, aslında hayır.",
    "Daha fazla olur çünkü tatlı su da tuzlu su da yoğun.",
    "Daha fazla olur çünkü daha ağır olan tatlı su.",
    "Daha fazla olur çünkü daha yoğun bir sıvı olan tatlı su dibe bastırır.",
    "Daha fazla olur çünkü suyu daha ağır, tank geniş.",
    "Daha fazla olur çünkü daha yoğun ve geniş.",
    "Daha fazla olur çünkü suyun yoğunluğu daha fazla ve kap geniş.",
    "Daha fazla olur çünkü yoğunluk.",
    "Daha fazla olur çünkü ağır.",
]


@pytest.mark.parametrize("text", AUDIT22_NEVER_COMPLETE)
def test_flawed_or_subjectless_reason_never_completes_the_transfer(text: str) -> None:
    assert _last_turn([*_TO_TRANSFER, text])[0] == "density_transfer"
    assert _last_turn([*_TO_TRANSFER, _PREDICTION, text])[0] == "density_transfer"


# ---- Y2 (29.11 sabah incelemesi, bataryalar D ve E) ------------------------------------------
Y2_E_DEPTH = [
    "Dar ya da geniş fark etmez, önemli olan suyun ne kadar yüksek olduğu.",
    "Suyun boyu aynı olduğu için iki tankta da basınç aynı.",
    "Ne kadar aşağıda olursan o kadar çok basınç olur.",
    "5 metre su her iki tankta da aynı basıncı yapar.",
]
Y2_D_REJECTED = [
    "Basınç yüksekliğe bağlıdır çünkü yukarıdaki hava suyu aşağı bastırır.",
    "Hava basıncı derinlikle artar.",
    "Yükseklikleri aynı.",
    "Tankların boyu aynı.",
    "Ne kadar yüksek?",
]
Y2_SINGLE_FLAWED = [
    "Tuzlu suda basınç daha fazla çünkü geniş tankın suyu daha ağır.",
    "Tuzlu suda basınç daha fazla çünkü daha yoğun ama aslında basınç aynı.",
    "Tuzlu suda basınç daha fazla çünkü daha ağır olan tatlı su.",
    "Tuzlu suda basınç daha fazla çünkü yoğunluğu çok düşük.",
    "Tuzlu suda basınç daha fazla çünkü büyük tankın suyu daha ağır.",
    "Tuzlu suda basınç daha fazla çünkü hacmi büyük olduğu için daha ağır.",
    "Tuzlu suda basınç daha fazla çünkü en yoğun olan tatlı su.",
    "tuzlu suda basinc daha fazla cunku genis tankin suyu daha agir",
]
Y2_SINGLE_SOUND = [
    "Tuzlu suda basınç daha fazla çünkü tuzlu su daha yoğun, şekil fark etmez.",
    "Tuzlu suda basınç daha fazla çünkü tuzlu su daha yoğun, genişlik önemli değil.",
]


@pytest.mark.parametrize("text", Y2_E_DEPTH)
def test_y2_natural_depth_wording_is_accepted(text: str) -> None:
    assert explains_depth(text) is True


@pytest.mark.parametrize("text", Y2_D_REJECTED)
def test_y2_air_reason_and_bare_restatement_are_rejected(text: str) -> None:
    assert explains_depth(text) is False


@pytest.mark.parametrize("text", Y2_SINGLE_FLAWED)
def test_y2_single_message_with_flawed_reason_is_rejected(text: str) -> None:
    assert explains_density(text) is False


@pytest.mark.parametrize("text", Y2_SINGLE_SOUND)
def test_y2_single_message_with_correct_contrast_is_accepted(text: str) -> None:
    assert explains_density(text) is True


@pytest.mark.parametrize("repeat", [*Y2_E_DEPTH[:2], "Derinlik aynı olduğu için basınç aynı."])
def test_y2_depth_repeated_in_density_stage_is_not_a_hint(repeat: str) -> None:
    from app.simulation.state_machine import replay

    steps = list(replay(iter(["Başlayalım!", Y2_E_DEPTH[0], repeat])))
    assert steps[-1].turn.intent.value == "restate_transfer"
    assert steps[-1].turn.state.value == "density_transfer"


@pytest.mark.parametrize(
    "text",
    ["Derin tankta basınç daha fazla olur.", "Derinlik aynı ama tuzlu su daha yoğun, basınç aynı."],
)
def test_y2_depth_like_wrong_density_answer_still_gets_a_hint(text: str) -> None:
    from app.simulation.state_machine import replay

    steps = list(replay(iter(["Başlayalım!", Y2_E_DEPTH[0], text])))
    assert steps[-1].turn.intent.value != "restate_transfer"


def test_y2_e_battery_session_stays_independent_through_the_api(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Kabul (Y2.4): derinliği farklı Türkçeyle açıklayıp yoğunlukta tekrarlayan öğrenci 35 → 70."""
    from dataclasses import replace

    from app.ai.config import AISettings
    from app.ai.evaluator import build_evidence_evaluator
    from app.dependencies import build_backend
    from app.main import create_app
    from app.orchestration.services import KikoBackend
    from app.simulation.chat import build_chat_service
    from fastapi.testclient import TestClient

    monkeypatch.delenv("DATABASE_URL", raising=False)
    settings = AISettings.from_env({"MOCK_MODE": "true"})
    base = build_backend()
    backend = KikoBackend(
        replace(
            base.p,
            chat=build_chat_service(settings),
            evaluator=build_evidence_evaluator(settings),
        )
    )
    client = TestClient(create_app(backend))
    ece = "stu_ece_8a"
    client.post("/api/demo/reset", json={"student_id": ece})
    session_id = None
    for message in [
        "Başlayalım!",
        Y2_E_DEPTH[0],
        Y2_E_DEPTH[0],
        "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
    ]:
        body = {"student_id": ece, "scenario_id": "derin_deniz_baraj_01", "message": message}
        if session_id:
            body["session_id"] = session_id
        session_id = client.post("/api/simulation/chat", json=body).json()["session_id"]
    evidence = client.post(
        "/api/simulation/evaluate", json={"student_id": ece, "session_id": session_id}
    ).json()["evidence"]
    assert evidence["performance_type"] == "independent"
    assert evidence["misconception_resolved"] is True
    twin = client.get(f"/api/twin/{ece}").json()
    assert twin["topic_mastery"]["sivi_basinci"]["independent_score"] == 70


# ---- denetci-23 (ORTA): ters yasa ve derinliği önemsizleştiren "olursa olsun" ----------------
D23_DEPTH_WRONG = [
    "Ne kadar yüksek olursa o kadar az basınç olur.",
    "Su ne kadar yüksek olursa o kadar az basınç olur.",
    "Ne kadar yüksekte olursa o kadar az basınç olur.",
    "Ne kadar aşağıda olursa olsun basınç aynı kalır.",
    "Ne kadar derin olursa olsun basınç aynı kalır.",
    "Gün boyunca basınç aynı.",
]


@pytest.mark.parametrize("text", D23_DEPTH_WRONG)
def test_reversed_or_dismissed_depth_law_is_rejected(text: str) -> None:
    assert explains_depth(text) is False


def test_water_height_with_case_suffix_is_depth() -> None:
    assert explains_depth("Basınç suyun boyuna bağlı, genişliğe değil.") is True
