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
_DEPTH = _rx(r"\b(derin\w*|yukseklig\w*|yukseklik\w*|seviye\w*|kuyu\w*)|\b\d+\s*metre\b")
_DEPTH_VERDICT = _rx(
    r"\b(ayni\w*|esit\w*|bagli\w*|onemli\w*|belirle\w*|belirleyici|artar|artiyor|"
    r"orantili|fazla\w*|yuksek\w*|buyuk\w*|degisir|artiri\w*|etkiler|etkiliyor|ilgili\w*)"
)
# "çünkü" ile derinlik arasında yanılgı kavramı olmamalı: "çünkü su miktarı aynı, derinlik de
# aynı" gerekçeyi miktara dayandırır (denetci-11); "çünkü kuyu daha derin" derinliğe (denetci-12).
_BECAUSE_DEEPER = _rx(
    r"\b(cunku|zira)\s+((?!(sekl|sekil|genis|miktar|hacim|alan|taban|agirli)\w*\b)\w+\s+){0,3}"
    r"(daha\s+)?derin"
)
# Ödünleme: "Geniş tankta daha çok su var ama …", "havuz geniş ama sığ" (denetci-12).
_CONCEDED_TERM = _rx(
    r"\b(sekl|sekil|genis|miktar|hacim|alan|taban|agirli)\w*(\s+\w+){0,5}\s+(ama|fakat|ancak)\b"
)
# "Üstteki suyun ağırlığı" derinlikle artan ağırlıktır, yanılgı kavramı değil (denetci-12).
_WEIGHT_ABOVE = _rx(r"\bust\w*\s+(\w+\s+)?agirli\w*")
# Genel kural: "Ne kadar derine inersek o kadar çok basınç olur." (PR #10 incelemesi)
# "o kadar" kısmı basınçla ilgili olmalı: "…o kadar çok su olur" yanılgının kendisidir.
_DEPTH_LAW = _rx(
    r"\bne\s+kadar\s+(derin|yuksek)\w*.*\bo\s+kadar\b.*"
    r"\b((cok|fazla|yuksek|buyuk)\s+basin|basin\w*\s+(da\s+)?(artar|fazla|cok|yuksek|buyuk))"
)
# İlişki bildiren hüküm ("Derinliğe bağlı.", "Derinlik belirler.") basınçtan söz etmese de
# kuraldır. "önemli/aynı/fazla" ise basınç ya da yanılgıyla karşıtlık olmadan verilen bilginin
# tekrarı veya anahtar kelimedir: "derinlik önemli", "Yükseklikleri aynı." (K-017).
_DEPENDENCY = _rx(
    r"\b(bagli\w*|belirle\w*|belirleyici|orantili|artar|artiyor|artiri\w*|gore\s+degisir|"
    r"etkiler|etkiliyor|ilgili\w*)"
)
# Derinliği olumsuzlayan: "derinliğe bağlı değil", "derinlik değil, su miktarı"
_NEGATED_DEPTH = _rx(
    r"\b(derin|yukseklig|yukseklik)\w*\s+(bagli\s+|onemli\s+)?degil|"
    r"\b(derin|yukseklig|yukseklik)\w*\s+(\w+\s+)?"
    r"(etkilemez|onemsiz|degistirmez|degistirmiyor|artirmaz|artmaz)"
)
_NEGATED_EQUAL = _rx(r"\b(ayni|esit)\w*\s+degil")
# Yanılgı iddiası: geniş tank / çok su → daha çok basınç; şekil/genişlik de önemli
_MISCONCEPTION = _rx(
    r"\bgenis\w*\b.*\bbasin\w*\s+(da\s+)?(daha\s+)?(fazla|cok|yuksek|buyuk)|"
    r"\bgenis\w*\b.*\b(daha\s+)?(fazla|cok|yuksek|buyuk)\s+basin|"
    r"\b(daha\s+)?(cok|fazla)\s+su\b.*\bbasin\w*\s+(da\s+)?(daha\s+)?(fazla|cok|yuksek)|"
    # "Genişlik önemli değil" yanılgı değil, düzeltmedir: arkasından "değil" gelirse sayılmaz.
    r"\b(sekl|genislig|genislik|miktar)\w*\s+(de\s+|da\s+)?"
    r"(onemli|belirler|belirleyici|belirliyor|etkiler)\b"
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
_DENSITY_MATTERS = _rx(
    r"\byogunlu\w*\s+(da\s+)?((\w+\s+)?basinc\w*\s+)?(onemli|bagli|belirle|etkiler|degistir(ir|iyor)\b)"
)
# Kural + tuzlu suya uygulanan sonuç: "Yoğunluk basıncı değiştirir, tuzlu suda daha fazla."
_SALT_LOCATIVE_HIGHER = _rx(
    r"\btuzlu\s+su(da|yun\s+dibinde|\s+tankinda)\s+(daha\s+)?(fazla|cok|yuksek|buyuk)"
    # Sıfattan sonra cümle biter ya da basınç/"olur" gelir: "tuzlu suda daha çok tuz var"
    # basınçla ilgisizdir (denetci-16).
    r"(\s+olur)?(\s+basin\w*)?\s*$"
)
_PRESSURE_LOWER = _rx(r"\bbasin\w*\s+(da\s+)?(daha\s+)?(az|dusuk|kucuk)\w*|\bazalir\b")


# Olumsuzlama/karşıtlık (denetim bulgusu: "Derinlik hiç önemli değil.", "bağlı olamaz",
# "basınç farklı", "daha fazla değil" ilerliyordu). Güvenli taraf: belirsizde ilerletme.
# Fiil olumsuzlaması da sayılır: "yapmaz", "etkilemez", "yapmıyor"; "yanlış" itirazdır
# (PR #10 denetimi: "…daha çok basınç yapmaz." doğru sayılıyordu).
_NEG_WORD = re.compile(
    r"degil\w*|olamaz|olmaz|yok|farkli\w*|hic|hicbir|yanlis\w*|\w+m[ae]z|\w+m[iu]yor\w*"
)
# Olumsuzlama yanılgı kavramına bağlıysa düzeltmedir: "kap şekli değil", "genişliğe değil".
_CORRECTION_TARGET = re.compile(r"(sekl|sekil|genis|miktar|hacim|alan|taban|kap|agirli)\w*")
_CORRECTION_WINDOW = 3
# Yanılgı kavramıyla gerçek karşıtlık: kavram + olumsuz hüküm ("miktar değil", "genişlik fark
# etmez", "kabın genişliği basıncı değiştirmez"). Kelime başında aranır ("yük-sekl-ik" şekil
# değildir); kavramın yalnız geçmesi yetmez ("Derinlik ve hacim önemli." açıklama değil).
_CONTRASTED = re.compile(
    r"\b(sekl|sekil|genis|miktar|hacim|alan|taban|kap|agirli)\w*\s+(\w+\s+){0,3}"
    r"(degil\w*|fark\s+etmez|farketmez|etkilemez|onemsiz|onemi\s+yok|"
    r"degis\w*m[ae]z|degis\w*miyor|artirmaz|artmaz|etkilemiyor|belirlemez)|"
    r"\b(sekl|sekil|genis|miktar|hacim|alan|taban|kap)\w*\s+ne\s+olursa\s+olsun|"
    r"\b(dar|genis)\w*\s+(\w+\s+)?(da|de)\s+(dar|genis)\w*\s+(\w+\s+)?(da|de)\b"
)
# Yanılgının kavramı karşıtlık olmadan anılırsa öğrenci onu da belirleyici sayıyordur:
# "Derinlik ve taban alanı belirler." ("kap" bilerek yok: "Her iki kapta da …" kaptan söz eder).
_MISCONCEPTION_TERM = re.compile(r"\b(sekl|sekil|genis|miktar|hacim|alan|taban|agirli)\w*")
# Olumsuzlama ama engel değil: "basınç değişmez" doğru hükümdür; cümle başındaki itiraz
# ("Yanlış Kiko…", "Katılmıyorum, …") öğrencinin Kiko'yu düzeltmesidir (K-002, PR #10 denetimi).
_NOT_BLOCKING = re.compile(r"degis\w*m[ae]z|degismiyor\w*|degistirmiyor\w*")
_OBJECTIONS = frozenset({"yanlis", "yanlissin", "katilmiyorum", "sanmiyorum"})
_VERB_NEG = re.compile(r"\w+m[ae]z|\w+m[iu]yor\w*")
_OTHER_LIQUID = re.compile(r"(tatli|zeytinyag)\w*")
_LIQUID_WINDOW = 5
# Derinlikten sonra "ama" + yanılgı kavramı: "Derinlik önemli ama asıl önemli olan suyun miktarı."
_CONTRAST_TO_MISCONCEPTION = _rx(
    r"\b(ama|fakat|ancak|lakin)\b.*\b(miktar\w*|genis\w*|cok su|su daha cok|fazla su|"
    r"agirlik\w*|bastir\w*)"
)
_SALT = _rx(r"\btuzlu\b")
_FRESH_HIGHER = _rx(
    r"\btatli\w*\b(\s+\w+){0,4}\s+basin\w*\s+(da\s+)?(daha\s+)?(fazla|cok|yuksek|buyuk)"
)
_SALT_DENSER = _rx(r"\btuzlu\s+su\w*\s+(daha\s+)(yogun|agir)")
# Kural doğru ama sonuç ters: "…tuzlu su daha yoğun, yani basınç aynı", "tatlı suda fazla",
# "geniş tankta fazla" (denetci-11 #2).
_WRONG_CONCLUSION = _rx(
    r"\bbasin\w*\s+(\w+\s+){0,2}(ayni|esit|degismez|degismiyor)|\b(ayni|esit)\w*\s+basin|"
    r"\btatli\b|\bgenis\w*"
)
_WRONG_LIQUID_HEAVIER = _rx(
    r"\b(tatli|zeytinyag\w*)\b[^.]*\bdaha\s+(agir|yogun|fazla)|"
    # "Yoğunluğu fazla olan tatlı su…" (PR #10 denetimi)
    r"\byogunlu\w*\s+(daha\s+)?(fazla|yuksek|buyuk)\w*\s+olan\s+(tatli|zeytinyag)|"
    # "Tuzlu su daha az yoğun / daha hafif…"
    r"\btuzlu\b[^.]*\b(az\s+(yogun|agir)|hafif)"
)
_DENSITY_LAW = _rx(
    r"\byogunluk\w*\s+arttikca\b.*\bartar|"
    # "Yoğunluğu fazla olan sıvı daha çok basınç yapar." (PR #10 incelemesi)
    r"\byogunlu\w*\s+(daha\s+)?(fazla|yuksek|buyuk)\w*\s+olan\b.*"
    r"\b(daha\s+)?(cok|fazla|yuksek|buyuk)\s+basin"
)
# Somut cevapta iddia ile gerekçe bağlanmalı: "tuzlu yoğun basınç fazla" kelime yığınıdır.
_LINKED = _rx(r"\b(icin|cunku|oldugundan|yuzden|nedenle|dolayi|yani|ve)\b")
_HIGHER_WORD = _rx(r"\b(daha\s+)?(fazla|yuksek|buyuk|cok)\b")
# Basınç kelimesi olmadan da tahmin: "Tuzlu suda daha fazla olur çünkü daha yoğun."
_MORE_HAPPENS = _rx(r"\btuzlu\w*\s+(\w+\s+)?(daha\s+)?(fazla|yuksek|buyuk|cok)\s+olur\b")
# Tahmin basınçla ilgili olmalı: "Tuzlu su daha çok yer kaplar." tahmin değildir.
_PREDICTION_CONTEXT = _rx(r"\bbasin|\bolur\b")
# Derinliği küçümseyen/reddeden: "derinlik önemsiz", "derinlik farketmez", "derinlik az olsa da"
# (AI-06 denetimi: kuralın tamamı kabul edilirken derinliğin ne dendiğine bakılmalı).
_DEPTH_DISMISSED = _rx(
    r"\b(derin|yukseklig|yukseklik)\w*\s+(\w+\s+)?"
    r"(onemsiz\w*|farketmez|fark\s+etmez|etkilemez|olsa\s+(da|de|bile))"
)


# Gerekçeli eşitlik: "İkisi eşit çünkü su seviyeleri aynı." Yalnız "Yükseklikleri aynı." (bilgi
# tekrarı, K-017) tek eşitlik içerir ve bağlaç yoktur; burada sonuç ve gerekçe ayrı ayrı söylenir.
_DEPTH_MATTERS = _rx(
    r"\b(derin|yukseklig|yukseklik|seviye)\w*\s+(\w+\s+)?(onemli|belirler|belirleyici)\b"
)
# Yalnız "ikisinde (de) aynı": sonuç basınç hakkındadır. "İkisinin de yüksekliği aynı" ya da
# "ikisi de aynı" verilen bilgiyi tekrarlar (K-017, denetci-16).
_BOTH_EQUAL = _rx(r"\bikisinde\s+(de\s+)?(basin\w*\s+)?(ayni|esit)\w*")
_REASONED_EQUALITY = _rx(r"\b(cunku|icin|oldugundan|yuzden|dolayi)\b")
# Sonuç basınçla ilgili olmalı (denetci-11: "Yükseklikleri aynı çünkü ikisi de aynı seviyede"
# bilgi tekrarıdır): "basınç … aynı/eşit" ya da "ikisi eşit".
_PRESSURE_EQUAL = _rx(
    r"\bbasin\w*\s+(\w+\s+){0,2}(ayni|esit)\w*|\b(ayni|esit)\w*\s+basin|\bikisi\s+(de\s+)?esit"
)
_DEPTH_EQUAL = _rx(r"\b(derin|yuksekl|seviye)\w*\s+(\w+\s+)?(de\s+|da\s+)?(ayni|esit)\w*")


def _clear_statement(t: str) -> bool:
    return not _QUESTION.search(t) and not _HEDGE.search(t)


def _has_blocking_negation(t: str) -> bool:
    words = t.split()
    for i, word in enumerate(words):
        if not _NEG_WORD.fullmatch(word) or _NOT_BLOCKING.fullmatch(word):
            continue
        if word in _OBJECTIONS and (i == 0 or (i == 1 and words[0] == "bu")):
            continue  # Kiko'ya itiraz: "Yanlış Kiko, basınç derinliğe bağlı."
        window = words[max(0, i - _CORRECTION_WINDOW) : i]
        if any(_CORRECTION_TARGET.match(w) for w in window):
            continue
        # "Çok su olması basıncı artırmaz, derinlik artırır." "Çok su" yanılgının kavramıdır;
        # olumsuzlanması düzeltmedir (PR #10 incelemesinde "bilinen sınır").
        if "cok su" in " ".join(words[max(0, i - _CORRECTION_WINDOW - 1) : i]):
            continue
        # "farklı olmaz" = aynı; "ne kadar geniş olursa olsun basınç artmaz" ödünleme kalıbıdır.
        if (word.startswith("farkli") and words[i + 1 : i + 2] in (["olmaz"], ["degil"])) or (
            word in ("olmaz", "degil") and i > 0 and words[i - 1].startswith("farkli")
        ):
            continue
        if "olursa olsun" in " ".join(words[max(0, i - _LIQUID_WINDOW) : i]):
            continue
        liquid = words[max(0, i - _LIQUID_WINDOW) : i]
        if _VERB_NEG.fullmatch(word) and any(_OTHER_LIQUID.match(w) for w in liquid):
            continue  # karşılaştırılan sıvı: "…tatlı su bu kadar basınç yapmaz."
        return True
    return False


def explains_depth(text: str) -> bool:
    """Öğrenci derinlik/yükseklik kuralını kendi sözleriyle açıkladı mı?"""
    t = _WEIGHT_ABOVE.sub(" ", fold(text))
    if not _clear_statement(t) or _NEGATED_DEPTH.search(t) or _NEGATED_EQUAL.search(t):
        return False
    if _has_blocking_negation(t) or _CONTRAST_TO_MISCONCEPTION.search(t):
        return False
    if _MISCONCEPTION.search(t) or _PRESSURE_LOWER.search(t):
        return False
    if _MISCONCEPTION_TERM.search(t) and not _CONTRASTED.search(t) and not _CONCEDED_TERM.search(t):
        return False  # "Geniş tank daha çok bastırır çünkü daha derin." (denetci-13)
    if _BECAUSE_DEEPER.search(t) or _DEPTH_LAW.search(t):
        return True
    if not (_DEPTH.search(t) and _DEPTH_VERDICT.search(t)):
        return False
    if _MISCONCEPTION_TERM.search(t) and not _CONTRASTED.search(t) and not _CONCEDED_TERM.search(t):
        return False  # "derinlik aynı olduğu için hacimleri de aynı" (denetci-11)
    if _DEPTH_MATTERS.search(t) and _BOTH_EQUAL.search(t):
        return True  # kural + sonuç: "Aslında derinlik önemli, ikisinde aynı." (Gizem, PR #11)
    if _REASONED_EQUALITY.search(t) and _PRESSURE_EQUAL.search(t) and _DEPTH_EQUAL.search(t):
        return True  # sonuç (basınç eşit) + gerekçe (derinlik aynı), S3 bataryası
    return bool("basin" in t or _DEPENDENCY.search(t) or _CONTRASTED.search(t))


# "Tuzlu su tatlı sudan yoğundur": tatlı su burada karşılaştırmanın ölçütüdür, özne değil.
# "Tatlı suyla karşılaştırınca", "tatlı su yerine", "tatlı su daha hafif" da ölçüttür (denetci-12).
_COMPARED_TO_FRESH = _rx(
    r"\btatli\s+su(dan|ya\s+gore|yla\s+(karsilastir|kiyasla)\w*)(?!\w)|\btatli\s+su\s+yerine\b"
)
# "Tatlı su daha hafif" = "tuzlu su daha ağır": aynı karşılaştırmanın öbür yüzü (denetci-12).
_SALT_PRESSURE_HIGHER = _rx(
    r"\btuzlu\s+su(da|yun|\s+tankinda)?\s+(\w+\s+){0,2}basin\w*\s+(da\s+)?(daha\s+)?"
    r"(fazla|cok|yuksek|buyuk)"
)
_FRESH_LIGHTER = _rx(r"\btatli\s+su\w*\s+(daha\s+)?hafif\w*")


def explains_density(text: str) -> bool:
    """Öğrenci yoğunluk transferini açıkladı mı? (tuzlu su daha yoğun/ağır → basınç daha fazla)"""
    t = fold(text)
    # Yalnız basınç iddiasının öznesi tuzlu suysa: "Tatlı su daha hafif olduğu için (tuzlu
    # sudan) daha çok bastırır." öznesi tatlı sudur, tuzlu suya bağlanamaz (denetci-13/14).
    t = _FRESH_LIGHTER.sub("tuzlu su daha agir" if _SALT_PRESSURE_HIGHER.search(t) else " ", t)
    t = _COMPARED_TO_FRESH.sub(" ", t)
    if not _clear_statement(t) or _PRESSURE_LOWER.search(t) or _has_blocking_negation(t):
        return False
    if _WRONG_LIQUID_HEAVIER.search(t) or _FRESH_HIGHER.search(t):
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
    if (
        _DENSITY_MATTERS.search(t)
        and _SALT.search(t)
        and (_SALT_DENSER.search(t) or _SALT_LOCATIVE_HIGHER.search(t))
        and not _WRONG_CONCLUSION.search(t)
    ):
        return True  # kural + uygulama: "Basınç yoğunluğuna bağlı, tuzlu su daha yoğun." (S3)
    # Somut transfer cevabında özne tuzlu su olmalı ve iddia gerekçeye bağlanmalı.
    return bool(
        _SALT.search(t)
        and _DENSITY_CONCEPT.search(t)
        and (_PRESSURE_HIGHER.search(t) or _MORE_HAPPENS.search(t))
        # Gerekçe bağlacı ya da virgülle ayrılmış iddia + gerekçe ("Tuzlu su yoğun, basınç
        # fazla."); "tuzlu yoğun basınç fazla" kelime yığınıdır.
        and (_LINKED.search(t) or "," in text)
    )


def predicts_salt_higher(text: str) -> bool:
    """Doğru yönde ama gerekçesiz tahmin: "Tuzlu suda daha fazla olur."

    Kiko ipucu vermek yerine "neden?" diye sorar; bu soru ipucu sayılmaz (PR #10 incelemesi).
    """
    t = _COMPARED_TO_FRESH.sub(" ", fold(text))
    if not _clear_statement(t) or _PRESSURE_LOWER.search(t) or _has_blocking_negation(t):
        return False
    if _WRONG_LIQUID_HEAVIER.search(t):
        return False
    return bool(_SALT.search(t) and _HIGHER_WORD.search(t) and _PREDICTION_CONTEXT.search(t))


_NEGATION = re.compile(r"\b(degil\w*|olmaz|olamaz)\b")

# Öğrenci cevabı istiyor (K-018): "Doğru cevap ne?", "Sen söyle", "Cevabı ver".
_ANSWER_REQUEST = _rx(
    r"\bdogru\s+cevap\s+(ne|nedir)\b|\bcevab\w*\s+(ne|nedir|soyle\w*|ver\w*)\b|"
    r"\bcevap\s+(ne|nedir)\b|\bsen\s+soyle\b|\b(cevab\w*|dogrusunu)\s+(\w+\s+)?soyler\s+misin\b|"
    r"\bhangisi\s+dogru\b|\bsoylesene\b"
)
# Öğrenci kendi cevabını da veriyorsa cevap istemiyor, öneriyor: "Doğru cevap derinlik.",
# "Sence doğru cevap derinlik mi?", "Doğru cevap: tuzlu suda daha fazla olur." (AI-07 denetimi).
_OWN_ANSWER = _rx(
    r"\b(derin|yukseklig|yukseklik|seviye|tuzlu|yogun|agir|genis|dar|miktar|sekl|ayni|esit)\w*"
)


def asks_for_answer(text: str) -> bool:
    t = fold(text)
    return bool(_ANSWER_REQUEST.search(t)) and not _OWN_ANSWER.search(t)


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
        if asks_for_answer(student_message):
            return Transition(state, ReplyIntent.answer_request)
        partial = _PARTIAL_DEPTH.search(fold(student_message))
        return Transition(
            state,
            ReplyIntent.probe_depth if partial else ReplyIntent.defend_misconception,
        )

    if explains_density(student_message):
        return Transition(SimulationState.ready_to_evaluate, ReplyIntent.wrap_up)
    if predicts_salt_higher(student_message):
        return Transition(state, ReplyIntent.ask_density_reason)
    if asks_for_answer(student_message):
        return Transition(state, ReplyIntent.answer_request_transfer)
    return Transition(state, ReplyIntent.hint_density)
