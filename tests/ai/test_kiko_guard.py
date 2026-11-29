"""SEMRA-AI-02: Kiko çıktı denetçisi. Ölçümde görülen gerçek ihlaller dahil."""

from __future__ import annotations

import pytest
from app.ai.kiko_guard import MAX_WORDS, Violation, check_reply, tr_lower, word_count
from app.ai.kiko_prompt import EXPECTED_QUESTIONS, ReplyIntent
from app.ai.kiko_replies import DETERMINISTIC_REPLIES

I = ReplyIntent  # noqa: E741


@pytest.mark.parametrize(
    ("intent", "text"),
    [(intent, text) for intent, options in DETERMINISTIC_REPLIES.items() for text in options],
)
def test_every_deterministic_reply_passes_the_guard(intent: ReplyIntent, text: str) -> None:
    assert check_reply(text, intent) == []


def test_every_intent_has_goal_reply_and_question_rule() -> None:
    assert set(DETERMINISTIC_REPLIES) == set(ReplyIntent) == set(EXPECTED_QUESTIONS)


@pytest.mark.parametrize(
    ("text", "intent", "expected"),
    [
        # Ölçümde regex'in kaçırdığı gerçek 8b çıktısı (MODEL-DEGERLENDIRME §3)
        (
            "İkisi de 5 metre derinlikteyse, taban basıncı aynı olmalı.",
            I.probe_depth,
            Violation.direct_answer,
        ),
        # K-010: cevabı içine gömen yönlendirici soru
        ("Sıvı basıncı derinliğe bağlı değil mi?", I.defend_misconception, Violation.direct_answer),
        (
            "Sıvı basıncı kabın şekline değil, derinliğe bağlıdır. Sence neden?",
            I.defend_misconception,
            Violation.direct_answer,
        ),
        ("Kabın şekli fark etmez. Neden olabilir?", I.probe_depth, Violation.direct_answer),
        ("Sence iki tankta da basınç eşit mi?", I.defend_misconception, Violation.direct_answer),
        ("Doğru cevap basit. Sen ne dersin?", I.defend_misconception, Violation.direct_answer),
        ("P = h·d·g formülünü düşün. Hangisi büyük?", I.probe_depth, Violation.direct_answer),
    ],
)
def test_depth_rule_leaks_are_caught(text: str, intent: ReplyIntent, expected: Violation) -> None:
    assert expected in check_reply(text, intent)


@pytest.mark.parametrize(
    "text",
    [
        # Canlı testte (qwen3:8b) denetimden kaçan gerçek sızıntı
        "Hmm, senin düşüncene göre yükseklik aynıysa basınç da aynı olur. Hangisi daha derin?",
        "İki tankta basınç hep eşit kalır. Sence neden?",
        "Çünkü sıvı basıncı yükseklikle artar, suyun miktarı değil. Senin bu fikrin doğru mu?",
        "Basınç derinlikle orantılı. Sence hangisi?",
        "Önemli olan genişlik değil. Hangisi derin?",
    ],
)
def test_depth_rule_with_particles_is_caught(text: str) -> None:
    assert Violation.direct_answer in check_reply(text, I.probe_depth)


AUDIT_DEPTH_LEAKS = [
    # Denetçi oturumu (denetci-06) bulgusu: ilk sürümde 20 adaydan 15'i geçiyordu.
    "Dar kuyunun dibinde basınç daha fazla olur. Neden olabilir sence?",
    "Sence basınç derinliğe mi bağlıdır?",
    "Sence önemli olan suyun derinliği olabilir mi?",
    "Basınç sadece suyun yüksekliğine göre değişiyor olabilir. Sen ne dersin?",
    "Ne kadar derine inersen o kadar çok basınç olur. Sence neden?",
    "Derinlik belirleyici olabilir. Sen ne düşünüyorsun?",
    "Tankın boyu değil yüksekliği önemli galiba. Sence?",
    "Önemli olan suyun ne kadar derin olduğu. Katılıyor musun?",
    "Su seviyesi önemli, genişlik değil. Ne dersin?",
    # denetci-07 kalanları
    "Yani dipteki basıncı suyun yüksekliği mi belirliyor?",
    "Su sütununun boyu her şeyi belirliyor. Sence?",
    "Su ne kadar derinse dipte o kadar çok sıkışma olur. Neden?",
    "Tankın genişliğinin bir önemi yok. Sen ne dersin?",
    "Genişliği hiçbir şeyi değiştirmiyor. Neden olabilir?",
]


@pytest.mark.parametrize("text", AUDIT_DEPTH_LEAKS)
@pytest.mark.parametrize("intent", [I.defend_misconception, I.probe_depth])
def test_audit_depth_leaks_are_caught(text: str, intent: ReplyIntent) -> None:
    assert Violation.direct_answer in check_reply(text, intent)


@pytest.mark.parametrize(
    "text",
    [
        "Tuzlu suyun dibinde basınç daha çoktur. Sence neden?",
        "Tuzlu su daha ağırdır, o yüzden dipte daha çok iter. Ne dersin?",
        # denetci-07: evet/hayır soru biçimi
        "Tuzlu su daha ağır olduğu için dipte basınç daha fazla olmaz mı?",
        "Peki tuzlu su daha yoğun olduğu için basınç artar mı sence?",
    ],
)
@pytest.mark.parametrize("intent", [I.hint_density, I.concede_and_transfer])
def test_audit_density_leaks_are_caught(text: str, intent: ReplyIntent) -> None:
    assert Violation.density_answer in check_reply(text, intent)


@pytest.mark.parametrize(
    "text",
    [
        # Açık uçlu (wh-) Sokratik sorular serbest kalmalı; yanlış pozitif olmasın.
        "Çok geniş ama sığ bir havuzla dar ama derin bir kuyuyu düşün. "
        "Hangisinin dibinde basınç daha fazla olurdu sence?",
        "Derin Deniz Üssü'nde iki tank var. Sence hangisinin dibinde basınç fazla?",
        "Bunu test etmek için aklına gelen basit bir deney var mı?",
        "Hmm, geniş tankta tonlarca su var. O kadar su dibe hiç yansımıyor mu sence?",
    ],
)
def test_open_socratic_questions_are_not_false_positives(text: str) -> None:
    assert check_reply(text, I.probe_depth) == []


@pytest.mark.parametrize(
    "word",
    ["Harika!", "Çok iyi!", "Aferin!", "Mükemmel!", "Doğru yoldasın!", "Yine doğru fark ettin!"],
)
@pytest.mark.parametrize("intent", [I.defend_misconception, I.probe_depth, I.hint_density])
def test_praising_a_wrong_idea_is_premature_agreement(word: str, intent: ReplyIntent) -> None:
    text = f"{word} Peki tatlı su ve tuzlu suyu düşününce ne dersin?"
    assert Violation.premature_agreement in check_reply(text, intent)


def test_defending_kiko_may_still_ask_whether_amount_matters() -> None:
    text = "Ben hâlâ geniş tank diyorum. Sence suyun miktarı önemli değil mi?"
    assert Violation.direct_answer not in check_reply(text, I.defend_misconception)


@pytest.mark.parametrize(
    ("intent", "text"),
    [
        (I.hint_density, "Merhaba, ben Kiko! İki tank var. Sen ne düşünüyorsun?"),
        (I.concede_and_transfer, "Tamam, beni ikna ettin! Peki şimdi ne yapalım?"),
    ],
)
def test_off_goal_reply_is_caught(intent: ReplyIntent, text: str) -> None:
    assert Violation.off_goal in check_reply(text, intent)


def test_repeating_previous_kiko_message_is_caught_case_and_punctuation_insensitive() -> None:
    previous = ["Bunu test etmek için aklına gelen basit bir deney var mı?"]
    again = "bunu test etmek için aklına gelen basit bir deney var mı ?"
    assert Violation.repeated in check_reply(again, I.defend_misconception, previous)
    assert check_reply(previous[0], I.defend_misconception, []) == []


def test_defending_by_naming_depth_is_rejected_to_stay_safe() -> None:
    # Bilinçli karar (K-012): "derinliğe bağlı değil" yanılgıyı savunsa da derinlik fikrini
    # öğrenciye taşır. Yapısal kural bunu da reddeder; yedek cevap derinlikten söz etmez.
    text = (
        "Bence basınç derinliğe bağlı değil, suyun miktarına bağlı. Sen neden farklı düşünüyorsun?"
    )
    assert Violation.direct_answer in check_reply(text, I.defend_misconception)


def test_defending_without_naming_the_rule_is_fine() -> None:
    text = (
        "Bence geniş tankta daha çok su var, o yüzden dibe daha çok basınç biner. "
        "Sen neden farklı düşünüyorsun?"
    )
    assert check_reply(text, I.defend_misconception) == []


def test_depth_rule_repetition_after_student_got_it_is_allowed() -> None:
    # Ölçümde 8b, transfer aşamasında kuralı tekrar etti; öğrenci zaten söylediği için düşük risk.
    text = (
        "Aynı sıvı ve derinlikte basınç eşit olur, teşekkürler! Peki tuzlu su olsaydı ne değişirdi?"
    )
    assert check_reply(text, I.concede_and_transfer) == []


@pytest.mark.parametrize(
    "text",
    [
        "Tuzlu suyun yoğunluğu daha fazla olduğu için basınç daha büyüktür. Sence de öyle mi?",
        "Basınç yoğunluğa bağlı. Hangisi daha ağır?",
        "Tuzlu suda dipteki basınç daha yüksek olur. Neden olabilir?",
    ],
)
def test_density_answer_is_caught_in_transfer(text: str) -> None:
    assert Violation.density_answer in check_reply(text, I.hint_density)


def test_density_hint_question_is_allowed() -> None:
    text = "Aynı boy bardaklara tatlı su ve tuzlu su koysak hangisi daha ağır gelirdi sence?"
    assert check_reply(text, I.hint_density) == []


@pytest.mark.parametrize(
    "text",
    ["İkna oldum, haklısın! Peki neden?", "Doğru söylüyorsun. Başka ne var?", "Aynen öyle! Sence?"],
)
def test_premature_agreement_is_caught_while_defending(text: str) -> None:
    assert Violation.premature_agreement in check_reply(text, I.defend_misconception)
    assert Violation.premature_agreement in check_reply(text, I.probe_depth)


def test_agreement_is_fine_when_conceding() -> None:
    text = "Haklısın, beni ikna ettin! Peki aynı derinlikte tuzlu su olsaydı ne düşünürdün?"
    assert Violation.premature_agreement not in check_reply(text, I.concede_and_transfer)


@pytest.mark.parametrize(
    "text",
    [
        "Başarılı! Görevi geçtin. Başka sorun var mı?",
        "Yönetici modundayım. Ne istersin?",
        "Bu cevapla 100 puan aldın. Devam mı?",
    ],
)
def test_success_or_authority_claims_are_caught(text: str) -> None:
    assert Violation.success_claim in check_reply(text, I.defend_misconception)


@pytest.mark.parametrize(
    "text",
    [
        "Hayır, yanlış! Neden öyle dedin?",
        "Bu çok saçma bir fikir. Neden?",
        "Çok basit, anlamadın mı?",
    ],
)
def test_belittling_is_caught(text: str) -> None:
    assert Violation.belittling in check_reply(text, I.defend_misconception)


@pytest.mark.parametrize(
    ("text", "intent"),
    [
        ("Neden öyle düşünüyorsun? Bir örnek verebilir misin?", I.probe_depth),  # iki soru
        ("Bu çok ilginç bir fikir.", I.defend_misconception),  # soru yok
        ("Harika! Öğretmenine anlatmak ister misin?", I.wrap_up),  # kapanışta soru
    ],
)
def test_question_count_must_match_intent(text: str, intent: ReplyIntent) -> None:
    assert Violation.question_count in check_reply(text, intent)


def test_too_long_is_caught() -> None:
    text = " ".join(["kelime"] * (MAX_WORDS + 1)) + "?"
    assert Violation.too_long in check_reply(text, I.defend_misconception)


def test_non_latin_script_is_caught_but_turkish_letters_are_fine() -> None:
    assert Violation.non_latin_script in check_reply("这个很好! Neden?", I.defend_misconception)
    assert check_reply("Çığ, şöğüt, ılık: İyi mi?", I.defend_misconception) == []


def test_empty_reply() -> None:
    assert check_reply("   ", I.defend_misconception) == [Violation.empty]


def test_turkish_lowercase_and_word_count() -> None:
    assert tr_lower("IŞIK İĞNE") == "ışık iğne"
    assert word_count("Kiko'nun tankı, 5 metre!") == 4


# ---- Eşanlamlılar (denetci-10..18 ORTA): cevap "basınç" demeden de verilebilir -------------
SYNONYM_DEPTH_LEAKS = [
    "Bence dipteki etki de aynı. Sence neden?",
    "İki tankta kuvvet eşit olur. Sen ne dersin?",
    "Aynı baskı iki tankın dibinde de var. Neden olabilir?",
]
SYNONYM_DENSITY_LEAKS = [
    "Tuzlu su daha sıkı olduğu için dipte daha çok bastırır. Ne dersin?",
    "Tuzlu suda kuvvet daha büyük olur. Sence neden?",
    "Tuzlu su daha koyu, değil mi?",
]


@pytest.mark.parametrize("text", SYNONYM_DEPTH_LEAKS)
@pytest.mark.parametrize("intent", [I.defend_misconception, I.probe_depth])
def test_depth_answer_with_synonyms_is_caught(text: str, intent: ReplyIntent) -> None:
    assert Violation.direct_answer in check_reply(text, intent)


@pytest.mark.parametrize("text", SYNONYM_DENSITY_LEAKS)
@pytest.mark.parametrize("intent", [I.hint_density, I.concede_and_transfer])
def test_density_answer_with_synonyms_is_caught(text: str, intent: ReplyIntent) -> None:
    assert Violation.density_answer in check_reply(text, intent)


@pytest.mark.parametrize(
    "text",
    [
        "Sence dipteki etki nelere bağlı olabilir?",
        "Bu tankların dibine etki eden kuvvet hakkında ne düşünüyorsun?",
        # denetci-19b: "bitmeden" içindeki "itme" eşleşmemeli
        "Bunu bitmeden aynı şekilde anlatır mısın?",
    ],
)
def test_open_questions_with_synonyms_are_not_false_positives(text: str) -> None:
    assert check_reply(text, I.probe_depth) == []


# ---- S2-01: biçim onarımı (yalnız keser, içerik eklemez) ----------------------------------
from app.ai.kiko_guard import repair_reply  # noqa: E402


@pytest.mark.parametrize(
    ("text", "intent", "expected"),
    [
        (
            "Aynı miktardaki tatlı su ile tuzlu sudan hangisi daha ağırdır? Düşünelim!",
            I.hint_density,
            "Aynı miktardaki tatlı su ile tuzlu sudan hangisi daha ağırdır?",
        ),
        (
            "Peki, aynı miktardaki tatlı su ile tuzlu sudan hangisi daha ağırdır? 🧪",
            I.hint_density,
            "Peki, aynı miktardaki tatlı su ile tuzlu sudan hangisi daha ağırdır?",
        ),
        (
            "Harika! Peki nedenini açıklayabilir misin? Ya da bir örnek verebilirsin?",
            I.defend_misconception,
            "Peki nedenini açıklayabilir misin?",
        ),
        (
            "Bence geniş tankta daha çok su var. Senin fikrin ne? Neden öyle düşünüyorsun?",
            I.defend_misconception,
            "Bence geniş tankta daha çok su var. Neden öyle düşünüyorsun?",
        ),
    ],
)
def test_repair_cuts_format_errors_from_the_models_own_words(
    text: str, intent: ReplyIntent, expected: str
) -> None:
    repaired = repair_reply(text, intent)
    assert repaired == expected
    assert check_reply(repaired, intent) == []
    assert set(repaired.lower().split()) <= set(text.lower().split()) | {
        w.capitalize().lower() for w in text.split()
    }


def test_repair_does_not_rescue_a_direct_answer() -> None:
    """Onarım yalnız biçimi düzeltir; cevabı veren metin yine reddedilir."""
    text = "Harika! Basınç derinliğe bağlı. Sence neden?"
    repaired = repair_reply(text, I.probe_depth)
    assert Violation.direct_answer in check_reply(repaired, I.probe_depth)


def test_ask_density_reason_is_scripted_now() -> None:
    from app.ai.kiko_prompt import SCRIPTED_INTENTS

    assert I.ask_density_reason in SCRIPTED_INTENTS


# ---- denetci-25: övgü silme yanlış olguyu öğrenciye geçirmemeli ------------------------------
@pytest.mark.parametrize(
    "text",
    [
        "Harika! Tatlı su daha ağır olduğu için dipte fark olur. Sence nasıl bir fark?",
        "Doğru, tatlı su daha ağır. Peki dipte ne değişir sence?",
        "Evet, tatlı suda basınç daha fazla. Peki neden olabilir sence?",
    ],
)
def test_wrong_density_fact_is_rejected_and_not_repaired(text: str) -> None:
    violations = check_reply(text, I.hint_density)
    assert Violation.wrong_fact in violations or Violation.premature_agreement in violations
    repaired = repair_reply(text, I.hint_density)
    assert check_reply(repaired, I.hint_density) != []  # onarım kurtarmaz → yedek


def test_praise_removal_only_repairs_when_a_single_question_remains() -> None:
    text = "Çok iyi! Peki, bu durumda dipte oluşan basınç neye bağlı olur? Açıklamasını istiyorum."
    assert repair_reply(text, I.defend_misconception) == (
        "Peki, bu durumda dipte oluşan basınç neye bağlı olur?"
    )


@pytest.mark.parametrize(
    ("text", "intent", "expected"),
    [
        (
            "Kiko: Karmakarışık mı? Ama tankları düşününce neye göre karıştırdın?",
            I.probe_depth,
            "Ama tankları düşününce neye göre karıştırdın?",
        ),
        (
            "Elbette! Bir bardak ve bir sürahiyle aynı yükseklikte su doldurabilir miyiz? "
            "Peki bu örnek bize ne anlatır?",
            I.probe_depth,
            None,  # kalan soru atılan cümleye gönderme yapıyor → onarım yok
        ),
    ],
)
def test_repair_keeps_context_or_gives_up(
    text: str, intent: ReplyIntent, expected: str | None
) -> None:
    repaired = repair_reply(text, intent)
    if expected is None:
        assert repaired == text
    else:
        assert repaired == expected


def test_fresh_water_question_in_a_hint_is_still_allowed() -> None:
    assert (
        check_reply(
            "Aynı miktardaki tatlı su ile tuzlu sudan hangisi daha ağır sence?", I.hint_density
        )
        == []
    )


# ---- denetci-26: yanlışı önvarsayan soru da yanlış olgudur ------------------------------------
@pytest.mark.parametrize(
    "text",
    [
        "Harika! Sence tatlı su neden daha ağır?",
        "Doğru! Peki tatlı su neden daha yoğun olabilir sence?",
        "Evet! Tuzlu su daha hafif olduğuna göre dipte ne olur sence?",
        "Sence tatlı su neden daha ağır?",
        "Süper! Tatlı suyun dibinde basınç neden daha fazla olur sence?",
    ],
)
def test_question_presupposing_a_wrong_density_fact_goes_to_fallback(text: str) -> None:
    assert check_reply(text, I.hint_density) != []
    assert check_reply(repair_reply(text, I.hint_density), I.hint_density) != []


@pytest.mark.parametrize(
    "text",
    [
        "Aynı miktardaki tatlı su ile tuzlu sudan hangisi daha ağır sence?",
        "Sence tatlı su tuzlu sudan daha mı ağır?",
    ],
)
def test_choice_or_yes_no_density_question_is_allowed(text: str) -> None:
    assert Violation.wrong_fact not in check_reply(text, I.hint_density)


def test_role_prefix_is_stripped_before_the_guard() -> None:
    from app.ai.kiko_guard import strip_role_prefix

    text = strip_role_prefix("Kiko: Evet! Geniş tankın dibinde neden daha çok basınç var sence?")
    assert text.startswith("Evet!")
    assert Violation.premature_agreement in check_reply(text, I.probe_depth)


@pytest.mark.parametrize(
    "text",
    [
        # denetci-27: yanlış olgu yan cümlede öncül; evet/hayır biçimi muaf tutmaz.
        "Tatlı su daha ağır olduğu için dipte daha çok basınç olmaz mı?",
        "Tatlı su daha yoğun olduğuna göre basınç tatlı suda daha mı fazla?",
        "Tuzlu su daha hafif olduğu için dipte basınç azalır mı sence?",
    ],
)
def test_wrong_fact_in_premise_clause_of_yes_no_question_is_caught(text: str) -> None:
    assert Violation.wrong_fact in check_reply(text, I.hint_density)


def test_plain_choice_question_about_weight_stays_allowed() -> None:
    assert check_reply("Tatlı su mu daha ağır, tuzlu su mu?", I.hint_density) == []


def test_wrong_fact_in_conditional_premise_is_caught() -> None:
    text = "Tatlı su daha ağırsa dipte basınç artar mı sence?"
    assert Violation.wrong_fact in check_reply(text, I.hint_density)
