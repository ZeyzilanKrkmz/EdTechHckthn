# Zeynep — Backend & Integration Worklog

## ZEYNEP-BE-01 — Canonical kontratlar ve OpenAPI

**Durum:** done (2026-11-28) — OpenAPI dokümanı BE-02'de app ile birlikte üretilir (export script hazır, `app.main` bulununca otomatik yazar).

### Varsayımlar
- Canonical runtime kontratı `services/api/app/models.py` içindeki Pydantic v2 modelleridir. AGENTS.md §6'daki alan adları birebir korunur; ek alan yok.
- Tüm modeller `extra="forbid"` ile strict. Skorlar `0..100`, `confidence_delta` `0..50` tam sayı.
- Enum değerleri (topic, status, mood, zone, format, difficulty, teacher_flag) AGENTS.md örneklerinden türetildi; liste dışı değer gerekiyorsa worklog üzerinden istenir.
- `topic_mastery` anahtarları `Topic` enum'u (`kati_basinci`, `sivi_basinci`, `gaz_basinci`).
- Misconception etiketleri snake_case serbest string (seed'de yeni etiket eklenebilsin diye); izinli liste `KNOWN_MISCONCEPTIONS` sabitinde. Semra evaluator'da bu listeyi kullanır.
- `url` alanı `HttpUrl` yerine `^https?://` pattern'li string (normalizasyon fixture eşitliğini bozmasın diye).
- Generated TypeScript `packages/contracts/generated/contracts.ts` altına üretilir; `apps/web/src/types/generated.ts` Zilan'ın alanında olduğu için oraya kopyalama/üretim Zilan tarafından `npm` script'i ile yapılır.

### Beklenen çıktı
- `services/api/app/models.py` (domain + request/response + error modelleri)
- `packages/contracts/fixtures/*.json` (Semra, Gizem, Zilan doğrudan kullanır)
- `packages/contracts/schemas/contracts.schema.json`, `packages/contracts/openapi.json`, `packages/contracts/generated/contracts.ts`
- `packages/contracts/scripts/export_contracts.py` (tek komutla yeniden üretim)
- `tests/contract/` testleri

### Test sonucu
- `cd services/api && .venv/Scripts/python -m pytest` → **33 passed**
  - 15 fixture roundtrip, extra=forbid (üst + nested), skor 0..100, delta 0..50, performance_type enum, bilinmeyen topic anahtarı, resolved_tag tutarlılığı, float skor reddi, generated dosya güncellik kontrolü (`--check`).
- `tsc --strict --noEmit generated/contracts.ts` → OK

### Değişen dosyalar
- `services/api/app/models.py`, `services/api/app/__init__.py`
- `services/api/requirements.txt`, `requirements-dev.txt`, `pyproject.toml`
- `packages/contracts/{README.md, fixtures/*, schemas/contracts.schema.json, generated/contracts.ts, scripts/export_contracts.py}`
- `tests/contract/test_models.py`
- `.gitignore` (kök; entegrasyon dosyası)

### Entegrasyon notları
- **Zilan:** `packages/contracts/generated/contracts.ts` → `apps/web/src/types/generated.ts` olarak kopyalayın (elle düzenleme yok). Mock'lar için `packages/contracts/fixtures/*.json` kullanılabilir. `topic_mastery` tipi `Partial<Record<Topic, TopicMastery>>`; harita bölgeleri `ZONE_TOPIC` eşlemesiyle hesaplanır: `bataklik_gecidi→kati_basinci`, `derin_deniz_ussu→sivi_basinci`, `zirve_kampi→gaz_basinci`. `MasteryStatus` değerleri: `foggy | needs_simulation | in_progress | mastered`.
- **Semra:** `LearningEvidence` structured output şeması `schemas/contracts.schema.json#/$defs/LearningEvidence`. `resolved_tag` izinli listesi `app.models.KNOWN_MISCONCEPTIONS`. Model-level kural: `misconception_resolved=true ⇔ resolved_tag != null`. Simülasyon state enum'u `SimulationState`.
- **Gizem:** `performance_type ∈ {assisted, independent}`, skor 0..100, delta 0..50 CHECK constraint'leriyle aynı sınırlar. ID pattern'leri: `stu_*`, `cnt_*`, `ev_*`, `ses_*`. Seed doğrulaması için `StudentTwin.model_validate(...)` kullanılabilir; başlangıç durumu `fixtures/student_twin.initial.json`.
- Yeni misconception etiketi / enum değeri gerekirse worklog'unuza yazın, ben ekleyip yeniden üretirim.
- Demo sonrası kural önerisi (BE-04'te uygulanacak): `independent_score >= 70` ve aktif yanılgı yoksa `status=mastered`; `gaz_basinci` öğretmen onayına kadar `foggy` kalır.
