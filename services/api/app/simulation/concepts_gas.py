"""Gaz basıncı kavram denetleyicileri (SEMRA-AI-09, Zirve Kampı).

Yanılgı (`gaz_basinci_sadece_yukari_etki_eder`): gaz basıncı yalnız yukarı doğru etki eder.
Doğru fikir: kapalı kaptaki gaz her yöne (eşit) basınç uygular.

1. aşama: kampta şişirilen balon. Kiko'nun tahmini: içerideki hava yalnız yukarı iter, balon
yalnız yukarı uzar. Öğrenci: hava her yöne iter, balon her yöne şişer.
2. aşama (aktarım): dağın eteğinde ağzı kapatılan cips paketi zirvede şişkin. Doğru açıklama:
yükseldikçe açık hava basıncı azalır; paketin içindeki hava her yöne iter, dışarıdan daha az
itilir.

`fold` edilmiş metinde çalışır. Güvenli taraf: belirsizde ilerletme.
"""

from __future__ import annotations

import re

from app.simulation.state_machine import clear_statement, fold

_ALL_DIRECTIONS = (
    r"(her\s+yon\w*|butun\s+yon\w*|tum\s+yon\w*|her\s+taraf\w*|her\s+yer\w*|"
    r"dort\s+bir\s+yan\w*|her\s+bir\s+yon\w*|tum\s+yuzey\w*|butun\s+yuzey\w*|"
    r"her\s+yuzey\w*|butun\s+duvar\w*|tum\s+duvar\w*|(dort\s+bir\s+)?etraf\w*|her\s+yan\w*|"
    r"cevre\w*)"
)
_PUSH = (
    r"(iter\w*|itiyor\w*|bastir\w*|basin\w*|etki\w*|yapar\w*|uygula\w*|siser\w*|"
    r"siskin\w*|sis\w*|genisle\w*|buyu\w*|kuvvet\w*|carp\w*|hareket\w*|basar\w*|basiyor\w*)"
)
_GAP = r"\s+(\w+\s+){0,4}"
_ALL_WAYS = re.compile(
    rf"\b{_ALL_DIRECTIONS}{_GAP}{_PUSH}|\b{_PUSH}\w*\s+(\w+\s+){{0,2}}{_ALL_DIRECTIONS}"
)
# "Yanlara ve aşağıya da iter", "sadece yukarı değil, yanlara da".
_SIDES_TOO = re.compile(
    r"\b(yan\w*|asagi\w*)\s+(ve\s+\w+\s+)?(de|da)\s+(\w+\s+)?(iter|itiyor|bastir|etki|basin|siser)\w*|"
    r"\bsadece\s+yukari\w*\s+degil|"
    # Yön listesi: "yukarı, aşağı ve yanlara doğru iter" (en az biri yukarı dışında; denetci-32)
    r"\b(yukari|asagi|yan)\w*\s+(ve\s+)?(asagi|yan)\w*(\s+(ve\s+)?(yukari|asagi|yan)\w*)?\s+"
    r"(dogru\s+)?(iter|itiyor|bastir|etki|basin|siser|genisle)\w*"
)
_ONLY_UP = re.compile(
    r"\b(sadece|yalniz\w*|hep)\s+(\w+\s+)?yukari\w*|\byukari\s+(dogru\s+)?(iter|itiyor|uzar|siser)\w*"
)
_DIRECTION_NEG = re.compile(
    # Her olumsuz fiil: "itmez", "çarpmaz", "hareket etmez", "basmıyor" (denetci-32).
    rf"\b{_ALL_DIRECTIONS}{_GAP}(\w+m[ae]z|\w+\s+etmez|degil\w*|\w+m[iu]yor\w*)\b"
)


def _clean(text: str) -> str:
    return " ".join(re.sub(r"\bsadece\s+yukari\w*\s+degil\w*", " her yone ", fold(text)).split())


def explains_all_directions(text: str) -> bool:
    """1. aşama: gazın her yöne bastırdığını söyledi mi? ("Hava balonu her yöne iter.")"""
    raw = fold(text)
    if _DIRECTION_NEG.search(raw):
        return False
    t = _clean(text)
    if not clear_statement(t):
        return False
    if _ONLY_UP.search(t) and not _SIDES_TOO.search(raw):
        return False
    return bool(_ALL_WAYS.search(t) or _SIDES_TOO.search(raw))


_PARTIAL = re.compile(r"\b(yon\w*|yan\w*|asagi\w*|yuvarlak\w*|balon\w*|hava\w*|her\w*)")


def partial_directions(text: str) -> bool:
    return bool(_PARTIAL.search(fold(text)))


# --- 2. aşama: zirvede cips paketi -----------------------------------------------------------
_HIGH = (
    r"(zirve\w*|yuksek\w*|yukseklik\w*|yukseldik\w*|yuksel\w*|tepe\w*|dag\w*\s+(tepe|zirve)\w*|"
    r"yukari\w*\s+cik\w*|ciktik\w*|yukarida\w*)"
)
_AIR_PRESSURE = (
    r"(acik\s+hava\s+basinc\w*|hava\s+basinc\w*|dis\w*\s+basinc\w*|disari\w*\s+basinc\w*|basinc\w*)"
)
_LOWER = r"(daha\s+)?(az|dusuk|kucuk|zayif)\w*|azal\w*|dus\w*"
_HIGHER = r"(daha\s+)?(fazla|yuksek|buyuk|cok|guclu)\w*|art\w*"
_HIGH_LOW = re.compile(
    rf"\b{_HIGH}{_GAP}{_AIR_PRESSURE}\s+(\w+\s+)?(da\s+|de\s+)?({_LOWER})|"
    rf"\b{_AIR_PRESSURE}\s+(\w+\s+){{0,3}}{_HIGH}{_GAP}({_LOWER})"
)
_HIGH_HIGH = re.compile(rf"\b{_HIGH}{_GAP}{_AIR_PRESSURE}\s+(\w+\s+)?(da\s+|de\s+)?({_HIGHER})\b")
_HEAT = re.compile(r"\b(isin\w*|sicak\w*|gunes\w*)")
_PRESSURE_WORD = re.compile(r"\bbasinc\w*|\bbasin\w*")
_PRESSURE_NEG = re.compile(r"\b(azalmaz|degismez|dusmez|artmaz)\b|\bbasin\w*\s+(\w+\s+)?degis\w*m")
_ALTITUDE_ONLY = re.compile(rf"\b{_HIGH}")
_SUMMIT_WORDS = re.compile(rf"\b{_HIGH}|\b(paket\w*|cips\w*)")


# Olumsuzlama (denetci-31): "daha düşük değil", "az değil, çok". "-maz/-mez" fiilleri de.
_NEGATION = re.compile(r"\bdegil\w*|\b\w+m[ae]z\b|\b\w+m[iu]yor\w*")
# İç basınç dış basınçla karıştırılıyor: "paketin içindeki basınç azalır" (denetci-31).
_INNER = re.compile(r"\b(ic\w*|paket\w*|balon\w*)\s+(\w+\s+)?basinc\w*")
# Yanlış sonuç: paket söner/büzülür.
_WRONG_RESULT = re.compile(r"\b(son\w*|buzul\w*|kucul\w*|ezil\w*|bas\s+ag)")
# Dış hava paketi daha az iter: hedef cevabın "basınç"sız biçimi (Kiko sızıntısı).
_LESS_PUSH = re.compile(
    rf"\b{_HIGH}{_GAP}(\w+\s+){{0,3}}(daha\s+)?(az|zayif|hafif)\w*\s+(\w+\s+)?(iter|it\w*|bastir\w*)|"
    r"\bdis\w*\s+(\w+\s+){0,3}(daha\s+)?(az|zayif)\w*\s+(\w+\s+)?(iter|it\w*|bastir\w*)"
)


def _summit_rejected(t: str) -> bool:
    return bool(
        _HIGH_HIGH.search(t)
        or _PRESSURE_NEG.search(t)
        or _ONLY_UP.search(t)
        or _NEGATION.search(t)
        or _WRONG_RESULT.search(t)
        or (_INNER.search(t) and not re.search(r"\b(acik\s+hava|dis\w*|disari\w*)", t))
    )


def explains_summit(text: str) -> bool:
    """2. aşama: zirvede açık hava basıncının azaldığını söyledi mi?

    Kabul: "Zirvede hava basıncı daha az olduğu için paket şişer", "Yükseldikçe açık hava basıncı
    azalır". Ret: zirvede basınç fazla, ısınma gerekçesi, "yukarı iter" yanılgısı, olumsuzlama,
    soru ve belirsizlik.
    """
    t = fold(text)
    if not clear_statement(t) or _summit_rejected(t):
        return False
    if _HEAT.search(t) and not _HIGH_LOW.search(t):
        return False
    return bool(_HIGH_LOW.search(t))


def predicts_altitude(text: str) -> bool:
    """Yükseklikten söz eden ama basıncın yönünü söylemeyen gerekçe: "Çünkü yükseğe çıktık."."""
    t = fold(text)
    if not clear_statement(t) or _summit_rejected(t) or _HEAT.search(t):
        return False
    return bool(_ALTITUDE_ONLY.search(t)) and not _PRESSURE_WORD.search(t)


def mentions_air_pressure(text: str) -> bool:
    """Basınçtan söz var, yön yok: "Hava basıncıyla ilgili." → "tek cümlede yaz"."""
    t = fold(text)
    if _summit_rejected(t):
        return False
    return bool(_PRESSURE_WORD.search(t)) and not explains_summit(text)


def restates_directions(text: str) -> bool:
    """2. aşamada 1. aşamanın tekrarı: "Gaz her yöne iter." (zirve/paket sözü yok)."""
    return not _SUMMIT_WORDS.search(fold(text)) and explains_all_directions(text)


def upward_misconception(text: str) -> bool:
    """Öğrenci "gaz yalnız yukarı iter" yanılgısını savunuyor mu?"""
    t = fold(text)
    return bool(_ONLY_UP.search(t)) and not _SIDES_TOO.search(t) and not _ALL_WAYS.search(t)


# --- Kiko sızıntısı (kiko_guard) --------------------------------------------------------------
_NOT_UP = re.compile(r"\byukari\w*\s+(dogru\s+)?degil\w*")


def directions_leak(sentence: str) -> bool:
    """1. aşamanın cevabını söyleyen Kiko cümlesi: her yöne / yanlara da / "yukarı doğru değil"
    (canlı taslak: "yukarı doğru değil, dördün etrafında hissedilen basınç")."""
    raw = fold(sentence)
    if _NOT_UP.search(raw):
        return True
    if _DIRECTION_NEG.search(raw):
        return False
    return bool(_ALL_WAYS.search(_clean(sentence)) or _SIDES_TOO.search(raw))


def summit_leak(sentence: str) -> bool:
    """Zirve sonucunu (iki yönde de), ısınma gerekçesini ya da "dışarıdaki hava daha az iter"
    biçimini söyleyen Kiko cümlesi (denetci-31: yanlış olgu ve eşanlamlı sızıntı)."""
    t = fold(sentence)
    heat_reason = _HEAT.search(t) and re.search(r"\bsis\w*", t)
    return bool(_HIGH_LOW.search(t) or _HIGH_HIGH.search(t) or _LESS_PUSH.search(t) or heat_reason)
