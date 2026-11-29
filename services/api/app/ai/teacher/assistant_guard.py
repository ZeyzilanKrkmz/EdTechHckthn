"""Öğretmen asistanı çıktı denetimi (K-021 S-6). Model çıktısı güvenilmez girdidir.

Kurallar (her biri testli):
- Her cümle en az bir atıf taşır; her atıf öğretmene verilen bağlamdaki bir kimliktir.
- Tırnak içindeki her alıntı, atıf yapılan bir kanıtın öğrenci alıntısında ya da atıf yapılan
  belgenin metninde (ör. kazanım metni) birebir geçer.
- Cümledeki her sayı, atıf yapılan belgelerin metninde geçer (model sayı üretmez, ilke 2).
- Yasak ifadeler yok: gözlenmemiş öğrenme ("ustalaştı", "videoyu izledi"), etiketleme ya da
  tanı dili, öğretmen onayı iddiası, Kiko'nun tahminini öğrenciye atfetme.
- Cümlede adı geçen her öğrenci, atıf yapılan belgelerden birinde de geçer (canlı testte:
  "Aslı, ipucusuz çözenler grubunda" var olan bir olguya atıfla yanlış iddia).
- Aynı cümle tekrar edilmez.
- Latin dışı yazı yok, uzunluk sınırları.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.ai.kiko_guard import tr_lower

MAX_SENTENCES = 6
MAX_SENTENCE_CHARS = 300


class CitedSentence(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=MAX_SENTENCE_CHARS)
    citations: list[str] = Field(min_length=1, max_length=6)


class AssistantDraft(BaseModel):
    """Modelden beklenen JSON (structured output)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    sentences: list[CitedSentence] = Field(min_length=1, max_length=MAX_SENTENCES)


DRAFT_SCHEMA: dict[str, object] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["sentences"],
    "properties": {
        "sentences": {
            "type": "array",
            "minItems": 1,
            "maxItems": MAX_SENTENCES,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["text", "citations"],
                "properties": {
                    "text": {"type": "string", "maxLength": MAX_SENTENCE_CHARS},
                    "citations": {
                        "type": "array",
                        "minItems": 1,
                        "maxItems": 6,
                        "items": {"type": "string"},
                    },
                },
            },
        }
    },
}


class AssistantViolation(StrEnum):
    unknown_citation = "unknown_citation"
    fabricated_quote = "fabricated_quote"
    ungrounded_number = "ungrounded_number"
    forbidden_claim = "forbidden_claim"
    non_latin_script = "non_latin_script"
    ungrounded_student = "ungrounded_student"
    repetition = "repetition"
    named_student = "named_student"


# Gözlenmemiş öğrenme, etiketleme/tanı, onay iddiası, Kiko'nun tahminini öğrenciye atfetme.
_FORBIDDEN = re.compile(
    r"ustalaş|kesin(likle)?\s+öğren|tamamen\s+öğren|tam\s+olarak\s+öğren|kavra(dı|mış|yarak)|"
    r"kalıcı|videoyu\s+izle|video\s+sayesinde|izlediği\s+için|"
    r"tembel|yeteneksiz|başarısız|zayıf\s+öğrenci|aptal|zeki\s+değil|yavaş\s+öğren|dikkatsiz|"
    r"teşhis\w*(?!\s+değil)|tanı\s+(koy|kon)|disleksi|dikkat\s+eksikli|öğrenme\s+güçlü|"
    r"öğretmen\s+onayla|onaylandı|"
    r"kab\w*\s+şekline\s+bağlı\s+(olduğunu\s+)?(düşünüyor|söylüyor|savunuyor)|"
    # OYSS ayrımı (denetci-23): sınav kesin hüküm değildir, Kiko skorunu etkilemez.
    r"sınav\w*[^.]*\b(kesin\w*|kanıtl\w*|göster\w*)[^.]*\b(anla|öğren|bil|kavra)\w*|"
    r"kiko\s+(ustalık\s+)?skor\w*[^.]*\b(düşür\w*|artır\w*|değiştir(?!mez)\w*|etkile(?!mez)\w*)"
)
# Çift tırnak, Türkçe tırnaklar ve tek eğik tırnak (‘…’) alıntıdır; düz kesme işareti ekte kalır.
_QUOTE = re.compile(r"[\"“”«»‘’]([^\"“”«»‘’]{3,})[\"“”«»‘’]")
_NUMBER = re.compile(r"\d+")
# "bir" (belirsizlik), "altı" (eşik altı), "yüz" (yüzey), "on" ("on dakikalık") çok anlamlı.
_NUMBER_WORDS = {
    "iki": "2", "üç": "3", "dört": "4", "beş": "5", "yedi": "7", "sekiz": "8", "dokuz": "9",
    "yirmi": "20", "otuz": "30", "kırk": "40", "elli": "50",
}  # fmt: skip
_NUMBER_WORD = re.compile(r"(?<!\w)(" + "|".join(_NUMBER_WORDS) + r")(?!\w)")
# Türkçe harfler Latin'dir; Kiril, Çin, Arap vb. harf reddedilir (canlı testte görülen kayma).
_NON_LATIN = re.compile(r"[^\W\d_a-zA-ZçğıöşüÇĞİÖŞÜâîûÂÎÛ]")
# Ad + Türkçe hal/iyelik eki, kesme işaretli ya da işaretsiz ("Aslı'nın", "Aslının", "aslı").
_NAME_SUFFIX = r"(?:['’]\w+|n[ıiuü]n|[ıiuü]n|y?[ıiuü]|y?[ae]|d[ae]n|t[ae]n|d[ae]|t[ae])?"


def _numbers(text: str) -> set[str]:
    low = tr_lower(text)
    return set(_NUMBER.findall(low)) | {_NUMBER_WORDS[w] for w in _NUMBER_WORD.findall(low)}


def name_pattern(name: str) -> re.Pattern[str]:
    return re.compile(rf"(?<!\w){re.escape(tr_lower(name))}{_NAME_SUFFIX}(?!\w)")


def check_draft(
    draft: AssistantDraft,
    sources: Mapping[str, str],
    quotes: Mapping[str, str],
    names: Sequence[str] = (),
    groups: Mapping[str, frozenset[str]] | None = None,
    *,
    allow_names: bool = True,
) -> list[AssistantViolation]:
    """`sources`: atıf kimliği → metni (kanıt ya da olgu).

    `quotes`: kanıt kimliği → öğrencinin birebir alıntısı.
    `allow_names=False` (model cevabı): cümlede öğrenci adı geçemez; adlı cümleler yalnız
    deterministik şablondan gelir (denetci-23: kişi hakkında yanlış grup/alıntı/hüküm).
    """
    violations: list[AssistantViolation] = []
    name_patterns = [(n, name_pattern(n)) for n in names]
    seen: set[str] = set()

    def add(v: AssistantViolation) -> None:
        if v not in violations:
            violations.append(v)

    for sentence in draft.sentences:
        text = sentence.text
        if any(c not in sources for c in sentence.citations):
            add(AssistantViolation.unknown_citation)
            continue
        cited = [sources[c] for c in sentence.citations]
        for quoted in _QUOTE.findall(text):
            q = quoted.strip()
            # Kanıta atıfta yalnız öğrencinin birebir cümlesi alıntılanabilir (kural tabanlı
            # gözlem öğrencinin sözü değildir, denetci-23); olguya atıfta olgunun metni.
            if not any(
                q and (q in quotes[c] if c in quotes else q in sources[c])
                for c in sentence.citations
            ):
                add(AssistantViolation.fabricated_quote)
        allowed = {n for src in cited for n in _numbers(src)}
        if any(n not in allowed for n in _numbers(text)):
            add(AssistantViolation.ungrounded_number)
        if _FORBIDDEN.search(tr_lower(text)):
            add(AssistantViolation.forbidden_claim)
        if _NON_LATIN.search(text):
            add(AssistantViolation.non_latin_script)
        low = tr_lower(text)
        mentioned = [name for name, pattern in name_patterns if pattern.search(low)]
        if mentioned and not allow_names:
            add(AssistantViolation.named_student)
        if any(not any(name in src for src in cited) for name in mentioned):
            add(AssistantViolation.ungrounded_student)
        # Grup adı + öğrenci adı aynı cümlede: öğrenci o grubun üyesi olmalı. Canlı (2. tur):
        # "Aslı ipucusuz çözenler grubunda…" iki gruba birden atıfla ad denetimini geçiyordu.
        for stem, members in (groups or {}).items():
            if stem in low and any(name not in members for name in mentioned):
                add(AssistantViolation.ungrounded_student)
        key = " ".join(re.findall(r"\w+", tr_lower(text)))
        if key in seen:
            add(AssistantViolation.repetition)
        seen.add(key)
    return violations
