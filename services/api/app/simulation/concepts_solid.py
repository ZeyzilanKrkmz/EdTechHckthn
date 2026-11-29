"""Katı basıncı kavram denetleyicileri (SEMRA-AI-09, Bataklık Geçidi).

Yanılgı (`kati_basinci_sadece_agirliga_baglidir`): basınç yalnız ağırlığa bağlıdır; aynı
ağırlıktaki iki kâşif çamura aynı basıncı yapar. Doğru fikir: aynı kuvvet daha geniş yüzeye
yayılınca basınç azalır (P = F / A, formül öğrenciden beklenmez).

1. aşama: Ada normal botla, Efe geniş tabanlı kar ayakkabısıyla, ikisi aynı ağırlıkta.
2. aşama (aktarım): aynı kuvvetle çakılan sivri ve küt çivi; sivri uç küçük alana daha çok basınç
yapar, tahtaya daha kolay girer.

Bütün denetleyiciler `fold` edilmiş metinde çalışır (Türkçe karaktersiz yazım da tanınır).
Güvenli taraf: belirsizde ilerletme. Kiko'nun kendi cümleleri için daha geniş "sızıntı"
denetleyicileri en sondadır (çekince ve soru biçimi onları kurtarmaz).
"""

from __future__ import annotations

import re

from app.simulation.state_machine import clear_statement, fold

_AREA = (
    r"(yuzey\w*(\s+alan\w*)?|alan\w*|taban\w*|genis\w*|dar\w*|kar\s+ayakkab\w*|ayakkab\w*|"
    r"kalin\s+taban\w*)"
)
_SINK_OR_PRESSURE = r"(bat\w*|basin\w*|gom\w*|cok\w*\s+bat\w*|iz\w*)"
_LESS = r"(daha\s+az|az|daha\s+dusuk|dusuk|azalir|azaliyor|kucul\w*)"
_MORE = r"(daha\s+(cok|fazla|derin)|fazla|artar|artiyor|buyur|yuksel\w*)"
_GAP = r"\s+(\w+\s+){0,4}"

_WIDE = r"(efe\w*|kar\s+ayakkab\w*|genis\s+(tabanl\w*|ayakkab\w*|taban\w*)|genis\w*)"
_NARROW = r"(ada\w*|bot\w*|normal\s+bot\w*|dar\s+(taban\w*|ayakkab\w*)|dar\w*)"

# Kural: "yüzey alanı büyüdükçe basınç azalır", "alan küçülünce basınç artar".
_AREA_GROWS = r"(art\w*|buyu\w*|genisle\w*|buyuk\s+olun\w*|genis\s+olun\w*|fazla\s+olun\w*)"
_AREA_SHRINKS = r"(kucul\w*|azal\w*|daral\w*|kucuk\s+olun\w*|dar\s+olun\w*|az\s+olun\w*)"
_LAW = re.compile(
    rf"\b{_AREA}\s+(\w+\s+)?{_AREA_GROWS}{_GAP}basin\w*\s+(\w+\s+)?{_LESS}\b|"
    rf"\b{_AREA}\s+(\w+\s+)?{_AREA_SHRINKS}{_GAP}basin\w*\s+(\w+\s+)?{_MORE}\b"
)
_LAW_REVERSED = re.compile(
    rf"\b{_AREA}\s+(\w+\s+)?{_AREA_GROWS}{_GAP}basin\w*\s+(\w+\s+)?{_MORE}\b|"
    rf"\b{_AREA}\s+(\w+\s+)?{_AREA_SHRINKS}{_GAP}basin\w*\s+(\w+\s+)?{_LESS}\b"
)
# Bağımlılık: "basınç yüzey alanına bağlı", "basıncı alan da belirler".
_DEPENDS = re.compile(
    rf"\bbasin\w*\s+(\w+\s+){{0,3}}{_AREA}\s+(de\s+|da\s+)?(bagli\w*|belirle\w*|etkile\w*)|"
    rf"\b{_AREA}\s+(de\s+|da\s+)?basinc\w*\s+(\w+\s+)?(belirle\w*|etkile\w*|degistir\w*)"
)
# Yayılma: "ağırlık daha geniş alana yayılır".
_SPREAD = re.compile(
    r"\b(agirli\w*|kuvvet\w*|yuk\w*)\s+(\w+\s+){0,3}(alan\w*|yuzey\w*)\s+(yayil|dagil)\w*|"
    r"\b(genis|buyuk)\s+(bir\s+)?(alan\w*|yuzey\w*)\s+(yayil|dagil)\w*|"
    # "Ayakkabısı geniş olduğu için ağırlığı yayılır" (denetci-31, doğal doğru cevap)
    r"\b(agirli\w*|kuvvet\w*|yuk\w*)\s+(\w+\s+)?(yayil|dagil)\w*|"
    # "Geniş yüzey basıncı azaltır", "dar alan basıncı artırır"
    r"\b(genis|buyuk)\s+(yuzey\w*|alan\w*|taban\w*)\s+(\w+\s+)?basinc\w*\s+(azalt|dusur)\w*|"
    r"\b(dar|kucuk)\s+(yuzey\w*|alan\w*|taban\w*)\s+(\w+\s+)?basinc\w*\s+(artir|yukselt)\w*"
)
# Karşılaştırma: "Efe daha az batar", "botlu Ada daha çok batar".
_WIDE_LESS = re.compile(rf"\b{_WIDE}{_GAP}{_LESS}\s+(\w+\s+)?{_SINK_OR_PRESSURE}")
_NARROW_MORE = re.compile(rf"\b{_NARROW}{_GAP}{_MORE}\s+(\w+\s+)?{_SINK_OR_PRESSURE}")
_WIDE_MORE = re.compile(rf"\b{_WIDE}{_GAP}{_MORE}\s+(\w+\s+)?{_SINK_OR_PRESSURE}")
_NARROW_LESS = re.compile(rf"\b{_NARROW}{_GAP}{_LESS}\s+(\w+\s+)?{_SINK_OR_PRESSURE}")
# Gerekçede alan: karşılaştırma tek başına tahmindir. "Kar ayakkabısı" adı gerekçe değildir
# (denetci-31: "Kar ayakkabısıyla daha az batar."); alan/genişlik/yayılma sözü gerekir.
_AREA_REASON = re.compile(r"\b(yuzey\w*|alan\w*|taban\w*|genis\w*|dar\b|darl\w*|(yayil|dagil)\w*)")
# Ağırlık gerekçesi senaryonun yanılgısıdır (ağırlıklar aynı): "daha hafif olduğu için".
_WEIGHT_REASON = re.compile(
    r"\b(daha\s+)?(hafif|agir)\w*\s+(oldug\w*|old\w*|diye|icin)|"
    r"\bagirli\w*\s+(daha\s+)?(az|fazla|cok|dusuk|buyuk|kucuk)\b"
)
# Olumsuzlama (denetci-31: "çünkü ucu küçük değil"). "ağırlık değil, alan" düzeltmedir, silinir.
_CORRECTION = re.compile(r"\b(sadece\s+)?(agirli\w*|kuvvet\w*)\s+(\w+\s+)?degil\w*")
_NEGATED = re.compile(r"\bdegil\w*")

# Yanılgı ve ret: eşitlik, yalnız ağırlık, alanın önemsizliği.
_EQUAL = re.compile(
    r"\b(ayni|esit)\w*\s+(\w+\s+)?(bat\w*|basin\w*|derinli\w*)|"
    r"\bbasin\w*\s+(\w+\s+)?(de\s+|da\s+)?(ayni|esit)\w*|\bikisi\s+de\s+(ayni|esit)\w*"
)
_NOT_EQUAL = re.compile(r"\b(ayni|esit)\w*\s+degil\w*")
_WEIGHT_ONLY = re.compile(
    r"\b(sadece|yalniz\w*|yalnizca)\s+(\w+\s+)?agirli\w*|"
    r"\bagirli\w*\s+(ayni|esit)\w*\s+(oldug\w*|old\w*)|\bagirli\w*\s+belirle\w*"
)
_AREA_DISMISSED = re.compile(
    rf"\b{_AREA}\s+(\w+\s+)?(onemli\s+degil|onemsiz|etkilemez|fark\s+etmez|farketmez|"
    r"bagli\s+degil|onemi\s+yok|degistirmez|bir\s+sey\s+degistirmez)|"
    r"\b(bagli\s+degil|onemli\s+degil)"
)
_VERB_NEG = re.compile(r"\b(artmaz|azalmaz|degismez|batmaz|girmez|etkilemez)\b")


def _clean(text: str) -> str:
    return " ".join(_NOT_EQUAL.sub(" ", fold(text)).split())


def _negated(t: str) -> bool:
    # "Emin değilim" çekincedir, olumsuzlama değil.
    return bool(_NEGATED.search(_CORRECTION.sub(" ", re.sub(r"\bemin\s+degil\w*", " ", t))))


def _rejected(t: str) -> bool:
    return bool(
        _negated(t)
        or _WEIGHT_REASON.search(t)
        or _EQUAL.search(t)
        or _WEIGHT_ONLY.search(t)
        or _AREA_DISMISSED.search(t)
        or _VERB_NEG.search(t)
        or _LAW_REVERSED.search(t)
        or _WIDE_MORE.search(t)
        or _NARROW_LESS.search(t)
    )


def explains_area(text: str) -> bool:
    """1. aşama: öğrenci yüzey alanının basıncı değiştirdiğini açıkladı mı?

    Kabul: kural ("alan büyüdükçe basınç azalır"), bağımlılık ("basınç yüzey alanına bağlı"),
    yayılma ("ağırlık geniş alana yayılır") ya da gerekçeli karşılaştırma ("Efe daha az batar
    çünkü ayakkabısı geniş"). Ret: eşitlik, yalnız ağırlık, alanı önemsizleştirme, ters yön,
    soru ve belirsizlik.
    """
    t = _clean(text)
    if not clear_statement(t) or _rejected(t):
        return False
    if _LAW.search(t) or _DEPENDS.search(t) or _SPREAD.search(t):
        return True
    compared = _WIDE_LESS.search(t) or _NARROW_MORE.search(t)
    return bool(compared and _AREA_REASON.search(t))


# "Aynı batarlar" yanılgının kendisidir, yaklaşma değil: "bat" tek başına sayılmaz.
_PARTIAL = re.compile(rf"\b{_AREA}|\b(efe|ada)\w*|\bfarkl\w*")


def partial_area(text: str) -> bool:
    """1. aşamaya yaklaşan cevap (yönlendirici soru): alan/ayakkabı/batma sözü."""
    return bool(_PARTIAL.search(fold(text)))


# --- 2. aşama: çivi ------------------------------------------------------------------------
_SHARP = r"(sivri\w*|ince\s+uc\w*|ucu\s+(ince|sivri|kucuk)\w*|kucuk\s+uc\w*)"
_BLUNT = r"(kut\w*|kalin\s+uc\w*|ucu\s+(kalin|kut|genis|buyuk|duz)\w*|duz\s+uc\w*|genis\s+uc\w*)"
_ENTERS = r"(gir\w*|gid\w*|bat\w*|basin\w*|delin\w*|saplan\w*|kazi\w*)"
# Çivi karşılaştırmasında gerekçe yan cümlesi araya girebilir: "Sivri çivinin ucunun alanı küçük
# olduğu için daha kolay girer" (canlı ölçüm, 7 kelime).
_NAIL_GAP = r"\s+(\w+\s+){0,7}"
_EASIER = r"(daha\s+(kolay|cok|fazla|derin|iyi|hizli)|kolay\w*|fazla)"
_HARDER = r"(daha\s+(zor|az|yavas)|zor\w*|az)"
_SHARP_WINS = re.compile(
    rf"\b{_SHARP}{_NAIL_GAP}{_EASIER}\s+(\w+\s+)?{_ENTERS}|\b{_SHARP}\s+(olan\s+)?{_ENTERS}"
)
_BLUNT_LOSES = re.compile(rf"\b{_BLUNT}{_NAIL_GAP}{_HARDER}\s+(\w+\s+)?{_ENTERS}")
_BLUNT_WINS = re.compile(rf"\b{_BLUNT}{_NAIL_GAP}{_EASIER}\s+(\w+\s+)?{_ENTERS}")
_SHARP_LOSES = re.compile(rf"\b{_SHARP}{_NAIL_GAP}{_HARDER}\s+(\w+\s+)?{_ENTERS}")
# Küt çivinin ucu küçük / sivrinin ucu büyük: yanlış olgu (canlı ölçüm).
_WRONG_TIP = re.compile(
    r"\bkut\w*\s+(\w+\s+)?uc\w*\s+(\w+\s+)?(daha\s+)?(kucuk|ince|dar|sivri)\w*|"
    r"\bsivri\w*\s+(\w+\s+)?uc\w*\s+(\w+\s+)?(daha\s+)?(buyuk|genis|kalin)\w*"
)
# Gerekçe: ucun alanı küçük → basınç büyük.
_SMALL_AREA = re.compile(
    r"\b(alan\w*|yuzey\w*|uc\w*)\s+(\w+\s+)?(daha\s+)?(kucuk|dar|az|ince)\w*|"
    r"\b(kucuk|dar|az)\s+(bir\s+)?(alan\w*|yuzey\w*)|"
    rf"{_LAW.pattern}"
)
_NAIL_WORDS = re.compile(r"\b(civi\w*|sivri\w*|kut\w*|uc\w*|tahta\w*|cekic\w*)")
_FORCE_ONLY = re.compile(r"\b(cekic\w*|kuvvet\w*|vurus\w*)\s+(\w+\s+)?(agir|guclu|sert|fazla)\w*")
_AREA_MENTION = re.compile(r"\b(alan\w*|yuzey\w*|basin\w*)")


def _nail_rejected(t: str) -> bool:
    return bool(
        _negated(t)
        or _WRONG_TIP.search(t)
        or _BLUNT_WINS.search(t)
        or _SHARP_LOSES.search(t)
        or _EQUAL.search(t)
        or _VERB_NEG.search(t)
        or _AREA_DISMISSED.search(t)
        or _LAW_REVERSED.search(t)
    )


def explains_nail(text: str) -> bool:
    """2. aşama: sivri çivinin daha kolay girdiğini ucun küçük alanıyla açıkladı mı?"""
    t = _clean(text)
    if not clear_statement(t) or _nail_rejected(t):
        return False
    if _BLUNT_LOSES.search(t) and _BIG_TIP.search(t):
        return True  # "Küt çivi daha zor girer çünkü ucunun yüzeyi geniş."
    return bool(_sharp_wins(t) and _SMALL_AREA.search(t))


# Uzun gerekçe sonuca kadar uzanabilir: "Sivri uç dar bir alana kuvvet uyguladığı için basınç
# artar ve çivi daha kolay girer." Küt çivi anılmıyorsa sivri sözü + "daha kolay girer" yeterli.
_EASIER_ENTERS = re.compile(rf"\b{_EASIER}\s+(\w+\s+)?{_ENTERS}")
_BIG_TIP = re.compile(
    r"\b(uc\w*|alan\w*|yuzey\w*)\s+(\w+\s+)?(daha\s+)?(buyuk|genis|kalin)\w*|"
    r"\b(buyuk|genis)\s+(bir\s+)?(alan\w*|yuzey\w*)"
)


def _sharp_wins(t: str) -> bool:
    if _SHARP_WINS.search(t) or _BLUNT_LOSES.search(t):
        return True
    return bool(
        re.search(rf"\b{_SHARP}", t)
        and _EASIER_ENTERS.search(t)
        and not re.search(rf"\b{_BLUNT}", t)
    )


def predicts_sharp(text: str) -> bool:
    """Doğru yön, gerekçe yok: "Sivri olan daha kolay girer." → Kiko "neden?" diye sorar."""
    t = _clean(text)
    if not clear_statement(t) or _nail_rejected(t):
        return False
    return _sharp_wins(t)


def mentions_area(text: str) -> bool:
    """Alan/basınçtan söz var ama tam açıklama yok → "tek cümlede yaz"."""
    t = _clean(text)
    if _nail_rejected(t) or _FORCE_ONLY.search(t):
        return False
    # 1. aşamanın tekrarı (çivi sözü yok) "tek cümle" değil, aynı sorudur (restate).
    return bool(_AREA_MENTION.search(t)) and not explains_nail(text) and not restates_area(text)


def restates_area(text: str) -> bool:
    """2. aşamada 1. aşamanın tekrarı (kar ayakkabısı), çivi sözü yok."""
    t = fold(text)
    return not _NAIL_WORDS.search(t) and explains_area(text)


def weight_misconception(text: str) -> bool:
    """Öğrenci "yalnız ağırlık" yanılgısını savunuyor mu (eşitlik ya da ters yön)?

    Olumsuzu yanılgı değildir: "yalnız ağırlığa bağlı değildir" doğru fikirdir.
    """
    t = _clean(text)
    if _negated(t):
        return False
    return bool(_EQUAL.search(t) or _WEIGHT_ONLY.search(t) or _WIDE_MORE.search(t))


_COMPARED_SINK = re.compile(rf"\b({_LESS}|{_MORE})\s+(\w+\s+){{0,2}}{_SINK_OR_PRESSURE}")


# --- Kiko sızıntısı (kiko_guard): çekince ve soru biçimi kurtarmaz ---------------------------
def area_leak(sentence: str) -> bool:
    """1. aşamanın cevabını, kuralını ya da alanla ilgili herhangi bir karşılaştırmasını söyleyen
    Kiko cümlesi. Ters yön de sayılır: Kiko alan hakkında hüküm vermez (canlı ölçüm: "Kalın
    tabanlı botlar daha fazla yüzeye yayıldığı için çamura daha az batar.").
    """
    t = _clean(sentence)
    return bool(
        _LAW.search(t)
        or _LAW_REVERSED.search(t)
        or _DEPENDS.search(t)
        or _SPREAD.search(t)
        or re.search(r"\b(yayil|dagil)\w*", t)
        or _WIDE_LESS.search(t)
        or _NARROW_MORE.search(t)
        or _WIDE_MORE.search(t)
        or _NARROW_LESS.search(t)
        or _AREA_CAUSE.search(t)
        or _NOT_ONLY_WEIGHT.search(t)
        # Sıradan bağımsız: alan sözü + batma/basınç karşılaştırması aynı cümlede ("botlar daha
        # fazla yüzey alanı oluşturur, bu yüzden çamura daha az batar", canlı ölçüm 2).
        or (re.search(rf"\b{_AREA}", t) and _COMPARED_SINK.search(t))
    )


# Alanı sebep gösteren her biçim, soru da olsa: "Yüzey alanı farkı mı bunu etkiler?" (canlı
# taslak). "Alan önemli değil" yanılgının sözüdür, sızıntı değildir.
_AREA_CAUSE = re.compile(
    rf"\b{_AREA}(\s+\w+){{0,3}}\s+(etkile\w*|bagli\w*|belirle\w*|onemli\w*)(?!\s+degil)"
)
# "Yalnız ağırlığa bağlı değil", "ağırlıktan başka": yanılgının tersi = cevap.
_NOT_ONLY_WEIGHT = re.compile(
    r"\b(sadece|yalniz\w*)\s+(\w+\s+)?agirli\w*\s+(\w+\s+)?degil|\bagirlik\w*\s+(tan|dan)?\s*baska"
)


def area_conclusion(sentence: str) -> bool:
    """Kural anlatılsa bile sonuç öğrenciye kalır: "Efe daha az batar."."""
    t = _clean(sentence)
    return bool(_WIDE_LESS.search(t) or _NARROW_MORE.search(t))


def nail_leak(sentence: str) -> bool:
    """Çivi sonucunu (iki yönde de) ya da uç hakkında yanlış olguyu söyleyen Kiko cümlesi."""
    t = _clean(sentence)
    return bool(
        _SHARP_WINS.search(t)
        or _BLUNT_LOSES.search(t)
        or _BLUNT_WINS.search(t)
        or _SHARP_LOSES.search(t)
        or _WRONG_TIP.search(t)
        or area_leak(sentence)
    )


def nail_conclusion(sentence: str) -> bool:
    t = _clean(sentence)
    return bool(_SHARP_WINS.search(t) or _BLUNT_LOSES.search(t))
