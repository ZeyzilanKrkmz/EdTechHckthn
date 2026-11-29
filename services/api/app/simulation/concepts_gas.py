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
    r"her\s+yuzey\w*|butun\s+duvar\w*|tum\s+duvar\w*|dort\s+bir\s+etraf\w*|her\s+yan\w*)"
)
_PUSH = (
    r"(iter\w*|itiyor\w*|bastir\w*|basin\w*|etki\w*|yapar\w*|uygula\w*|siser\w*|"
    r"siskin\w*|sis\w*|genisle\w*|buyu\w*|kuvvet\w*|carp\w*|hareket\w*|basar\w*|basiyor\w*)"
)
_GAP = r"\s+(\w+\s+){0,4}"
_ALL_WAYS = re.compile(
    rf"\b{_ALL_DIRECTIONS}{_GAP}{_PUSH}|\b{_PUSH}\w*\s+(\w+\s+){{0,2}}{_ALL_DIRECTIONS}"
)
# Kiko sızıntısında ters sıra (fiil önce) yalnız çekimli itme fiiliyle: "şişerken her yanını
# izlersek" gözlem sorusudur, "hava iter her yöne" sızıntıdır (denetci-33c/35).
# Çekimli fiiller ("şişer", "büyür") devrik sızıntıdır: "Balon şişer her yöne" (denetci-36);
# "şişerken/şişen" ulaç ve ortaçtır, gözlem sorusunda serbest.
# Kiko sızıntısı, devrik sıra (fiil önce): kökün her çekimi sayılır ("şişti", "büyüdü", "şişebilir",
# "itecek"); yalnız olumsuz ekler ve ulaç/ortaç ekleri muaftır (denetci-37: beyaz liste yerine
# kara liste). "şişerken her yanını izlersek" ve "şişen balonun" gözlem/ortaç kalır.
_LEAK_FORWARD = re.compile(rf"\b{_ALL_DIRECTIONS}{_GAP}{_PUSH}")
_PUSH_STEM_INVERTED = re.compile(
    rf"\b(it|bastir|sis|buyu|genisle|uygula|carp|etki\s+ed|etki\s+et)(\w*)\s+(\w+\s+){{0,2}}"
    rf"{_ALL_DIRECTIONS}(\s+\w+)?"
)
_NONFINITE = re.compile(r"(ken|y?[ea]n|y?[iu]nc[ea]|y?[ea]r[ea]k|y?[iu]p|d[iu]kc[ea]|t[iu]kc[ea])$")
_NEGATIVE_SUFFIX = re.compile(r"m[ae]z|m[iu]yor|m[ae]d[iu]|[ae]m[ae]z|m[ae]m[ie]")
_OBSERVE = re.compile(r"\b(izle|bak|gor|incele|gozle)\w*")


def _inverted_leak(t: str) -> bool:
    for m in _PUSH_STEM_INVERTED.finditer(t):
        suffix = m.group(2)
        if _NONFINITE.search(suffix) or _NEGATIVE_SUFFIX.search(suffix):
            continue
        if m.group(m.lastindex or 0) and _OBSERVE.search(m.group(0).split()[-1]):
            continue  # "şişer, her yanını izlersek …": yön sözü gözlemin nesnesi
        return True
    return False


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


# Yanılgının reddi düzeltmedir, olumsuzlama değildir: "sadece yukarı değil", "sadece yukarı
# çıkmaz/yükselmez/gitmez" (29.11 inceleme). Hafiflik gerekçesinin reddi ("hava hafif değil") da.
_NOT_ONLY_UP = re.compile(
    r"\b(sadece|yalniz\w*)\s+yukari\w*\s+(degil\w*|(\w+\s+)?\w+m[ae]z\b|(\w+\s+)?\w+m[iu]yor\w*)"
)
_REASON_DENIED = re.compile(r"\b(hafif|sicak|agir)\w*\s+degil\w*")


def _clean(text: str) -> str:
    return " ".join(_NOT_ONLY_UP.sub(" her yone ", fold(text)).split())


# Dışarıdaki hava özne: "Çevredeki hava balonu iter." iç gazın her yöne itmesi değil (denetci-33c).
_INSIDE_AIR = re.compile(r"\b(ic\w*|balonun\s+ic\w*)\s+(\w+\s+)?hava\w*")
_OUTSIDE_AIR = re.compile(r"\b(cevre|etraf|disari|dis)\w*\s+(\w+\s+)?hava\w*")


# Yanlış gerekçe (29.11 inceleme): "her yöne" sözü gerekçeyi örtmesin. Hafiflik, ısınma ve
# yükselme yanılgının kendisidir ("Balon her yöne şişer çünkü sıcak hava yükselir").
# 1. aşamada her "yüksel" çekimi ret, "yükseldikçe" dahil (güvenli taraf; 2. aşamada "yükseldikçe
# açık hava basıncı azalır" doğru gerekçedir ve `explains_summit` ayrı denetler). Bilinen sınır:
# "tanecik hızı yükselir" gibi nadir doğru gerekçeler de 1. aşamada takılır (29.11 denetçi 3. tur).
# Olumsuz biçim ve "değil" yanılgıyı reddeder, gerekçe değildir: "sadece yukarı yükselmez",
# "yukarı çıkmaz", "hafif değil".
# Olumsuz biçim, "değil", "olmasa bile" ve "zorunda değil" yanılgıyı reddeder, gerekçe değildir.
_NOT_NEG = r"(?!m[ae]z|m[iu]yor|m[ae]d[iu]|\w*(\s+\w+)?\s+(degil|olmasa|olmadan))"
# "Yükselir" yalnız öznesi hava/gaz iken yanlış gerekçedir; "basıncı yükselir" doğrudur
# (29.11 denetçi). "Hem yukarı çıkar hem de yanlara iter" ve "her yöne uçar" doğru cevaplardır.
_WRONG_REASON = re.compile(
    rf"\b(cunku|zira)\b.*\b(hafif{_NOT_NEG}\w*|sicak{_NOT_NEG}\w*|isin{_NOT_NEG}\w*|"
    # Her "yüksel" çekimi ve ortacı yanlış gerekçedir; "basıncı yükselir" önceden silinir
    # (29.11 denetçi 2. tur: özne olmadan "çünkü yükselir", "yükselen hava").
    rf"yuksel{_NOT_NEG}\w*|havalan\w*|(goge|gokyuzu\w*|havaya)\s+(\w+\s+)?(uc|cik)\w*|"
    rf"yukari\w*\s+(cik|git|kalk|uc){_NOT_NEG}\w*)|"
    r"\b(hafif|sicak)\s+(oldug\w*|old\w*)|\b(isin|yuksel)(dig|dug)\w*\s+icin"
)
# Basıncın yükselmesi doğru gerekçedir: "içerideki basınç yükselir", "havanın basıncı yükselir".
_PRESSURE_RISES = re.compile(r"\bbasinc\w*\s+(\w+\s+)?yuksel\w*")
_BOTH_WAYS = re.compile(r"\bhem\s+yukari\w*\s+\w+\s+hem\s+(de\s+)?")


def explains_all_directions(text: str) -> bool:
    """1. aşama: gazın her yöne bastırdığını söyledi mi? ("Hava balonu her yöne iter.")"""
    raw = fold(text)
    denied = _REASON_DENIED.sub(" ", _NOT_ONLY_UP.sub(" ", raw))
    reasons = _PRESSURE_RISES.sub(" ", _BOTH_WAYS.sub(" ", raw))
    if _DIRECTION_NEG.search(denied) or _WRONG_REASON.search(reasons):
        return False
    if _OUTSIDE_AIR.search(raw) and not _INSIDE_AIR.search(raw):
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
_TAG_QUESTION = re.compile(r"\bdegil\s+m[iu]\b")
_NOT_UP = re.compile(r"\byukari\w*\s+(dogru\s+)?degil\w*")


# Kiko sızıntısı: "etrafına/çevresine bastırıyor", "çevreden iter" (29.11 denetçi). Öğrenci
# tarafında etraf/çevre dış hava olabildiği için (denetci-34) yalnız sızıntıda sayılır;
# "çevredeki hava" (dış hava öznesi) sızıntı değildir.
_AROUND_PUSH = re.compile(
    r"\b(etraf|cevre)(?!\w*?(daki|deki|taki|teki))\w*\s+(\w+\s+)?(it|bastir|basin|carp|yayil|genisle)\w*"
)


def directions_leak(sentence: str) -> bool:
    """1. aşamanın cevabını söyleyen Kiko cümlesi: her yöne / yanlara da / "yukarı doğru değil"
    (canlı taslak: "yukarı doğru değil, dördün etrafında hissedilen basınç")."""
    # "…, değil mi?" onay ekidir, olumsuzlama değil: "Balon her yöne şişer, değil mi?" sızıntıdır.
    raw = _TAG_QUESTION.sub(" ", fold(sentence))
    if _NOT_UP.search(raw) or _AROUND_PUSH.search(raw):
        return True
    if _DIRECTION_NEG.search(raw):
        return False
    cleaned = _clean(raw)
    return bool(_LEAK_FORWARD.search(cleaned) or _inverted_leak(cleaned) or _SIDES_TOO.search(raw))


def summit_leak(sentence: str) -> bool:
    """Zirve sonucunu (iki yönde de), ısınma gerekçesini ya da "dışarıdaki hava daha az iter"
    biçimini söyleyen Kiko cümlesi (denetci-31: yanlış olgu ve eşanlamlı sızıntı)."""
    t = fold(sentence)
    heat_reason = _HEAT.search(t) and re.search(r"\bsis\w*", t)
    return bool(_HIGH_LOW.search(t) or _HIGH_HIGH.search(t) or _LESS_PUSH.search(t) or heat_reason)


# --- Model niyetleri (savunma, yönlendirici soru) için katı kural (denetci-38) ------------------
# Biçim kovalamak (devrik, ulaç, "-iyor", "şişmez mi", "gördün mü") her turda yeni bir açık
# bırakıyordu. Model metninde yön kavramı (her yön/taraf/yer/yüzey, yan ve aşağı ile itme kökü)
# hiç geçemez; yanlış alarm denetlenmiş sabit yedek cümleye düşer.
_ANY_PUSH_STEM = re.compile(r"\b(it|bastir|sis(?!l)|buyu(?!k)|genisle|uygula|carp|etki)\w*")
_SIDE_WORD = re.compile(r"\b(yan(?!\w*lis)\w*|asagi\w*|alt\w*)\b")


def directions_presence(sentence: str) -> bool:
    raw = fold(sentence)
    if directions_leak(sentence) or re.search(rf"\b{_ALL_DIRECTIONS}", raw):
        return True
    return bool(_SIDE_WORD.search(raw) and _ANY_PUSH_STEM.search(raw))
