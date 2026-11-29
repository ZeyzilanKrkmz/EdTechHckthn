"""29.11 denetimi (denetçi + PR #21 incelemesi): gerilemeler ve yardım başlatıcısı.

Her ret testi düzeltmeden önce kırmızıydı; her kabul testi dev'de (b6a55a4) geçen bir doğru
cevabın gerilemediğini kanıtlar.
"""

from __future__ import annotations

import pytest
from app.ai.kiko_guard import Violation, check_reply
from app.ai.kiko_prompt import ReplyIntent
from app.models import SimulationState
from app.simulation.scenarios import BATAKLIK, SCENARIOS, ZIRVE
from app.simulation.state_machine import _classify

S = SimulationState
Intent = ReplyIntent
DERIN_DENIZ = SCENARIOS["derin_deniz_baraj_01"]


def _advances(text: str, spec: object) -> bool:
    return _classify(S.depth_probe, text, spec).state is S.density_transfer  # type: ignore[arg-type]


# --- Bulgu 1 (YÜKSEK): iyelikli "Efe'nin ağırlığı …" kişi yüklemi sanılıyordu ---------------
@pytest.mark.parametrize(
    "text",
    [
        "Efe daha az batar çünkü Efe'nin ağırlığı geniş alana yayılır.",
        "Efe daha az batar çünkü Efe'nin ağırlığı daha geniş bir yüzeye dağılır.",
        "Ada daha çok batar çünkü Ada'nın ağırlığı dar bir alana yayılır.",
        "Efe daha az batar çünkü kar ayakkabısı Efe'nin ağırlığını geniş alana dağıtır.",
    ],
)
def test_solid_possessive_weight_spread_advances(text: str) -> None:
    assert _advances(text, BATAKLIK)


@pytest.mark.parametrize(
    "text",
    [
        "Geniş taban batmayı azaltır çünkü Efe daha hafif.",
        "Geniş taban batmayı azaltır çünkü Efe daha hafifmiş.",
        "Geniş taban batmayı azaltır çünkü Ada şişman.",
    ],
)
def test_solid_person_weight_predicate_still_rejected(text: str) -> None:
    assert not _advances(text, BATAKLIK)


# --- Bulgu 2 (YÜKSEK): "batmayı azaltır" ters yönlü ya da alakasız gerekçeyle ilerliyordu -------
@pytest.mark.parametrize(
    "text",
    [
        "Kar ayakkabısı batmayı azaltır çünkü tabanı dar.",
        "Kar ayakkabısı batmayı azaltır çünkü alanı küçük.",
        "Kar ayakkabısı batmayı azaltır çünkü yüzey alanı küçük.",
        "Kar ayakkabısı batmayı azaltır çünkü genişliği yok.",
        "Kar ayakkabısı batmayı azaltır çünkü daha az alan kaplar.",
        "Kar ayakkabısı batmayı azaltır çünkü tabanı kalın.",
        "Kar ayakkabısı batmayı azaltır çünkü yüzeyde kalır.",
        "Kar ayakkabısı batmayı azaltır çünkü ağırlığı azaltır, tabanı geniş.",
        "Kar ayakkabısı batmayı azaltır çünkü genişliği onu hafifletir.",
        "Bataklıkta geniş ayakkabı batmayı azaltır çünkü çamur yumuşak.",
        "Dar bot batmayı artırır çünkü tabanı geniş.",
    ],
)
def test_solid_sinking_reason_must_point_the_right_way(text: str) -> None:
    assert not _advances(text, BATAKLIK)


@pytest.mark.parametrize(
    "text",
    [
        "Geniş taban batmayı azaltır.",
        "Geniş taban batmayı azaltır, aksini düşünmüyorum.",
        "Kar ayakkabısının geniş tabanı batmayı azaltır.",
        "Kar ayakkabısı batmayı azaltır çünkü ağırlığı geniş yüzeye yayar.",
        "Geniş taban batmayı azaltır çünkü basıncı hafifletir.",
        "Kar ayakkabısı batmayı azaltır çünkü tabanı geniş.",
        "Dar bot batmayı artırır çünkü tabanı dar.",
        "Dar bot batmayı artırır çünkü ağırlık küçük bir alana gelir.",
    ],
)
def test_solid_sinking_reason_pointing_the_right_way_advances(text: str) -> None:
    assert _advances(text, BATAKLIK)


# --- Bulgu 6 (ORTA): virgüllü ödünleme reddediliyordu ---------------------------------------
@pytest.mark.parametrize(
    "text",
    [
        "Efe daha az batar çünkü ikisi de ağır, Efe'nin tabanı geniş.",
        "Efe daha az batar çünkü iki kâşif de ağır ama Efe'nin tabanı geniş.",
        "Efe daha az batar çünkü ikisi de ağır ama Efe'nin tabanı geniş.",
    ],
)
def test_solid_shared_weight_concession_advances(text: str) -> None:
    assert _advances(text, BATAKLIK)


# --- Bulgu 3 (YÜKSEK): Kiko'nun "etrafına/çevreden" sızıntısı yakalanmıyordu --------------------
@pytest.mark.parametrize(
    "text",
    [
        "Balonun içindeki hava etrafına bastırıyor mu?",
        "Balonun içindeki hava çevresine bastırıyor mu?",
        "Hava balonu çevreden iter, sen ne dersin?",
    ],
)
def test_gas_around_leak_is_caught(text: str) -> None:
    assert Violation.direct_answer in check_reply(text, Intent.probe_depth, scenario=ZIRVE)


# --- Bulgu 5 (ORTA): gaz yanlış gerekçe kuralı doğru cevapları reddediyordu ---------------------
@pytest.mark.parametrize(
    "text",
    [
        "Hava her yöne iter çünkü içerideki havanın basıncı yükselir ve her yere bastırır.",
        "Hava her yöne iter çünkü üfledikçe içerideki basınç yükselir.",
        "Hava her yöne iter çünkü içeriye hava ekledikçe basınç yükselir.",
        "Hava her yöne iter çünkü hava tanecikleri her yöne uçar.",
        "Balon her yöne şişer çünkü gaz tanecikleri her yöne hızla uçar ve çarpar.",
        "Balon her yöne şişer çünkü hava hem yukarı çıkar hem de yanlara iter.",
        "Hava her yöne iter çünkü balonun içindeki hava sıkışık, sıcak olmasa bile.",
        "Hava her yöne iter çünkü hava yukarı kalkmak zorunda değil.",
        "Hava her yöne iter çünkü hava yalnız yukarı çıkmaz.",
        "Hava her yöne iter çünkü hava yalnızca yukarı gitmez.",
    ],
)
def test_gas_sound_reasons_with_rising_words_advance(text: str) -> None:
    assert _advances(text, ZIRVE)


@pytest.mark.parametrize(
    "text",
    [
        "Balon her yöne şişer çünkü hava hafif.",
        "Balon her yöne şişer çünkü sıcak hava yükselir.",
        "Balon her yöne şişer çünkü içindeki hava ısınır.",
        "Hava her yöne iter çünkü hava yukarı çıkmak ister.",
        "Balon her yöne şişer çünkü hava yukarı uçar.",
    ],
)
def test_gas_wrong_reasons_still_rejected(text: str) -> None:
    assert not _advances(text, ZIRVE)


# --- PR #21 (YÜKSEK): yardım başlatıcısıyla tamamlanan doğru cümle tanınmıyordu ------------------
@pytest.mark.parametrize(
    "text",
    [
        "Bence toplam su miktarından çok suyun derinliği basıncı belirler.",
        "Bence toplam su miktarından çok derinlik önemli.",
        "Bence toplam su miktarından çok su yüksekliği önemli, ikisinde de basınç aynı.",
        "Bence toplam su miktarından çok derinlik önemli, iki tankta da basınç aynı.",
    ],
)
def test_help_starter_completion_counts_as_depth_explanation(text: str) -> None:
    assert _advances(text, DERIN_DENIZ)


@pytest.mark.parametrize(
    "text",
    [
        "Bence toplam su miktarından çok su olan tankta basınç daha fazla.",
        "Bence toplam su miktarı önemli, derinlik değil.",
        "Bence toplam su miktarından çok basınç olur.",
    ],
)
def test_help_starter_completion_with_misconception_still_rejected(text: str) -> None:
    assert not _advances(text, DERIN_DENIZ)


# --- Bulgu 8 (DÜŞÜK, dev'den kalan): "ağırlığı küçük/büyük bir alana" ağırlık gerekçesi sanılıyordu
@pytest.mark.parametrize(
    "text",
    [
        "Ada daha çok batar çünkü botu dar olduğu için ağırlığı küçük alana gelir.",
        "Efe daha az batar çünkü Efe'nin ağırlığı daha büyük bir alana dağılır.",
    ],
)
def test_solid_area_adjective_after_weight_is_not_a_weight_reason(text: str) -> None:
    assert _advances(text, BATAKLIK)


def test_solid_weight_comparison_is_still_a_weight_reason() -> None:
    assert not _advances("Efe daha az batar çünkü ağırlığı daha az.", BATAKLIK)


# --- 2. denetçi turu: düzeltmelerin yan etkileri ------------------------------------------------
@pytest.mark.parametrize(
    "text",
    [
        "Bence su miktarından çok derinlik önemli ve geniş tank daha çok bastırır.",
        "Şekilden çok derinlik önemli ve geniş tank daha çok bastırır.",
        "Bence genişlikten çok derinlik önemli ve geniş tankta su daha fazla olduğu için daha "
        "çok bastırır.",
        "Bence miktarından çok derinlik önemli, geniş tank daha derin.",
    ],
)
def test_rather_than_does_not_excuse_a_misconception_in_another_clause(text: str) -> None:
    assert not _advances(text, DERIN_DENIZ)


@pytest.mark.parametrize(
    "text",
    [
        "Kar ayakkabısı batmayı azaltır çünkü genişliği Efe'yi hafifletir.",
        "Kar ayakkabısı batmayı azaltır çünkü geniş, Ada'yı hafifletir.",
        "Kar ayakkabısı batmayı azaltır çünkü geniş olunca Efe hafifler.",
        "Kar ayakkabısı batmayı azaltır çünkü geniş olunca Efe'nin ağırlığı azalır.",
        "Kar ayakkabısı batmayı azaltır çünkü genişliği yüzünden ağırlığı azalır.",
        "Kar ayakkabısı batmayı azaltır çünkü geniş tabanı Efe'nin kilosunu düşürür.",
        "Kar ayakkabısı batmayı azaltır çünkü geniş ve basıncı artırır.",
    ],
)
def test_solid_lighter_person_or_rising_pressure_is_not_an_area_reason(text: str) -> None:
    assert not _advances(text, BATAKLIK)


@pytest.mark.parametrize(
    "text",
    [
        "Efe daha az batar çünkü Efe'nin ayakkabısı iri ve geniş.",
        "Ada daha çok batar çünkü Ada'nın botu ince ve dar.",
        "Efe daha az batar çünkü ayakkabısı kocaman ve geniş.",
        "Ada daha çok batar çünkü botu minik ve dar.",
        "Ada daha çok batar çünkü botunun tabanı ince ve dar.",
    ],
)
def test_solid_size_adjective_of_the_shoe_is_not_a_weight_reason(text: str) -> None:
    assert _advances(text, BATAKLIK)


@pytest.mark.parametrize(
    "text",
    [
        "Balon her yöne şişer çünkü yükselir.",
        "Balon her yöne şişer çünkü içerideki tanecikler yükselir.",
        "Balon her yöne şişer çünkü balon yükselir.",
        "Balon her yöne şişer çünkü hava hafif değil, yükselir.",
        "Balon her yöne şişer çünkü hava sıcak olmasa bile yükselir.",
        "Balon her yöne şişer çünkü yükselen hava her yere iter.",
        "Balon her yöne şişer çünkü hava göğe uçar.",
        "Balon her yöne şişer çünkü hava havalanır.",
    ],
)
def test_gas_rising_reason_without_subject_is_still_wrong(text: str) -> None:
    assert not _advances(text, ZIRVE)


@pytest.mark.parametrize(
    "text",
    [
        "Balonun çevresindeki hava basıncı değişiyor mu?",
        "Paketin etrafındaki hava basıncı ne olur sence?",
    ],
)
def test_gas_outside_air_question_is_not_a_direction_leak(text: str) -> None:
    from app.simulation.concepts_gas import directions_leak

    assert not directions_leak(text)
