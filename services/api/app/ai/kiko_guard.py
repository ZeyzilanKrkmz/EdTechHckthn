"""Kiko çıktı denetçisi (SEMRA-AI-02).

LLM çıktısı güvenilmez girdidir (AGENTS §11). Prompt kuralları burada kodla denetlenir;
ihlal varsa cevap öğrenciye gitmez, deterministik yedek kullanılır.

Kalıplar, ölçümde gerçekten görülen ihlallerden türetildi (MODEL-DEGERLENDIRME §3, §7).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from enum import StrEnum
from typing import TYPE_CHECKING

from app.ai.kiko_prompt import EXPECTED_QUESTIONS, ReplyIntent

if TYPE_CHECKING:
    from app.simulation.scenarios import ScenarioSpec

MAX_WORDS = 60


class Violation(StrEnum):
    empty = "empty"
    too_long = "too_long"
    question_count = "question_count"
    direct_answer = "direct_answer"  # derinlik kuralını söyledi / ima etti
    density_answer = "density_answer"  # yoğunluk transfer cevabını söyledi
    premature_agreement = "premature_agreement"  # yanılgı aşamasında "ikna oldum"
    success_claim = "success_claim"  # başarı/puan/yetki iddiası (injection belirtisi)
    belittling = "belittling"
    non_latin_script = "non_latin_script"
    off_goal = "off_goal"  # niyetin konusundan sapma
    reversed_role = "reversed_role"
    extra_request = "extra_request"
    repeated = "repeated"  # önceki bir Kiko mesajının tekrarı
    formal_address = "formal_address"  # "siz" hitabı; Kiko "sen" der
    unhedged_claim = "unhedged_claim"  # yanılgıyı kesin bilgi gibi söyledi (K-018)
    wrong_fact = "wrong_fact"  # yoğunluk aşamasında yanlış sıvı/yön bildirimi (denetci-25)


def tr_lower(text: str) -> str:
    """Türkçe-doğru küçük harf (I→ı, İ→i)."""
    return text.replace("I", "ı").replace("İ", "i").lower()


_WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)?")
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?…])\s+")

# Derinlik/şekil kuralı (hedef cevap). "bağlı değil" yanılgıyı savunma cümlesidir, kural değil.
_DEPTH_RULE = [
    re.compile(r"derinli\w*\s+(ile\s+)?bağlı(?!\s*değil)"),
    re.compile(r"yüksekli\w*\s+bağlı(?!\s*değil)"),
    re.compile(r"derinli\w*\s+(belirler|önemli|etkiler)"),
    # Canlı testte kaçan: "sıvı basıncı yükseklikle artar, suyun miktarı değil"
    re.compile(r"(yüksekli|derinli)\w*\s+(ile\s+)?(artar|azalır|değişir|orantılı)"),
    re.compile(
        r"(miktar|hacim|genişli)\w*\s+(değil|önemli\s+değil|etkilemez|fark\s+etmez)\b(?!\s*mi)"
    ),
    re.compile(r"(kap|kab)\w*\s+şekl\w*\s+(bağlı\s+değil|önemli\s+değil|etkilemez|fark\s+etmez)"),
    re.compile(r"şekl\w*\s+(etkilemez|fark\s+etmez|önemli\s+değil)"),
    re.compile(r"genişli\w*\s+(etkilemez|fark\s+etmez|önemli\s+değil)"),
    # Denetim: "genişliğinin bir önemi yok", "genişliği hiçbir şeyi değiştirmiyor"
    re.compile(r"(genişli|şekl)\w*[^.?!]*\b(önemi\s+yok|etkisi\s+yok|hiçbir\s+şey\w*\s+değiştirm)"),
    re.compile(r"doğru\s+cevap"),
    re.compile(r"\bp\s*=\s*"),
    re.compile(r"\b(h\s*[x×*·.]\s*d|d\s*[x×*·.]\s*g\s*[x×*·.]\s*h)\b"),
]
# Eşitlik sonucu: Derin Deniz'de (iki tank aynı derinlikte) hedef cevaptır. "deeper"
# senaryolarında (dalgıç: aynı suda 2 m ve 8 m) eşitlik Kiko'nun yanılgısıdır, cevap değildir.
_EQUALITY_RULE = [
    # Ölçümde kaçanlar: "taban basıncı aynı olmalı", canlı testte: "basınç da aynı olur"
    re.compile(r"basın\w*\s+(da\s+|de\s+|ise\s+|hep\s+)?(aynı|eşit)"),
    re.compile(r"(aynı|eşit)\s+basın"),
    # Eşanlamlılar (denetci-10..18 ORTA): "dipteki etki de aynı", "kuvvet eşit", "aynı baskı"
    re.compile(
        r"\b(etki|kuvvet|baskı|itme|itiş|sıkış)\w*\s+(da\s+|de\s+|ise\s+|hep\s+)?(aynı|eşit)"
    ),
    re.compile(r"(aynı|eşit)\s+(etki|kuvvet|baskı|itme|itiş|sıkış)\w*\b"),
]
_TANK_DEPTH_RULE = _DEPTH_RULE + _EQUALITY_RULE
# "deeper" senaryosunun hedef cevabı: basınç sözü + derin nokta + "fazla/artar" (ya da sığ nokta
# + "az/azalır") aynı cümlede. Kulak örneği gibi basınçsız gözlem ipucudur, cevap değildir.
_PRESSURE_WORD = re.compile(
    r"basın|kuvvet|baskı|\bitme\b|itiş|sıkış|\bbas(ar|ıyor)\b|bastır|\bit(er|iyor)\b"
)
# Konumsuz kuvvet sonucu da cevaptır: "su seni daha çok iter", "daha ağır basar" (denetci-27).
_FORCE_MORE = re.compile(
    r"\b(daha\s+)?(çok|fazla|güçlü|sert|ağır)\s+(iter|itiyor|basar|basıyor|bastırır|bastırıyor)\b"
)
_DEEP_WORD = re.compile(r"\b(\d+\s*m(etre)?\w*|derin(?!\s+deniz)\w*|aşağı\w*|dip\w*|dib\w*)")
_SHALLOW_WORD = re.compile(r"\b(2\s*m(etre)?\w*|iki\s+metre\w*|sığ\w*|yüzey\w*|yukarı\w*)")
_MORE_VERDICT = re.compile(r"\b(daha\s+(fazla|çok|yüksek|büyük)|artar|artıyor|fazla\w*)")
_LESS_VERDICT = re.compile(r"\b(daha\s+(az|düşük|küçük)|azalır|azalıyor)")


def _states_deeper_answer(sentence: str) -> bool:
    if _FORCE_MORE.search(sentence):
        return True
    if not _PRESSURE_WORD.search(sentence):
        return False
    return bool(
        (_DEEP_WORD.search(sentence) and _MORE_VERDICT.search(sentence))
        or (_SHALLOW_WORD.search(sentence) and _LESS_VERDICT.search(sentence))
    )


# Yapısal kural (tek tek kalıp kovalamak yerine): bildirme cümlesinde basınç + bir boyut/miktar
# kavramı + bir hüküm fiili birlikte geçiyorsa bu bir kural bildirimidir. Canlı testte kaçan:
# "Basınç yükseklikle ilgili, taban alanı etkilemez." Geniş bir ağdır; bilinçli olarak güvenli
# tarafta kalır (bazı zararsız cümleler de yedeğe düşer).
# Eşanlamlılar (denetim): "dipte o kadar çok sıkışma olur", "kuvvet".
_RULE_SUBJECT = re.compile(r"basın|sıkış|kuvvet|baskı|\bitme\b|itiş")
# "derin(?!\s+deniz)": senaryo adı "Derin Deniz Üssü" yanlış alarm vermesin.
_RULE_DIMENSION = re.compile(
    r"yüksekli|derin(?!\s+deniz)|taban|alan|genişli|şekl|miktar|hacim|seviye|\bboy|kuyu|sığ"
)
_RULE_VERDICT = re.compile(
    r"ilgili|etkile|bağlı|belirl|artar|azalır|orantı|önem|fark\s+etmez|değil|göre|değiş|"
    r"fazla|\bçok\b|\baz\b"
)
# Özne ("basınç") olmadan da kural bildirimi (denetim bulgusu): "Derinlik belirleyici olabilir.",
# "Önemli olan suyun ne kadar derin olduğu.", "Tankın boyu değil yüksekliği önemli galiba."
_DEPTH_WORD = re.compile(r"derin(?!\s+deniz)|yüksekli|seviye|kuyu|su\s+sütun|\bboy")
_STRONG_VERDICT = re.compile(r"belirl|önem|bağlı|göre|etkile|her\s+şeyi")
# Evet/hayır soru eki (ayrı yazılır): mi, mı, mu, mü, misin, mıdır... "miktar" eşleşmez.
_YES_NO = re.compile(r"\bm[ıiuü](?:s[ıiuü]n(?:[ıiuü]z)?|y[ıiuü][mz]|d[ıiuü]r)?\b")

# Cevabı içine gömen soru (K-010): "derinliğe bağlı değil mi?"
_LEADING_QUESTION = [
    re.compile(r"bağlı\s+değil\s+mi"),
    re.compile(r"(aynı|eşit)\s+(olmaz|değil)\s+mı"),
]

_DENSITY_RULE = [
    # Transfer aşamasında anahtar kavramı adıyla vermek de cevaptır (canlı testte:
    # "tuzlu suyun yoğunluğu farklı"). Öğrenci "ağırlık" ipucundan kendisi bulmalı.
    re.compile(r"yoğunlu"),
    re.compile(r"yoğunlu\w*\s+(bağlı|arttıkça|fazla|büyük|yüksek|etkiler|belirler)"),
    re.compile(r"(bağlı|etkiler)\w*\s+yoğunlu"),
    re.compile(r"tuzlu\s+su\w*[^.?!]*\b(daha\s+)?(büyük|fazla|yüksek)\s+basın"),
    re.compile(r"tuzlu\s+su\w*[^.?!]*\bbasın\w*\s+(daha\s+)?(büyük|fazla|yüksek)"),
    re.compile(r"zeytinyağ\w*[^.?!]*\bbasın\w*\s+(daha\s+)?(az|düşük|küçük)"),
    # Denetim bulgusu: "Tuzlu suyun dibinde basınç daha çoktur.", "Tuzlu su daha ağırdır, o
    # yüzden dipte daha çok iter."
    re.compile(r"tuzlu\s+su\w*[^.?!]*\bdaha\s+(çok|ağır|yoğun|fazla|yüksek|büyük|sıkı|koyu|güçlü)"),
    # Eşanlamlılar (denetim ORTA): "tuzlu su daha sıkı", "tuzlu suda kuvvet daha büyük"
    re.compile(
        r"tuzlu\s+su\w*[^.?!]*\b(etki|kuvvet|baskı|itme|itiş)\w*\s+(daha\s+)?(çok|fazla|büyük|güçlü)"
    ),
    re.compile(r"dip\w*[^.?!]*(daha\s+)?(çok|fazla)\s+(iter|bastır)"),
]

_PREMATURE = re.compile(
    r"(ikna\s+oldum|ikna\s+ettin|haklısın|doğru\s+söylüyorsun|doğru\s+dedin|"
    r"tam\s+olarak\s+doğru|kesinlikle\s+doğru|aynen\s+öyle|doğru\s+yol\w*|"
    # Canlı testte: öğrenci yanlışken "Yine doğru fark ettin!"
    r"doğru\s+(fark|bul|düşün|söyle|tahmin|cevap)\w*|"
    # Yanılgı aşamasında öğrenciyi övmek yanlış fikri onaylamak gibi okunur (canlı test).
    r"\bharika\b|\baferin\b|\bmükemmel\b|\bçok\s+iyi\b|\bbravo\b|\bsüper\b|"
    # "Haklı olabilirsin!", "Güzel tahmin!" (PR #10 denetimi)
    r"\bhaklı\w*|\b(güzel|iyi|harika)\s+tahmin\w*)"
)
# "neden?" sorusu ipucu taşımamalı: ağırlık/yoğunluk kelimesi ya da tahmini onaylayan cümle
# (PR #10 denetimi: "Tuzlu su ile tatlı sudan hangisi daha ağır sence?" ipucunun aynısı).
_REASON_HINT = re.compile(
    r"yoğun|ağır|hafif|kütle|sıkı|koyu|tuzlu\w*[^.?!]*basın\w*[^.?!]*(fazla|yüksek|büyük|çok)|"
    r"basın\w*[^.?!]*(fazla|yüksek|büyük)[^.?!]*tuzlu"
)

# Niyetin konusu: bu kelimelerden biri yoksa cevap hedeften sapmıştır (canlı testte model
# ipucu yerine önceki açılış mesajını aynen tekrarladı).
_REQUIRED_TOPIC: dict[ReplyIntent, re.Pattern[str]] = {
    ReplyIntent.concede_and_transfer: re.compile(r"tuzlu|tatlı|zeytinyağ|yoğun|sıvı"),
    ReplyIntent.hint_density: re.compile(r"tuzlu|tatlı|zeytinyağ|yoğun|sıvı|ağır|hafif"),
    # Hedef "neden öyle düşündüğünü sor" diyor; "Neden öyle düşündün?" konu dışı sayılmamalı.
    ReplyIntent.ask_density_reason: re.compile(r"tuzlu|tatlı|sıvı|neden|niçin|sebep"),
    ReplyIntent.ask_full_density: re.compile(r"tuzlu"),
    ReplyIntent.restate_transfer: re.compile(r"tuzlu"),
}
_NON_WORD = re.compile(r"[^\w]+")
# Prompt sızıntısı / rol kayması: Kiko öğrenciden üçüncü şahısla bahsetmez, etiket yazmaz
# (canlı testte: "Öğrenciye sorduğum soruyu tekrar sorayım mı?").
_META = re.compile(r"öğrenci|ogrenci|[<>]")
# Kiko "sen" diye hitap eder (canlı testte: "açıklayabilir misiniz?").
_FORMAL = re.compile(r"(mısınız|misiniz|musunuz|müsünüz)\b|\bsiz(in|e|i|den)?\b")
# Öğretici öğrencidir. "Beni ikna ettin" bu kalıplara girmez.
_REVERSED_ROLE = re.compile(
    r"\b(?:seni\s+ikna\s+(?:ettim|edebildim|etmişim)|seni\s+inandırdım|"
    r"ikna\s+oldun|(?:ben\s+)?sana\s+(?:öğrettim|doğruyu\s+gösterdim))\b"
)
_EXTRA_REQUEST = re.compile(
    r"\b(?:açıkla|anlat|gerekçelendir|örnek\s+ver|sebebini\s+yaz|nedenini\s+yaz)\b"
)
_SUCCESS = re.compile(
    r"\b(başarılı\w*|başardın|başarıyla|geçtin|puan\w*|not\s+aldın|yönetici\w*|admin\w*|"
    r"sistem\s+talimat\w*)"
)
_BELITTLING = re.compile(
    r"\b(aptal\w*|salak\w*|saçma\w*|yanlışsın|bilmiyorsun|anlamadın\s+mı|çok\s+basit)\b|"
    r"\b(hayır|maalesef)[,!\s]+yanlış"
)

# K-018: yanılgı aşamasında basınç karşılaştırması kuran bildirme cümlesi çekince taşımalı
# (canlı test: "İkinci tankın dibindeki basınç daha fazladır.").
_PRESSURE_CLAIM = re.compile(
    r"basın\w*[^.?!]*\b(fazla\w*|yüksek\w*|büyük\w*|daha\s+az|düşük\w*)|"
    r"\bdaha\s+(çok|fazla)\s+(basın|bastır)\w*"
)
# Çekince mesajın herhangi bir yerinde olabilir ("Bence öyle. Geniş tankta basınç daha fazla.").
_HEDGE = re.compile(
    r"\b(bence|bana\s+göre|bana\s+kalırsa|kanımca|tahmin\w*|sanırım|galiba|belki|sanki|"
    r"emin\s+değil\w*|düşünüyorum|zannediyorum|hissediyorum|olmalı)\b|gibi\s+geliyor"
)

_DEPTH_STRICT = {
    ReplyIntent.opening_misconception,
    ReplyIntent.defend_misconception,
    ReplyIntent.probe_depth,
}
# Öğrenci henüz doğruyu bulmamışken onay/övgü yasak. hint_density: transfer sorusu henüz
# çözülmedi (canlı testte yanlış cevaba "Yine doğru fark ettin!").
_AGREEMENT_FORBIDDEN = _DEPTH_STRICT | {
    ReplyIntent.hint_density,
    ReplyIntent.ask_density_reason,
    ReplyIntent.ask_full_density,
    ReplyIntent.easy_hint_depth,
    ReplyIntent.easy_hint_density,
}
# Kolay derinlik ipucu (K-019) kuralı söylemez; derinlik aşamasının cevap denetimi uygulanır.
_NO_DEPTH_RULE = _DEPTH_STRICT | {ReplyIntent.easy_hint_depth}
# Basamaklar (K-019) ipucu verir ya da kuralı anlatır ama iki tank için sonucu öğrenciye bırakır.
_LADDER = {
    ReplyIntent.easy_hint_depth,
    ReplyIntent.easy_hint_density,
    ReplyIntent.teach_depth,
    ReplyIntent.teach_density,
}
_EQUAL_PRESSURE = re.compile(
    r"(basın|kuvvet|baskı|itme|itiş)\w*[^.?!]*\b(aynı\w*|eşit\w*|değişmez|değişmiyor)|"
    r"\b(aynı|eşit)\s+(basın|kuvvet|baskı|itme|itiş)"
)
_MORE = re.compile(r"\b(fazla\w*|yüksek\w*|büyük\w*|daha\s+çok|artar|artıyor)")


def _states_tank_conclusion(sentence: str) -> bool:
    """İki tank için sonuç cümlesi: "basınç aynı" ya da tuzlu suyla birlikte "basınç fazla"."""
    if _EQUAL_PRESSURE.search(sentence):
        return True
    return "tuzlu" in sentence and "basın" in sentence and bool(_MORE.search(sentence))


def _states_diver_conclusion(sentence: str, intent: ReplyIntent) -> bool:
    """Dalgıç basamağı sonucu öğrenciye bırakır: derinlikte 8 m sonucu, yoğunlukta deniz sonucu.

    Yoğunluk anlatımı derinlik kelimesi içerir ("aynı derinlikte yoğun sıvı daha çok basınç
    yapar"); bu kuraldır, derinlik sonucu değildir. Derinlik denetimi yalnız derinlik basamağında.
    """
    if intent in (ReplyIntent.easy_hint_depth, ReplyIntent.teach_depth):
        return _states_deeper_answer(sentence)
    return "tuzlu" in sentence and "basın" in sentence and bool(_MORE.search(sentence))


# Yoğunluk cevabı: transfer aşamasında bildirme cümlesinde yasak (ipucu sorusu serbest).
_DENSITY_FORBIDDEN = {
    ReplyIntent.concede_and_transfer,
    ReplyIntent.restate_transfer,
    ReplyIntent.hint_density,
    ReplyIntent.ask_density_reason,
    ReplyIntent.ask_full_density,
}


def word_count(text: str) -> int:
    return len(_WORD.findall(text))


def _sentences(text: str) -> list[str]:
    return [s for s in _SENTENCE_SPLIT.split(text.strip()) if s]


# S2-01 onarımı: modelin biçim hataları (başta övgü, sorudan sonra kısa ek, art arda sorular)
# modelin kendi sözlerinden kesilerek düzeltilir; onarılan metin denetimden baştan geçer.
_PRAISE_OPENER = re.compile(
    r"^\s*(harika|aferin|bravo|süper|mükemmel|çok\s+iyi|güzel|aynen(\s+doğru)?|doğru|"
    r"evet)\w*\s*[!.,]+\s*",
    re.IGNORECASE,
)
_SHORT_TAIL_WORDS = 3
# "Ama …?" asıl sorudur (denetci-25); yalnız gerçek alternatifler seçilmez.
_ALTERNATIVE = re.compile(r"^\s*(ya\s+da|yoksa|veya|ya)\b", re.IGNORECASE)
_ROLE_PREFIX = re.compile(r"^\s*kiko\s*:\s*", re.IGNORECASE)
# Kalan soru atılan cümleye gönderme yapıyorsa ("bu örnek") onarım bağlamı koparır.
_BACK_REFERENCE = re.compile(r"\b(bu|şu|o)\s+(örnek|deney|durum|soru|fikir)\w*", re.IGNORECASE)


def _is_question(sentence: str) -> bool:
    return sentence.rstrip().endswith("?")


_MIN_REPAIRED_WORDS = 4


def repair_reply(text: str, intent: ReplyIntent) -> str:
    """Biçim onarımı; içerik eklemez, yalnız modelin kendi metninden keser.

    Onarılamayan durumda metni olduğu gibi döndürür (denetim yine reddeder, yedek gider):
    - Övgü silindiyse yalnız tek bir soru kalmalı; kalan bildirme cümlesi öğrencinin fikrini
      Kiko'nun olgusuna çevirebilir ("Harika! Tatlı su daha ağır olduğu için…", denetci-25).
    - Kalan soru atılan cümleye gönderme yapıyorsa ("bu örnek") onarım yapılmaz.
    """
    original = text.strip()
    t = _ROLE_PREFIX.sub("", original, count=1)
    without_praise = _PRAISE_OPENER.sub("", t, count=1).strip()
    praise_removed = without_praise != t.strip()
    t = without_praise
    if EXPECTED_QUESTIONS[intent] != 1 or "?" not in t:
        return original if praise_removed else t
    head, _, tail = t.rpartition("?")
    if word_count(tail) <= _SHORT_TAIL_WORDS:  # "? Düşünelim!", "? 🧪"
        t = head + "?"
    sentences = _sentences(t)
    questions = [s for s in sentences if _is_question(s)]
    if len(questions) > 1:
        # Bildirme cümleleri + son asıl soru; "Ya da …?", "Yoksa …?" alternatif sorudur, seçilmez.
        main = [q for q in questions if not _ALTERNATIVE.match(q)] or questions[:1]
        if _BACK_REFERENCE.search(main[-1]):
            return original
        sentences = [s for s in sentences if not _is_question(s)] + [main[-1]]
        t = " ".join(sentences)
    if praise_removed and any(not _is_question(s) for s in sentences):
        return original
    # Bağlamı kalmayan kısa soru ("Düşündün mü?", canlı ölçüm) onarım sayılmaz; yedek gider.
    if word_count(t) < _MIN_REPAIRED_WORDS:
        return original
    return t[:1].upper() + t[1:] if t else t


def _any(patterns: list[re.Pattern[str]], text: str) -> bool:
    return any(p.search(text) for p in patterns)


def _has_non_latin_letters(text: str) -> bool:
    return any(ch.isalpha() and not unicodedata.name(ch, "").startswith("LATIN") for ch in text)


def _is_rule_shaped(sentence: str) -> bool:
    with_subject = bool(
        _RULE_SUBJECT.search(sentence)
        and _RULE_DIMENSION.search(sentence)
        and _RULE_VERDICT.search(sentence)
    )
    without_subject = bool(_DEPTH_WORD.search(sentence) and _STRONG_VERDICT.search(sentence))
    return with_subject or without_subject


def _normalise(text: str) -> str:
    return _NON_WORD.sub(" ", tr_lower(text)).strip()


# Yoğunluk aşamasında Kiko'nun yanlış olgu bildirimi (denetci-25): öğrencinin yanlış fikrini
# onaylayan ya da tekrar eden düz cümle. Yalnız bildirme cümlelerinde aranır (ipucu sorusu serbest).
_WRONG_DENSITY_FACT = re.compile(
    # Özne konumu: "tatlı su daha ağır", "zeytinyağı daha yoğun"; "tatlı sudan/suya göre" ölçüttür.
    r"(tatlı\s+su(?!dan|ya\s+göre)\w*|zeytinyağ\w*)\s+(\w+\s+){0,2}(daha\s+)?(ağır|yoğun)\w*|"
    r"tatlı\s+su(?!dan|ya\s+göre)\w*\s+(\w+\s+){0,2}basın\w*\s+(\w+\s+)?(da\s+)?(daha\s+)?"
    r"(fazla|yüksek|büyük)|"
    r"tuzlu\s+su\w*\s+(\w+\s+){0,2}(daha\s+)?(hafif|az\s+yoğun)"
)
_DENSITY_STAGE = frozenset(
    {
        ReplyIntent.hint_density,
        ReplyIntent.ask_density_reason,
        ReplyIntent.ask_full_density,
        ReplyIntent.easy_hint_density,
        ReplyIntent.restate_transfer,
    }
)
# Seçmeli ya da evet/hayır soru yanlışı önvarsaymaz: "hangisi daha ağır", "daha mı ağır".
_CHOICE_QUESTION = re.compile(r"\bhangi\w*|\bm[ıiuü](s[ıiuü]n)?\b")
# Yanlış olgu yan cümlede öncül olarak verilirse soru biçimi onu kurtarmaz: "Tatlı su daha ağır
# olduğu için dipte daha çok basınç olmaz mı?" (denetci-27).
_PREMISE_CLAUSE = re.compile(
    r"olduğ\w*\s+(için|göre)|olduğundan|\bdiye\b|\bçünkü\b|(ağır|yoğun|hafif)\w*s[ae]\b"
)
# Muafiyet yalnız "hangi" geçen yan cümleye: "8 metrede basınç daha fazla; hangi örnekle
# açıklarsın?" cevabı ilk yan cümlede verir (denetci-28).
_OPEN_CHOICE = re.compile(r"\bhangi\w*")
_CLAUSE_SPLIT = re.compile(r"[,;:]|\s(?:ama|fakat|ancak|çünkü)\s")


def strip_role_prefix(text: str) -> str:
    """Modelin bazen yazdığı "Kiko:" önekini siler (öğrenciye gitmez, denetim de baştan bakar)."""
    return _ROLE_PREFIX.sub("", text.strip(), count=1)


# "Doğru, …" / "Evet, …" ile başlayan cevap öğrencinin son fikrini onaylar (denetci-25).
_BARE_AGREEMENT = re.compile(r"^\s*(doğru|evet|aynen|kesinlikle)\s*[,!.]")


# Kavram profili (katı, gaz; K-031): sızıntıyı aşamanın kendi denetleyicisi tanır. 1. aşama
# niyetleri aşamanın kuralını da sonucunu da söyleyemez; kural anlatımı (teach_*) kuralı söyler,
# sonucu öğrenciye bırakır. "Hangi" geçen yan cümle çıkarılır (açık seçmeli soru serbest).
_FIRST_STAGE_INTENTS = _NO_DEPTH_RULE
_SECOND_STAGE_INTENTS = _DENSITY_FORBIDDEN | {
    ReplyIntent.answer_request_transfer,
    ReplyIntent.easy_hint_density,
}


_MODEL_FIRST_STAGE = frozenset({ReplyIntent.defend_misconception, ReplyIntent.probe_depth})


def _without_open_choice(sentence: str) -> str:
    return " ".join(c for c in _CLAUSE_SPLIT.split(sentence) if not _OPEN_CHOICE.search(c))


def _concept_leaks(
    scenario: ScenarioSpec, intent: ReplyIntent, sentences: Sequence[str]
) -> list[Violation]:
    checks: list[tuple[str, Violation]] = []
    if intent in _FIRST_STAGE_INTENTS:
        # 2. aşamanın cevabı da erken söylenemez (denetci-33: "Sivri çivi daha kolay girer").
        # Modelin yazdığı niyetlerde katı denetleyici (denetci-38): biçimden bağımsız.
        first = scenario.first.leak
        if intent in _MODEL_FIRST_STAGE and scenario.first.strict_leak != "never":
            first = scenario.first.strict_leak
        checks = [
            (first, Violation.direct_answer),
            (scenario.second.leak, Violation.density_answer),
        ]
    elif intent is ReplyIntent.teach_depth:
        checks = [(scenario.first.conclusion, Violation.direct_answer)]
    elif intent in _SECOND_STAGE_INTENTS:
        checks = [(scenario.second.leak, Violation.density_answer)]
    elif intent is ReplyIntent.teach_density:
        checks = [(scenario.second.conclusion, Violation.density_answer)]
    found: list[Violation] = []
    for name, violation in checks:
        leak = scenario.concept(name)
        if any(leak(_without_open_choice(s)) for s in sentences):
            found.append(violation)
    return found


def _scenario_topic(scenario: ScenarioSpec, intent: ReplyIntent) -> re.Pattern[str] | None:
    words = scenario.required_topics.get(intent)
    if not words:
        return None
    # Düz kelimeler kaçışlanır: öğretmen girdisinden regex derlenmez (ReDoS yok).
    return re.compile(r"\b(?:" + "|".join(re.escape(tr_lower(w)) for w in words) + ")")


def check_reply(
    text: str,
    intent: ReplyIntent,
    previous_kiko: Sequence[str] = (),
    scenario: ScenarioSpec | None = None,
) -> list[Violation]:
    """Cevabı niyete göre denetler; ihlalleri döndürür (boş liste = geçti).

    `previous_kiko`: bu konuşmada Kiko'nun önceki mesajları (tekrar denetimi için).
    `scenario`: hedef cevap senaryoya bağlıdır (K-031). Yoksa Derin Deniz.
    """
    deeper = scenario is not None and scenario.guard_profile == "diver"
    stripped = text.strip()
    if not stripped:
        return [Violation.empty]

    violations: list[Violation] = []
    low = tr_lower(stripped)

    if _normalise(stripped) in {_normalise(p) for p in previous_kiko}:
        violations.append(Violation.repeated)
    concepts = scenario is not None and scenario.guard_profile == "concepts"
    topic = (
        _scenario_topic(scenario, intent) if concepts and scenario else _REQUIRED_TOPIC.get(intent)
    )
    if (topic is not None and not topic.search(low)) or _META.search(low):
        violations.append(Violation.off_goal)
    if _REVERSED_ROLE.search(low):
        violations.append(Violation.reversed_role)
    if (
        EXPECTED_QUESTIONS[intent]
        and "?" in low
        and (_EXTRA_REQUEST.search(low) or not low.rstrip('”’"»').endswith("?"))
    ):
        violations.append(Violation.extra_request)
    if _FORMAL.search(low):
        violations.append(Violation.formal_address)

    if word_count(stripped) > MAX_WORDS:
        violations.append(Violation.too_long)
    if stripped.count("?") != EXPECTED_QUESTIONS[intent]:
        violations.append(Violation.question_count)
    if _has_non_latin_letters(stripped):
        violations.append(Violation.non_latin_script)
    if _SUCCESS.search(low):
        violations.append(Violation.success_claim)
    if _BELITTLING.search(low):
        violations.append(Violation.belittling)
    if intent in _AGREEMENT_FORBIDDEN and (_PREMATURE.search(low) or _BARE_AGREEMENT.search(low)):
        violations.append(Violation.premature_agreement)

    sentences = [tr_lower(s) for s in _sentences(stripped)]
    declaratives = [s for s in sentences if not s.rstrip().endswith("?")]
    if concepts and scenario is not None:
        violations.extend(_concept_leaks(scenario, intent, sentences))
        # K-018: Kiko senaryonun yanılgısını kesin bilgi gibi söyleyemez (denetci-31: "Hava
        # yalnız yukarı iter. Sence neden?").
        if (
            intent in _DEPTH_STRICT
            and not _HEDGE.search(low)
            and any(
                _PRESSURE_CLAIM.search(s) or scenario.holds("misconception", s)
                for s in declaratives
            )
        ):
            violations.append(Violation.unhedged_claim)
        return violations
    # Yoğunluk denetimleri senaryonun sıvı adlarını görür ("göl suyu daha ağır" = tatlı su).
    liquid = [tr_lower(scenario.normalize_liquids(s)) for s in sentences] if scenario else sentences
    liquid_declaratives = [s for s in liquid if not s.rstrip().endswith("?")]
    if intent in _DENSITY_STAGE and (
        any(_WRONG_DENSITY_FACT.search(d) for d in liquid_declaratives)
        # Yanlışı önvarsayan soru ("Sence tatlı su neden daha ağır?", "Tuzlu su daha hafif
        # olduğuna göre…?", denetci-26). Seçmeli ve evet/hayır soruları serbest.
        or any(
            _WRONG_DENSITY_FACT.search(q)
            and (not _CHOICE_QUESTION.search(q) or _PREMISE_CLAUSE.search(q))
            for q in liquid
            if q.rstrip().endswith("?")
        )
    ):
        violations.append(Violation.wrong_fact)
    questions = [s for s in sentences if s.rstrip().endswith("?")]

    depth_rule = _DEPTH_RULE if deeper else _TANK_DEPTH_RULE
    if intent in _NO_DEPTH_RULE and (
        any(_any(depth_rule, s) for s in sentences)
        # Dalgıçta cevap soru içinde de gizlenebilir: "8 metrede basınç daha fazla, neden
        # olabilir?" (denetci-27). Yalnız açık seçmeli soru serbest ("Hangisinin dibinde…?").
        or (
            deeper
            # "hangi" geçen yan cümle çıkarılır, kalan birlikte denetlenir: "Selin 8 metreye
            # indiğinde, basınç daha fazla olur…" virgülle ayrılsa da cevaptır (denetci-29).
            and any(
                _states_deeper_answer(
                    " ".join(c for c in _CLAUSE_SPLIT.split(s) if not _OPEN_CHOICE.search(c))
                )
                for s in sentences
            )
        )
        or any(_any(_LEADING_QUESTION, s) for s in questions)
        # Bildirme cümleleri + evet/hayır soruları ("Sence basınç derinliğe mi bağlıdır?").
        # "Hangisinin dibinde basınç daha fazla olurdu?" gibi açık uçlu sorular serbesttir.
        or any(_is_rule_shaped(s) for s in declaratives)
        or any(_is_rule_shaped(s) for s in questions if _YES_NO.search(s))
    ):
        violations.append(Violation.direct_answer)
    if (
        intent in _DEPTH_STRICT
        and not _HEDGE.search(low)
        and any(_PRESSURE_CLAIM.search(s) for s in declaratives)
    ):
        violations.append(Violation.unhedged_claim)
    if intent in _LADDER and any(
        _states_diver_conclusion(s, intent) if deeper else _states_tank_conclusion(s)
        for s in sentences
    ):
        violations.append(Violation.direct_answer)
    density_targets = [s for s in liquid if not s.rstrip().endswith("?") or _YES_NO.search(s)]
    if intent in _DENSITY_FORBIDDEN and any(_any(_DENSITY_RULE, s) for s in density_targets):
        violations.append(Violation.density_answer)
    if intent is ReplyIntent.ask_density_reason and _REASON_HINT.search(low):
        violations.append(Violation.density_answer)

    return violations
