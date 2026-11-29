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
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING

from app.ai.kiko_prompt import ReplyIntent
from app.models import SimulationState

if TYPE_CHECKING:
    from app.simulation.scenarios import ScenarioSpec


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
# Y2.2 (sabah incelemesi, batarya E): "suyun boyu", "ne kadar yüksek", "ne kadar aşağıda".
_DEPTH = _rx(
    r"\b(derin\w*|yukseklig\w*|yukseklik\w*|seviye\w*|kuyu\w*|boy(u|una|unu|undan|lari|lar\w*)?)\b|"
    r"\b\d+\s*metre\b|\bne\s+kadar\s+(yuksek|asagi|derin)\w*"
)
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
    r"\bne\s+kadar\s+(derin|yuksek|asagi)\w*.*\bo\s+kadar\b.*"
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
# "basınç … az" ve ters sıra "az basınç" (denetci-23: "o kadar az basınç olur" yasa sayılıyordu).
_PRESSURE_LOWER = _rx(
    r"\bbasin\w*\s+(da\s+)?(daha\s+)?(az|dusuk|kucuk)\w*|\bazalir\b|"
    r"\b(daha\s+)?(az|dusuk|kucuk)\s+basin"
)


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
_HIGHER_WORD = _rx(r"\b(daha\s+)?(fazla|yuksek|buyuk|cok)\b|\bartar\b|\bartiyor\b")
# Basınç kelimesi olmadan da tahmin: "Tuzlu suda daha fazla olur çünkü daha yoğun."
_MORE_HAPPENS = _rx(r"\btuzlu\w*\s+(\w+\s+)?(daha\s+)?(fazla|yuksek|buyuk|cok)\s+olur\b")
# Tahmin basınçla ilgili olmalı: "Tuzlu su daha çok yer kaplar." tahmin değildir.
_PREDICTION_CONTEXT = _rx(r"\bbasin|\bolur\b")
# Anlatım sorusunun ("tuzlu su tankının dibi için ne söylersin?") kısa doğal cevapları (AI-08
# denetimi). Tam eşleşme: yalnız yer sözü + "basınç daha fazla"; başka kavram geçerse sayılmaz
# ("Geniş tankta basınç daha fazla olur." yanılgıdır, "Hava basıncı…" konu dışıdır).
_PLACE = r"(bence\s+)?((tank\w*|dib\w*|dip\w*|orada|onun|o)\s+){0,3}"
_BARE_HIGHER = re.compile(
    rf"{_PLACE}(basin\w*\s+(da\s+)?(daha\s+)?(fazla|yuksek|buyuk|cok)\w*|"
    r"(daha\s+)?(fazla|yuksek|buyuk|cok)\s+basin\w*|basin\w*\s+artar)"
    r"(\s+(olur|olurdu|olacak|olusur|yapar))?"
)
_SALT_TANK_HIGHER = re.compile(
    r"(bence\s+)?(tuzlu\s+su(yun)?\s+(tank\w*nda|tank\w*\s+dibinde)|tuzlu\s+olan\w*)\s+"
    r"(daha\s+)?(fazla|yuksek|buyuk|cok)(\s+olur)?"
)
# Tank boyutu iddiası tahmin değildir: "Tuzlu su tankı daha büyük."
_TANK_SIZE = _rx(r"\btank\w*\s+(daha\s+)?(buyuk|yuksek|genis|dar|kucuk)")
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
_DEPTH_EQUAL = _rx(r"\b(derin|yuksekl|seviye|boy)\w*\s+(\w+\s+)?(de\s+|da\s+)?(ayni|esit)\w*")
# Y2.3 (batarya D): "yukarıdaki hava suyu aşağı bastırır" gerekçesi derinlik açıklaması değildir;
# sıvı basıncını açık hava basıncına bağlar.
# "Ne kadar derin olursa olsun basınç aynı" derinliği önemsizleştirir (denetci-23).
_DEPTH_DISMISSED_LAW = _rx(r"\bne\s+kadar\s+(derin|yuksek|asagi)\w*\s+(\w+\s+)?olursa\s+olsun")
_AIR_REASON = _rx(
    r"\bhava\w*\s+(\w+\s+){0,3}(bastir|it|ezer|sikistir|agirlig|yuk)\w*|\bhava\s+basinc\w*"
)


def _clear_statement(t: str) -> bool:
    return not _QUESTION.search(t) and not _HEDGE.search(t)


def clear_statement(text: str) -> bool:
    """Soru ya da belirsizlik ("belki", "galiba") yok: kesin bildirim (katlanmış metin)."""
    return _clear_statement(fold(text))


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


# "Miktarından çok derinlik önemli": yanılgı kavramıyla karşıtlık ("…dan çok/ziyade X").
# K-026 b yardım başlatıcısının ("Bence toplam su miktarından çok ...") doğru tamamlaması
# (29.11, PR #21 incelemesi). Derinlik sözü ve hüküm yine aranır.
_RATHER_THAN = re.compile(
    r"\b(sekl|sekil|genis|miktar|hacim|agirli)\w*(dan|den|tan|ten)\s+(cok|ziyade)\b"
)


def explains_depth(text: str) -> bool:
    """Öğrenci derinlik/yükseklik kuralını kendi sözleriyle açıkladı mı?"""
    t = _WEIGHT_ABOVE.sub(" ", fold(text))
    if _AIR_REASON.search(t) or _DEPTH_DISMISSED_LAW.search(t):
        return False
    if not _clear_statement(t) or _NEGATED_DEPTH.search(t) or _NEGATED_EQUAL.search(t):
        return False
    if _has_blocking_negation(t) or _CONTRAST_TO_MISCONCEPTION.search(t):
        return False
    if _MISCONCEPTION.search(t) or _PRESSURE_LOWER.search(t):
        return False
    # "…dan çok" karşıtlığı yalnız kendi yanılgı terimini muaf tutar; cümlenin geri kalanında
    # yanılgı sonucu ("ve geniş tank daha çok bastırır") varsa muafiyet yok (29.11 denetçi 2. tur).
    rather = _RATHER_THAN.search(t)
    rest = _RATHER_THAN.sub(" ", t)
    misconception_left = _MISCONCEPTION_TERM.search(rest) or _MISCONCEPTION.search(rest)
    rather_ok = bool(rather) and not misconception_left
    contrasted = _CONTRASTED.search(t) or rather_ok
    if _MISCONCEPTION_TERM.search(t) and not contrasted and not _CONCEDED_TERM.search(t):
        return False  # "Geniş tank daha çok bastırır çünkü daha derin." (denetci-13)
    if _BECAUSE_DEEPER.search(t) or _DEPTH_LAW.search(t):
        return True
    if not (_DEPTH.search(t) and _DEPTH_VERDICT.search(t)):
        return False
    if _MISCONCEPTION_TERM.search(t) and not contrasted and not _CONCEDED_TERM.search(t):
        return False  # "derinlik aynı olduğu için hacimleri de aynı" (denetci-11)
    if _DEPTH_MATTERS.search(t) and _BOTH_EQUAL.search(t):
        return True  # kural + sonuç: "Aslında derinlik önemli, ikisinde aynı." (Gizem, PR #11)
    if _REASONED_EQUALITY.search(t) and _PRESSURE_EQUAL.search(t) and _DEPTH_EQUAL.search(t):
        return True  # sonuç (basınç eşit) + gerekçe (derinlik aynı), S3 bataryası
    return bool("basin" in t or _DEPENDENCY.search(t) or contrasted)


# --- Derinlik aşaması, "deeper" senaryoları (dalgıç: aynı suda 2 m ve 8 m) -------------------
# Burada doğru sonuç eşitlik değil, derindeki noktada basıncın fazla olmasıdır. Kiko'nun yanılgısı
# "aynı suyun içinde, basınç iki noktada aynı"dır; eşitlik iddiası ilerlemez.
# Ayrılma eki (-den/-dan/-ten/-tan) karşılaştırmanın ölçütüdür, özne değil: "8 metredeki basınç
# 2 metredekinden fazla" sığ noktada fazla iddiası değildir (denetci-27).
_NOT_STANDARD = r"(?<!den)(?<!dan)(?<!ten)(?<!tan)"
_DEEP_POINT = rf"(8\s*m\w*|sekiz\s+metre\w*|derin\w*|asagi\w*|dip\w*|dib\w*){_NOT_STANDARD}"
_SHALLOW_POINT = rf"(2\s*m\w*|iki\s+metre\w*|sig\w*|yuzey\w*|yukari\w*){_NOT_STANDARD}"
_MORE_WORD = r"((daha\s+)?(fazla|yuksek|buyuk|cok)\w*|artar|artiyor)"
_LESS_WORD = r"((daha\s+)?(az|dusuk|kucuk)\w*|azalir|azaliyor)"
_GAP = r"\s+(\w+\s+){0,3}"
_DEEP_MORE = _rx(rf"\b{_DEEP_POINT}{_GAP}{_MORE_WORD}\b")
_DEEP_LESS = _rx(rf"\b{_DEEP_POINT}{_GAP}{_LESS_WORD}\b")
_SHALLOW_MORE = _rx(rf"\b{_SHALLOW_POINT}{_GAP}{_MORE_WORD}\b")
_SHALLOW_LESS = _rx(rf"\b{_SHALLOW_POINT}{_GAP}{_LESS_WORD}\b")
# "aynı değil" eşitliği reddeder; olumsuzlama engeli sayılmaması için önceden silinir.
_NOT_EQUAL = _rx(r"\b(ayni|esit)\w*\s+degil\w*")
# "Üstünde daha fazla su var" bu senaryoda derinliğin kendisidir, miktar yanılgısı değil
# (kolay ipucu da bunu söyler; denetci-27).
_WATER_ABOVE = _rx(r"\bust\w*\s+(\w+\s+)?(daha\s+)?(fazla|cok)\s+su\w*")
# Sonuç basınçla ilgili olmalı: "Dipte daha fazla balık var." (denetci-27). Basınç sözü yoksa
# yalnız yer + "fazla" cevabı sayılır: "8 m'de daha fazla."
_PRESSURE_CONTEXT = _rx(r"\b(basin|bastir|iter\b|itiyor|kuvvet|baski)\w*")
_BARE_DEEP_MORE = re.compile(
    rf"(bence\s+)?{_DEEP_POINT}(\s+(de|da|te|ta))?\s+(daha\s+)?(fazla|yuksek|buyuk|cok)"
    r"(\s+(olur|olmali))?"
)
# Senaryonun kendi yanılgısı gerekçe olamaz: "Göl büyük olduğu için…", "deniz daha büyük".
# Aradaki kelime yoğunluk/ağırlık/basınçsa sıfat onundur: "yoğunluğu daha büyük" doğru cevaptır
# (denetci-28). "Göl büyük ama…" ödünlemedir, gerekçe değil.
SIZE_CLAIM = _rx(
    r"\b(gol|deniz|su|tatli\s+su|tuzlu\s+su)\w*\s+((?!(yogun|agir|basin|bastir|kuvvet))\w+\s+)?"
    r"(daha\s+)?(buyuk|genis|kocaman)\w*(?!\s+(ama|fakat|ancak)\b)|"
    r"\b(buyuk|genis|kocaman)\w*\s+(gol|deniz)\w*"
)


def explains_depth_increase(text: str) -> bool:
    """Öğrenci aynı sıvıda derindeki noktada basıncın daha fazla olduğunu söyledi mi?

    Kabul: derindeki nokta + "fazla/artar" ("8 metrede basınç daha fazla"), sığ nokta + "az",
    derinlik yasası ("derine indikçe basınç artar", "basınç derinliğe bağlı"). Ret: eşitlik
    ("iki noktada aynı"), yanılgı kavramı karşıtlıksız ("su miktarı aynı"), soru/belirsizlik,
    olumsuzlama, ters yön ("2 metrede daha fazla").
    """
    t = _NOT_EQUAL.sub(" ", _WATER_ABOVE.sub(" ", _WEIGHT_ABOVE.sub(" ", fold(text))))
    t = " ".join(t.split())
    if SIZE_CLAIM.search(t):
        return False
    if _AIR_REASON.search(t) or _DEPTH_DISMISSED_LAW.search(t) or _DEPTH_DISMISSED.search(t):
        return False
    if re.search(r"\bhava\w*", t):
        return False  # açık hava gerekçesi sıvı basıncı açıklaması değildir (Y2.3)
    if not _clear_statement(t) or _NEGATED_DEPTH.search(t):
        return False
    if _PRESSURE_EQUAL.search(t) or _BOTH_EQUAL.search(t) or _MISCONCEPTION.search(t):
        return False
    if _SHALLOW_MORE.search(t) or _DEEP_LESS.search(t):
        return False
    if _has_blocking_negation(t) or _CONTRAST_TO_MISCONCEPTION.search(t):
        return False
    if _MISCONCEPTION_TERM.search(t) and not _CONTRASTED.search(t) and not _CONCEDED_TERM.search(t):
        return False
    if _DEPTH_LAW.search(t):
        return True
    bare = " ".join(re.findall(r"\w+", t))
    if _BARE_DEEP_MORE.fullmatch(bare):
        return True
    if not _PRESSURE_CONTEXT.search(t):
        return False
    if _DEEP_MORE.search(t) or _SHALLOW_LESS.search(t):
        return True
    return bool(_DEPTH.search(t) and _DEPENDENCY.search(t) and not _DEPTH_EQUAL.search(t))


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
_FRESH_YARDSTICK = _rx(r"\btatli\s+suyunki(nden|ne\s+gore)\b")
_FRESH_LIGHTER = _rx(r"\btatli\s+su\w*\s+(daha\s+)?hafif\w*")


# Yalnız derinlik/kap öznesi: "basınç daha yüksek" doğru sonuçtur, derinlik iddiası değildir.
_DEPTH_UNEQUAL = _rx(
    r"\b(tank\w*|kap\w*|kab\w*|su\w*)\s+(\w+\s+)?daha\s+(derin|sig)\w*(?!\s+degil)|"
    r"\b(derinlik|yukseklik)(leri|i)?\s+(farkli|daha\s+(fazla|az|cok))\b"
)
# Yanılgı kavramını belirleyici sayan iddia: "kap şekli de belirler". Ödünleme ("tank geniş olsa
# da …") ve karşıtlık ("şekil değil") değildir.
_DETERMINANT_CLAIM = _rx(
    r"\b(kap\w*\s+)?(sekl|sekil|genislig|genislik|miktar|hacm)\w*\s+(de\s+|da\s+)?"
    r"(onemli|belirler|belirleyici|belirliyor|etkiler)\b(?!\s+degil)"
)
_NOT_DEEPER = _rx(r"\b(su|tank|kap|kab)\w*\s+(\w+\s+)?daha\s+(derin|sig)\w*\s+degil\w*")
_AIR_EQUAL = _rx(r"\b(acik\s+)?hava\s+basinc\w*(\s+\w+){0,3}?\s+(ayni|esit)\w*")


def explains_density(text: str) -> bool:
    """Öğrenci yoğunluk transferini açıkladı mı? (tuzlu su daha yoğun/ağır → basınç daha fazla)"""
    t = fold(text)
    # Yalnız basınç iddiasının öznesi tuzlu suysa: "Tatlı su daha hafif olduğu için (tuzlu
    # sudan) daha çok bastırır." öznesi tatlı sudur, tuzlu suya bağlanamaz (denetci-13/14).
    t = _FRESH_LIGHTER.sub("tuzlu su daha agir" if _SALT_PRESSURE_HIGHER.search(t) else " ", t)
    t = _COMPARED_TO_FRESH.sub(" ", t)
    # "su daha derin değil" doğru yan bilgidir (derinlik eşit); olumsuzlama engeli sayılmaz.
    t = " ".join(_NOT_DEEPER.sub(" ", t).split())
    if not _clear_statement(t) or _PRESSURE_LOWER.search(t) or _has_blocking_negation(t):
        return False
    if _WRONG_LIQUID_HEAVIER.search(t) or _FRESH_HIGHER.search(t):
        return False  # "Tatlı su daha ağır…", "Zeytinyağı daha yoğun…"
    # "Derinlik ve yoğunluk önemli, iki tankta basınç aynı." (denetci-32). Açık hava basıncının
    # eşitliği doğru yan bilgidir: "hava basıncı ikisinde de aynı" (paraphrase bataryası).
    liquid_only = _AIR_EQUAL.sub(" ", t)
    if _PRESSURE_EQUAL.search(liquid_only) or _BOTH_EQUAL.search(liquid_only):
        return False
    # Gerekçede derinlik eşitsizliği ya da kap yanılgısı (denetci-33): "tuzlu su tankı daha
    # derin", "kap şekli de belirler". Karşıtlık ("kap şekli değil") düzeltmedir.
    if _DEPTH_UNEQUAL.search(t) or _DETERMINANT_CLAIM.search(_SALT_AMOUNT.sub(" ", t)):
        return False  # "tuz miktarı" serbest (denetci-19, denetci-34)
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
        # "Tuzlu suda daha fazla olur çünkü geniş tank daha ağır." gerekçe yanılgıdır (denetci-18).
        and _reason_clause_ok(text)
    )


# Tek mesajlı açıklamada gerekçe kusuru (denetci-18..21): yanlış özne, ters yön ya da miktar
# yanılgısı "X daha yoğun/ağır" öznesi ya da "yoğunluğu düşük" yüklemi konumunda aranır.
# Yalnız ret yönünde kullanılır (explains_density'yi daraltır). Ayrı "Neden?" sonrası gerekçe
# kısayolu karar A (K-019 eki) ile kaldırıldı: kurallar yanlış gerekçeleri güvenle ayıramadı.
# Yanlış özne: "yağ daha yoğun", "geniş tank daha ağır", "kabı daha ağır", "ben daha ağırım".
_REASON_WRONG_SUBJECT = _rx(
    r"\b(yag\w*|zeytin\w*|sut\w*|bal|alkol\w*|civa\w*|tas|tasi|buz\w*|demir\w*|ben|sen|"
    r"dalgic\w*|hava\w*|kab\w*|kap|tank\w*|genis\s+\w+|tatli\s+su\w*)\s+(daha\s+)?(cok\s+)?"
    r"(yogun|agir)"
)
# Ters yön ya da olumsuz: "yoğunluğu düşük", "daha az yoğun", "yoğun değil/olmadığı/olmayabilir",
# "yoğunluk aynı/önemsiz"; "hafif" (tatlı su dönüşümünden sonra kalan) ters yöndür.
_REASON_REVERSE_FORM = _rx(
    r"\b(yogunlu|agirli|kutle)\w*\s+(daha\s+)?(dusuk|kucuk|az|ayni|esit|onemsiz|farksiz)\b|"
    r"\b(daha\s+)?az\s+(yogun|agir)|\b(yogun|agir)\w*\s+(degil|olma\w*)|\bhafif"
)
# Miktar yanılgısı: "çok su var", "suyun/sıvının miktarı fazla" ("tuz miktarı" serbest).
_REASON_AMOUNT = _rx(r"\b(cok|fazla)\s+su\b|\b(su|suyun|sivi\w*)\s+miktar\w*")
# "aynı derinlikte/hacimde/miktarda" ölçüttür.
_SAME_MEASURE = _rx(r"\bayni\s+(derinlik|hacim|miktar)\w*")


def _reason_text(text: str) -> str:
    # "tatlı su daha hafif" = "tuzlu su daha ağır"; "tatlı sudan/suyunkinden" ölçüttür, silinir.
    t = _FRESH_LIGHTER.sub("tuzlu su daha agir", fold(text))
    t = _COMPARED_TO_FRESH.sub(" ", t)
    t = _FRESH_YARDSTICK.sub(" ", t)
    t = _SAME_MEASURE.sub(" ", t)
    t = _NOT_DEEPER.sub(" ", t)  # "su daha derin değil" doğru yan bilgidir
    return " ".join(t.split())


def _reason_flaw(t: str) -> bool:
    return bool(
        _REASON_WRONG_SUBJECT.search(t)
        or _REASON_REVERSE_FORM.search(t)
        or _REASON_AMOUNT.search(t)
    )


def _reason_clause_ok(text: str) -> bool:
    """Tek mesajlı açıklamada gerekçe de aynı konumsal kusurları taşımamalı.

    "çünkü/zira" ile kurulan gerekçe ayrıca `mentions_density`'nin tutucu filtresinden geçer
    (Y2, sabah incelemesi + denetçi listesi): "çünkü geniş tankın suyu daha ağır", "çünkü daha
    yoğun ama aslında basınç aynı", "çünkü daha ağır olan tatlı su" bağımsız +35 alıyordu.
    Elenen doğru cevap yalnız ipucu alır (güvenli taraf).
    """
    # "su miktarı değil, yoğunluk belirler" düzeltmedir (denetci-34): karşıtlık silinir.
    if _reason_flaw(_CONTRASTED.sub(" ", _reason_text(text))):
        return False
    for part in _SENTENCE_END.split(text):
        t = fold(part)
        m = _BECAUSE.search(t)
        if m:
            return not _clause_flawed(t[m.end() :])
    return True


_SENTENCE_END = re.compile(r"[.;!?]+")
_BECAUSE = _rx(r"\b(cunku|zira)\b")


def _clean_clause(clause: str) -> str:
    """Kusur aramadan önce ölçüt ve doğru öncülleri sil (mentions_density ile aynı temizlik)."""
    r = _SALT_AMOUNT.sub(" ", _reason_text(clause))
    # "şekil fark etmez", "genişlik önemli değil" doğru karşıtlıktır, yanılgı değil.
    r = _CONTRASTED.sub(" ", r)
    r = _SOUND_LAW.sub(" ", r)
    return " ".join(_SALT_TANK.sub("tuzlu su", _SOUND_PREMISE.sub(" ", r)).split())


def _clause_flawed(clause: str) -> bool:
    r = _clean_clause(clause)
    return bool(
        _FULL_DENSITY_BLOCK.search(r)
        or _LOOSE_FLAW.search(r)
        or _WRONG_CONCLUSION.search(r)
        or _WRONG_LIQUID_HEAVIER.search(r)
        or _MISCONCEPTION_TERM.search(r)
        or re.search(r"\b(buyuk|kucuk)\s+tank", r)
    )


# Yalnız mentions_density için gevşek kusurlar (ortak kurallara dokunmadan): "hacmi",
# "yağ gibi", "yoğunluğu çok düşük".
_LOOSE_FLAW = _rx(
    r"\bhacm\w*|\bhava\w*|\b(yag|zeytin|sut|bal|civa|tas|buz|demir)\w*\s+gibi\b|"
    r"\b(yogunlu|agirli|kutle)\w*\s+(cok\s+|biraz\s+)?(dusuk|kucuk|az)\b"
)

# Yoğunluk yargısı biçimi: tek başına "Yoğunluk." anahtar kelimedir, yargı değildir.
_DENSITY_CLAIM = _rx(
    r"\b(daha\s+)?(cok\s+)?(yogun|agir)(dur|dir|du|di)?\b|"
    r"\b(yogunlu|agirli|kutle)\w*\s+(daha\s+)?(fazla|yuksek|buyuk|cok)|"
    r"\byogunlu\w*\s+artir\w*|\b(yogun|agir)la\w*|\byogunluk\s+fark\w*"
)
_SALT_AMOUNT = _rx(r"\btuz\s+miktar\w*")
# 7. tur: senaryonun doğru öncülleri ve ölçütleri yanılgı/çelişki sayılmaz; silinir.
# "derinlik aynı (ama)", "iki tankta da derinlik aynı", "aynı bardakta", "tatlı su değil".
_SOUND_PREMISE = _rx(
    r"\b((iki\s+tankta|ikisinde|her\s+ikisinde)\s+(de|da)\s+)?derinlik\w*\s+(de\s+|da\s+)?"
    r"ayni\w*(\s+(ama|fakat|ancak))?|\bayni\s+bardak\w*|\btatli\s+su\s+degil\w*"
)
_SALT_TANK = _rx(r"\btuzlu\s+su(yun)?\s+tank\w*")
# Doğru genel yasa gerekçede kusur değildir (Zeynep, PR #16 gerileme raporu): "çünkü basınç
# derinlik ve yoğunlukla artar", "derinlik ve yoğunluk basıncı belirler". Yalnız artış/bağlılık.
_DL = r"(derinli\w*|yuksekli\w*)"
_YL = r"yogunlu\w*"
_SOUND_LAW = _rx(
    rf"\bbasin\w*\s+(hem\s+)?({_DL}|{_YL})\s+(ve|ile)\s+(hem\s+)?({_DL}|{_YL})\s+(ile\s+)?"
    r"(birlikte\s+)?(artar|artiyor|bagli\w*|orantili\w*)\b|"
    rf"\b({_DL}|{_YL})\s+(ve|ile)\s+({_DL}|{_YL})\s+(\w+\s+)?(basinc\w*\s+)?"
    r"(belirler|artirir|arttirir|etkiler)\b"
)
# Çelişki, geri alma, eşitlik/değişmezlik, önemsizleştirme, başka özne ya da yanılgı varlığı.
_FULL_DENSITY_BLOCK = _rx(
    r"\b(ama|fakat|ancak|lakin|aslinda|hayir|degil\w*|ayni\w*|esit\w*|degismez\w*|"
    r"degismiyor\w*|farksiz|onemsiz|tatli\w*|genis\w*|kap|kab\w*|tank\w*|derin\w*|ikis\w*|"
    r"her\s+iki\w*|miktar\w*)\b|\bfarkli\s+olmaz|\bcok\s+su\b"
)


def mentions_density(text: str) -> bool:
    """Yoğunluk/ağırlıktan söz eden, kusursuz ama tam olmayan cevap ("Çünkü daha yoğun.").

    Karar A: görevi bitirmez; ders ya da aynı gerekçeyi soran ipucu yerine Kiko tek cümle ister
    (5. tur denetimi: anlatımdan sonra doğru gerekçe yeniden ders alıyordu).
    """
    t = fold(text)
    if not _clear_statement(t) or _PRESSURE_LOWER.search(t):
        return False
    # "aynı hacimde", "tatlı sudan", "tatlı su değil" ölçüttür; kusurlar ve olumsuzlama
    # temizlenmiş metinde aranır.
    r = _SALT_AMOUNT.sub(" ", _reason_text(text))  # "tuz miktarı" yanılgı değildir
    r = " ".join(_SALT_TANK.sub("tuzlu su", _SOUND_PREMISE.sub(" ", r)).split())
    if _has_blocking_negation(r):
        return False
    if _WRONG_LIQUID_HEAVIER.search(r) or _MISCONCEPTION_TERM.search(r) or _LOOSE_FLAW.search(r):
        return False
    # Tutucu: bu niyet görevi bitirmez, yanlışlıkla elenen cevap yalnız ipucu alır. Tam ama yanlış
    # inanç ("…ama basınç aynı kalır", "daha yoğun olan tatlı su") düzeltme almalı (6. tur).
    if _FULL_DENSITY_BLOCK.search(r) or _WRONG_CONCLUSION.search(r) or _DEPTH_DISMISSED.search(t):
        return False
    return bool(_DENSITY_CLAIM.search(r)) and _reason_clause_ok(text)


def restates_depth(text: str) -> bool:
    """Yoğunluk aşamasında saf derinlik tekrarı: "Derinlik aynı olduğu için basınç aynı."

    Dar: yalnız eşitlik ya da doğru karşıtlık biçimi ve yoğunluk/sıvı sözü yok. "Derin tankta
    basınç daha fazla", "tuzlu su daha yoğun, basınç aynı" basamağa gider (yanlış inanç).
    """
    t = fold(text)
    if _DENSITY_CONCEPT.search(t) or _SALT.search(t) or "tatli" in t:
        return False
    shaped = (
        _PRESSURE_EQUAL.search(t)
        or _DEPTH_EQUAL.search(t)
        or _BOTH_EQUAL.search(t)
        or _CONTRASTED.search(t)
        or _DEPTH_MATTERS.search(t)
    )
    return bool(shaped) and explains_depth(text)


def restates_depth_increase(text: str) -> bool:
    """Dalgıç transfer aşamasında saf derinlik tekrarı: "8 metrede basınç daha fazla"."""
    t = fold(text)
    if _DENSITY_CONCEPT.search(t) or _SALT.search(t) or "tatli" in t:
        return False
    return explains_depth_increase(text)


def partial_depth(text: str) -> bool:
    """Derinliğe yaklaşan ama açıklamayan cevap: yönlendirici soru (probe)."""
    return bool(_PARTIAL_DEPTH.search(fold(text)))


def size_claim(text: str) -> bool:
    """Göl/deniz büyüklüğü gerekçesi: dalgıçta senaryonun kendi yanılgısı (denetci-27)."""
    return bool(SIZE_CLAIM.search(fold(text)))


def predicts_salt_higher(text: str) -> bool:
    """Doğru yönde ama gerekçesiz tahmin: "Tuzlu suda daha fazla olur."

    Kiko ipucu vermek yerine "neden?" diye sorar; bu soru ipucu sayılmaz (PR #10 incelemesi).
    """
    t = _COMPARED_TO_FRESH.sub(" ", fold(text))
    if not _clear_statement(t) or _PRESSURE_LOWER.search(t) or _has_blocking_negation(t):
        return False
    if _WRONG_LIQUID_HEAVIER.search(t):
        return False
    bare = " ".join(re.findall(r"\w+", t))
    if _SALT.search(t):
        if _SALT_TANK_HIGHER.fullmatch(bare):
            return True
        return bool(
            _HIGHER_WORD.search(t) and _PREDICTION_CONTEXT.search(t) and not _TANK_SIZE.search(t)
        )
    # Bu aşamada değişen tek sıvı tuzlu su: sıvı adı geçmeyen "Dibinde basınç daha fazla olur."
    # tuzlu su tankı için tahmindir (AI-08 denetimi; Kiko'nun anlatım sorusu bunu soruyor).
    return bool(_BARE_HIGHER.fullmatch(bare))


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


# "Emin değilim" çekincedir, olumsuzlama değil: Kiko'nun açılışı yanılgıyı böyle söyler.
_UNSURE = _rx(r"\bemin\s+degil\w*")


def tank_misconception(text: str) -> bool:
    """Derin Deniz yanılgısı: "geniş tankta basınç daha fazla"."""
    t = _UNSURE.sub(" ", fold(text))
    return bool(_MISCONCEPTION.search(t)) and not _NEGATION.search(t)


def equality_misconception(text: str) -> bool:
    """Dalgıç yanılgısı: iki noktada basınç aynı ya da sığ noktada fazla."""
    t = _UNSURE.sub(" ", fold(text))
    if _NEGATION.search(t):
        return False
    return bool(_PRESSURE_EQUAL.search(t) or _BOTH_EQUAL.search(t) or _SHALLOW_MORE.search(t))


def states_misconception(text: str, scenario: ScenarioSpec | None = None) -> bool:
    """Öğrenci senaryonun yanılgısını savunuyor mu? (senaryonun `misconception` denetleyicisi)

    Öğretmene giden gerekçede olgu olarak kullanılır (SEMRA-AI-06 Ş6); durum geçişini etkilemez.
    """
    return _spec(scenario).holds("misconception", text)


# Takılan öğrenciye basamak (UX H6, K-019). Takılış: aşamayı ilerletmeyen öğrenci mesajı.
EASY_HINT_AT = 3  # 3. ve 4. takılışta kolay ipucu
TEACH_AT = 5  # 5. takılıştan itibaren Kiko kuralı anlatır, uygulamayı öğrenciye bırakır
_STUCK_STAGES = frozenset({SimulationState.depth_probe, SimulationState.density_transfer})
# Öğrenci doğru yöndeyse (kısmi derinlik, gerekçesiz doğru tahmin) normal soru sürer; basamak
# yalnız yolunu kaybetmiş öğrenciye gelir. Bu turlar yine de takılış sayılır.
_LOST_INTENTS = frozenset(
    {
        ReplyIntent.defend_misconception,
        ReplyIntent.answer_request,
        ReplyIntent.hint_density,
        ReplyIntent.answer_request_transfer,
    }
)
_LADDER = {
    SimulationState.depth_probe: (ReplyIntent.easy_hint_depth, ReplyIntent.teach_depth),
    SimulationState.density_transfer: (ReplyIntent.easy_hint_density, ReplyIntent.teach_density),
}


# "Tek cümle yaz" en fazla bu kadar art arda gelir (6. tur: aynı yarım gerekçe sonsuz döngü
# yapıyordu); sonra normal basamak (ipucu → kolay ipucu → anlatım) sürer.
MAX_FULL_REQUESTS = 2


def next_turn(
    state: SimulationState,
    student_message: str,
    stuck: int = 0,
    full_requests: int = 0,
    scenario: ScenarioSpec | None = None,
) -> Transition:
    """Tur kararı. `stuck`: bu aşamada bu mesajdan önceki art arda takılış sayısı.
    `full_requests`: hemen önceki art arda `ask_full_density` turu sayısı.

    Saf fonksiyondur; sayaçlar transcript'ten `replay` ile hesaplanır (sohbet ve
    evaluator aynı hesabı kullanır). `scenario` yoksa Derin Deniz.
    """
    turn = _classify(state, student_message, scenario)
    if turn.intent is ReplyIntent.ask_full_density and full_requests >= MAX_FULL_REQUESTS:
        turn = Transition(state, ReplyIntent.hint_density)
    if turn.state is not state or state not in _STUCK_STAGES or turn.intent not in _LOST_INTENTS:
        return turn
    easy, teach = _LADDER[state]
    count = stuck + 1
    if count >= TEACH_AT:
        return Transition(state, teach)
    if count >= EASY_HINT_AT:
        return Transition(state, easy)
    return turn


@dataclass(frozen=True)
class ReplayStep:
    before: SimulationState
    text: str
    turn: Transition
    stuck_after: int  # bu mesajdan sonraki art arda takılış sayısı
    full_requests_after: int  # bu mesajla biten art arda "tek cümle yaz" sayısı


def replay(
    student_messages: Iterable[str], scenario: ScenarioSpec | None = None
) -> Iterator[ReplayStep]:
    """Öğrenci mesajlarını baştan oynatır; her tur için kararı ve sayaçları verir."""
    state, stuck, full = SimulationState.misconception_present, 0, 0
    for text in student_messages:
        turn = next_turn(state, text, stuck, full, scenario)
        stuck = stuck + 1 if turn.state is state and state in _STUCK_STAGES else 0
        full = full + 1 if turn.intent is ReplyIntent.ask_full_density else 0
        yield ReplayStep(state, text, turn, stuck, full)
        state = turn.state


def turn_counters(
    student_messages: Iterable[str],
    state: SimulationState,
    scenario: ScenarioSpec | None = None,
) -> tuple[int, int]:
    """Sıradaki tur için (takılış, art arda "tek cümle yaz"); aşama uyuşmazsa (0, 0)."""
    last: ReplayStep | None = None
    for step in replay(student_messages, scenario):
        last = step
    if last is None or last.turn.state is not state:
        return 0, 0
    return last.stuck_after, last.full_requests_after


def stuck_turns(
    student_messages: Iterable[str],
    state: SimulationState,
    scenario: ScenarioSpec | None = None,
) -> int:
    """Oturumun şu anki aşamasında art arda takılış sayısı.

    Oynatılan aşama backend'in kaydettiği aşamayla uyuşmazsa 0 döner (basamak verilmez).
    """
    return turn_counters(student_messages, state, scenario)[0]


def _spec(scenario: ScenarioSpec | None) -> ScenarioSpec:
    """Senaryo yoksa Derin Deniz (kayıt bu modülü içe aktardığı için geç içe aktarım)."""
    if scenario is not None:
        return scenario
    from app.simulation.scenarios import DERIN_DENIZ

    return DERIN_DENIZ


def _classify(
    state: SimulationState, student_message: str, scenario: ScenarioSpec | None = None
) -> Transition:
    """Başlangıç turu problemi kurar; completed yalnız backend değerlendirmesiyle yazılır."""
    if state is SimulationState.misconception_present:
        return Transition(SimulationState.depth_probe, ReplyIntent.opening_misconception)
    if state is SimulationState.completed:
        return Transition(state, ReplyIntent.after_evaluation)
    if state is SimulationState.ready_to_evaluate:
        return Transition(state, ReplyIntent.wrap_up)

    spec = _spec(scenario)
    msg = student_message
    if state is SimulationState.depth_probe:
        # 1. aşama (kontratta `depth_probe`; kavram senaryodan). Kanonik alıntı ("Kap şekli
        # değil, derinlik ve yoğunluk önemlidir.") geçirir; transfer atlanmaz (denetim bulgusu).
        if spec.first.holds("explains", msg):
            return Transition(SimulationState.density_transfer, ReplyIntent.concede_and_transfer)
        if asks_for_answer(msg):
            return Transition(state, ReplyIntent.answer_request)
        return Transition(
            state,
            ReplyIntent.probe_depth
            if spec.first.holds("partial", msg)
            else ReplyIntent.defend_misconception,
        )

    # 2. aşama (kontratta `density_transfer`). Senaryonun eş anlamlıları ("deniz" = tuzlu su)
    # yalnız sınıflandırma içindir; alıntı ham metin. Engelleyici (ör. dalgıçta büyüklük
    # gerekçesi) varsa açıklama ve gerekçesiz tahmin sayılmaz.
    named = spec.normalize_liquids(msg)
    blocked = any(spec.concept(name)(msg) for name in spec.second.blockers)
    if not blocked and spec.second.holds("explains", named):
        return Transition(SimulationState.ready_to_evaluate, ReplyIntent.wrap_up)
    if not blocked and spec.second.holds("predicts", named):
        return Transition(state, ReplyIntent.ask_density_reason)
    if spec.second.holds("mentions", named):
        return Transition(state, ReplyIntent.ask_full_density)
    if spec.second.holds("restates", msg):
        # Y2.4: derinliği yeniden açıklayan öğrenci yolunu kaybetmedi; ipucu değil aynı soru.
        return Transition(state, ReplyIntent.restate_transfer)
    if asks_for_answer(student_message):
        return Transition(state, ReplyIntent.answer_request_transfer)
    return Transition(state, ReplyIntent.hint_density)
