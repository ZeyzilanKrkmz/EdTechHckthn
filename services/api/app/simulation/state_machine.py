"""Derin Deniz Üssü için modelden bağımsız, saf tur kararı (SEMRA-AI-03).

Sınıflandırma ezberlenmiş cümle eşleştirmesi değil, kavram tanımadır (denetim bulgusu:
"Basınç derinliğe bağlıdır." gibi en doğal doğru cevap tanınmıyordu). Bir açıklama ancak
şunlar olunca "doğru" sayılır: ilgili kavram + hüküm var; soru, belirsizlik ("belki",
"olabilir"), olumsuzlama ya da yanılgı iddiası yok. Yanlış/manipülatif cevaplar ilerlemez.

Girdi önce Türkçe küçük harfe, sonra ASCII'ye katlanır: "basinc ayni cunku derinlik ayni"
(Türkçe karakter olmadan yazım) da tanınır.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from app.ai.kiko_prompt import ReplyIntent
from app.models import SimulationState


@dataclass(frozen=True)
class Transition:
    state: SimulationState
    intent: ReplyIntent


_FOLD = str.maketrans("ıiışçğöüâîû", "iiiscgouaiu")


def fold(text: str) -> str:
    """Türkçe-doğru küçük harf + ASCII katlama + noktalama temizliği (soru işareti hariç)."""
    t = unicodedata.normalize("NFC", text).replace("I", "ı").replace("İ", "i").lower()
    t = t.translate(_FOLD)
    t = re.sub(r"[^\w?\s]", " ", t)
    return " ".join(t.split())


def _rx(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern)


# --- Ortak işaretler (katlanmış metin üzerinde) ------------------------------------------
_HEDGE = _rx(r"\b(belki|galiba|sanirim|olabilir|bilmiyorum|emin degilim|herhalde|acaba)\b")
_QUESTION = _rx(r"\?\s*$|\bm[iu](s[iu]n|d[iu]r|y[iu][mz])?\b")

# --- Derinlik aşaması ---------------------------------------------------------------------
_DEPTH = _rx(r"\b(derin\w*|yukseklig\w*|yukseklik\w*|seviye\w*|kuyu\w*)")
_DEPTH_VERDICT = _rx(
    r"\b(ayni\w*|esit\w*|bagli\w*|onemli\w*|belirle\w*|belirleyici|artar|artiyor|"
    r"orantili|fazla\w*|yuksek\w*|buyuk\w*)"
)
_BECAUSE_DEEPER = _rx(r"\b(cunku|zira)\b.*\bderin")
# Derinliği olumsuzlayan: "derinliğe bağlı değil", "derinlik değil, su miktarı"
_NEGATED_DEPTH = _rx(
    r"\b(derin|yukseklig|yukseklik)\w*\s+(bagli\s+|onemli\s+)?degil|"
    r"\b(derin|yukseklig|yukseklik)\w*\s+(etkilemez|onemsiz)"
)
_NEGATED_EQUAL = _rx(r"\b(ayni|esit)\w*\s+degil")
# Yanılgı iddiası: geniş tank / çok su → daha çok basınç; şekil/genişlik de önemli
_MISCONCEPTION = _rx(
    r"\bgenis\w*\b.*\bbasin\w*\s+(da\s+)?(daha\s+)?(fazla|cok|yuksek|buyuk)|"
    r"\bgenis\w*\b.*\b(daha\s+)?(fazla|cok|yuksek|buyuk)\s+basin|"
    r"\b(daha\s+)?(cok|fazla)\s+su\b.*\bbasin\w*\s+(da\s+)?(daha\s+)?(fazla|cok|yuksek)|"
    # "Genişlik önemli değil" yanılgı değil, düzeltmedir: arkasından "değil" gelirse sayılmaz.
    r"\b(sekl|genislig|genislik|miktar)\w*\s+(de\s+|da\s+)?(onemli|belirle\w*|etkiler)\b"
    r"(?!\s+degil)"
)
_PARTIAL_DEPTH = _rx(r"\b(derin|yukseklig|yukseklik|seviye|kuyu|ayni|esit)\w*")

# --- Yoğunluk aşaması ---------------------------------------------------------------------
_DENSITY_CONCEPT = _rx(r"\b(yogun\w*|agir\w*)")
_PRESSURE_HIGHER = _rx(
    r"\bbasin\w*\s+(da\s+)?(daha\s+)?(fazla|yuksek|buyuk|cok)\w*|"
    r"\b(daha\s+)?(fazla|yuksek|buyuk|cok)\s+basin|"
    r"\bbasin\w*\s+(da\s+)?artar|"
    r"\bdaha\s+(cok|fazla)\s+(iter|bastirir)"
)
_DENSITY_MATTERS = _rx(r"\byogunluk\w*\s+(da\s+)?(onemli|bagli|belirle|etkiler)")
_PRESSURE_LOWER = _rx(r"\bbasin\w*\s+(da\s+)?(daha\s+)?(az|dusuk|kucuk)\w*|\bazalir\b")


# Olumsuzlama/karşıtlık (denetim bulgusu: "Derinlik hiç önemli değil.", "bağlı olamaz",
# "basınç farklı", "daha fazla değil" ilerliyordu). Güvenli taraf: belirsizde ilerletme.
_NEG_WORD = re.compile(r"degil\w*|olamaz|olmaz|yok|farkli\w*|hic|hicbir")
# Olumsuzlama yanılgı kavramına bağlıysa düzeltmedir: "kap şekli değil", "genişliğe değil".
_CORRECTION_TARGET = re.compile(r"(sekl|genis|miktar|hacim|alan|taban|kap)\w*")
_CORRECTION_WINDOW = 3
# Derinlikten sonra "ama" + yanılgı kavramı: "Derinlik önemli ama asıl önemli olan suyun miktarı."
_CONTRAST_TO_MISCONCEPTION = _rx(
    r"\b(ama|fakat|ancak|lakin)\b.*\b(miktar\w*|genis\w*|cok su|su daha cok|fazla su|"
    r"agirlik\w*|bastir\w*)"
)
_SALT = _rx(r"\btuzlu\b")
_WRONG_LIQUID_HEAVIER = _rx(r"\b(tatli|zeytinyag\w*)\b[^.]*\bdaha\s+(agir|yogun|fazla)")
_DENSITY_LAW = _rx(r"\byogunluk\w*\s+arttikca\b.*\bartar")
# Derinliği küçümseyen/reddeden: "derinlik önemsiz", "derinlik farketmez", "derinlik az olsa da"
# (AI-06 denetimi: kuralın tamamı kabul edilirken derinliğin ne dendiğine bakılmalı).
_DEPTH_DISMISSED = _rx(
    r"\b(derin|yukseklig|yukseklik)\w*\s+(\w+\s+)?"
    r"(onemsiz\w*|farketmez|fark\s+etmez|etkilemez|olsa\s+(da|de|bile))"
)


def _clear_statement(t: str) -> bool:
    return not _QUESTION.search(t) and not _HEDGE.search(t)


def _has_blocking_negation(t: str) -> bool:
    words = t.split()
    for i, word in enumerate(words):
        if _NEG_WORD.fullmatch(word):
            window = words[max(0, i - _CORRECTION_WINDOW) : i]
            if any(_CORRECTION_TARGET.match(w) for w in window):
                continue
            return True
    return False


def explains_depth(text: str) -> bool:
    """Öğrenci derinlik/yükseklik kuralını kendi sözleriyle açıkladı mı?"""
    t = fold(text)
    if not _clear_statement(t) or _NEGATED_DEPTH.search(t) or _NEGATED_EQUAL.search(t):
        return False
    if _has_blocking_negation(t) or _CONTRAST_TO_MISCONCEPTION.search(t):
        return False
    if _MISCONCEPTION.search(t) or _PRESSURE_LOWER.search(t):
        return False
    return bool((_DEPTH.search(t) and _DEPTH_VERDICT.search(t)) or _BECAUSE_DEEPER.search(t))


def explains_density(text: str) -> bool:
    """Öğrenci yoğunluk transferini açıkladı mı? (tuzlu su daha yoğun/ağır → basınç daha fazla)"""
    t = fold(text)
    if not _clear_statement(t) or _PRESSURE_LOWER.search(t) or _has_blocking_negation(t):
        return False
    if _WRONG_LIQUID_HEAVIER.search(t):
        return False  # "Tatlı su daha ağır…", "Zeytinyağı daha yoğun…"
    if _DENSITY_LAW.search(t):
        return True  # genel kural yönüyle: "yoğunluk arttıkça basınç artar"
    if (
        _DENSITY_MATTERS.search(t)
        and _DEPTH.search(t)
        and not _NEGATED_DEPTH.search(t)
        and not _DEPTH_DISMISSED.search(t)
    ):
        # Kuralın tamamı: "Kap şekli değil, derinlik ve yoğunluk önemlidir." (AGENTS örneği).
        # Tek başına "yoğunluk önemli" tuzlu su sorusunu cevaplamaz (SEMRA-AI-06 Ş4, S3).
        return True
    # Somut transfer cevabında özne tuzlu su olmalı.
    return bool(_SALT.search(t) and _DENSITY_CONCEPT.search(t) and _PRESSURE_HIGHER.search(t))


_NEGATION = re.compile(r"\b(degil\w*|olmaz|olamaz)\b")


def states_misconception(text: str) -> bool:
    """Öğrenci kap şekli yanılgısını savunuyor mu? (ör. "geniş tankta basınç daha fazla")

    Öğretmene giden gerekçede olgu olarak kullanılır (SEMRA-AI-06 Ş6); durum geçişini etkilemez.
    """
    t = fold(text)
    return bool(_MISCONCEPTION.search(t)) and not _NEGATION.search(t)


def next_turn(state: SimulationState, student_message: str) -> Transition:
    """Başlangıç turu problemi kurar; completed yalnız backend değerlendirmesiyle yazılır."""
    if state is SimulationState.misconception_present:
        return Transition(SimulationState.depth_probe, ReplyIntent.opening_misconception)
    if state is SimulationState.completed:
        return Transition(state, ReplyIntent.after_evaluation)
    if state is SimulationState.ready_to_evaluate:
        return Transition(state, ReplyIntent.wrap_up)

    if state is SimulationState.depth_probe:
        # Kanonik alıntı ("Kap şekli değil, derinlik ve yoğunluk önemlidir.") burada derinliği
        # açıklar ve transfer aşamasına geçirir; transfer atlanmaz (denetim bulgusu).
        if explains_depth(student_message):
            return Transition(SimulationState.density_transfer, ReplyIntent.concede_and_transfer)
        partial = _PARTIAL_DEPTH.search(fold(student_message))
        return Transition(
            state, ReplyIntent.probe_depth if partial else ReplyIntent.defend_misconception
        )

    if explains_density(student_message):
        return Transition(SimulationState.ready_to_evaluate, ReplyIntent.wrap_up)
    return Transition(state, ReplyIntent.hint_density)
