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

## ZEYNEP-BE-02 — FastAPI iskeleti ve endpoint stub'ları

**Durum:** done (2026-11-28)

### Varsayımlar
- Route'lar yalnızca `orchestration/` servislerini çağırır; iş kuralı servislerde. Servisler AI ve veri erişimi için `orchestration/ports.py` içindeki Protocol'leri kullanır.
- Semra/Gizem implementasyonları gelene kadar `orchestration/fakes.py` içindeki in-memory fake'ler kullanılır (başka ekibin klasörüne geçici kod yazılmaz).
- `GET /api/teacher/dashboard` ve `POST /api/demo/reset` opsiyonel `student_id` query parametresi alır (reset için varsayılan `stu_ece_8a`).
- CORS allow-list `CORS_ORIGINS` env değişkeninden (virgülle ayrılmış), varsayılan `http://localhost:5173`.
- Request ID: geçerli `X-Request-ID` header'ı varsa korunur, yoksa `req_<hex>` üretilir; hem header'da hem hata gövdesinde döner.
- Loglarda öğrenci mesajı yazılmaz; yalnız method, path, status, request_id, süre.

### Beklenen çıktı
- `app/main.py` (`create_app`), `app/dependencies.py`, `app/errors.py`, `app/routers/*`, `app/orchestration/{ports,fakes,services}.py`
- `packages/contracts/openapi.json`
- `tests/integration/test_api.py`: her endpoint için success + 404 + 422

### Test sonucu
- `cd services/api && .venv/Scripts/python -m pytest` → **77 passed** (33 kontrat + 44 API)
  - Her endpoint için success + 404 + 422; ek olarak 405, 409 (oturum/senaryo çakışması), 500 (detay sızdırmaz).
  - Evaluate idempotent (ikinci çağrı `duplicate=true`, skor tekrar artmaz); `assisted` bağımsız skoru artırmaz.
  - Reset sonrası skor 35, evidence 0, yanılgı geri gelir.
  - Request ID header propagation; CORS allow-list (izinsiz origin ve `*` reddedilir).
  - 422 cevabı ve access log öğrenci metnini içermez.
  - `/api/openapi.json` 7 kilitli path'i içerir; `/api/docs` (Swagger) açılır.
- `packages/contracts/openapi.json` üretildi (`export_contracts.py --check` testte doğrulanıyor).

### Değişen dosyalar
- `services/api/app/{main.py, dependencies.py, errors.py}`
- `services/api/app/routers/{common,health,twin,recommend,simulation,teacher,demo}.py`
- `services/api/app/orchestration/{ports,fakes,services}.py`
- `packages/contracts/openapi.json`
- `tests/integration/test_api.py`

### Çalıştırma
```bash
cd services/api
.venv/Scripts/python -m uvicorn app.main:app --reload   # http://localhost:8000/api/docs
```
Env: `CORS_ORIGINS` (virgüllü liste), `KIKO_FIXTURES_DIR` (fake store seed klasörü).

### Entegrasyon notları
- **Gizem:** Beklenen interface'ler `app/orchestration/ports.py` içinde: `StudentTwinRepository.get/list_all`, `ContentTwinRepository.list_by_topic`, `LearningEvidenceRepository.list_for_student/get_for_session/record_with_twin` (evidence + twin **tek transaction**, aynı `session_id` ikinci kez gelirse no-op), `SimulationSessionRepository.create/get/save`, `DemoResetService.reset`, `HealthProbe.health`. İmza değişikliği gerekirse worklog'a yazın. Twin skor hesabı (`apply_evidence`) backend'de; repository sadece verilen twin'i yazar.
- **Semra:** `KikoChatService.reply(session, student_message) -> KikoTurn(text, next_state, mood, fallback_used)` ve `EvidenceEvaluator.evaluate(session) -> EvaluationResult(evidence, fallback_used)`. `SimulationSession` dataclass'ı transcript (`list[ChatMessage]`) ve `state` taşır. Backend evaluator çıktısını tekrar doğrular: student_id/topic/scenario/performance_type eşleşmesi, quote'un transcript'te birebir geçmesi, `resolved_tag ∈ KNOWN_MISCONCEPTIONS`; aksi halde `evidence_rejected`. Hata sınıfları için önerim: timeout → `DomainError(ai_timeout)`, bozuk çıktı → `DomainError(ai_invalid_output)` (ya da kendi exception'larınız, ben çeviririm).
- **Zilan:** Hata gövdesi her zaman `ErrorResponse` (`error.code`, `error.message`, `error.request_id`). `X-Request-ID` header'ı expose edildi. Chat'te ilk mesajda `session_id` göndermeyin; dönen `session_id` ile devam edin. `state === "ready_to_evaluate"` olunca `/api/simulation/evaluate` çağrılır.
- Fake chat keyword tabanlıdır ve yalnızca geçici; gerçek state machine SEMRA-AI-03.

## Kapsam kararı — öğretmen görünümü (2026-11-28)

Ürün sahibi kararı: **ayrı login sayfası yok.** Öğrenci ↔ öğretmen geçişi ekrandaki bir switch ile yapılır. Proje büyütülmez.

- Backend: auth/login/rol endpoint'i eklenmez. `GET /api/teacher/dashboard` auth'suz çalışır (demo verisi sentetik).
- Temizlik: `packages/contracts/schemas/` (openapi.json ile aynı şemalar) ve kullanılmayan request fixture'ları kaldırıldı. Semra structured output şemasını `LearningEvidence.model_json_schema()` ile alır.

### CROSS_TEAM_REQUEST → Zilan
ZILAN-GAM-01 "öğrenci/öğretmen görünüm geçişi" bir header switch'i olarak yapılsın (route veya login yok). Öğretmen görünümü `GET /api/teacher/dashboard?student_id=stu_ece_8a` kullanır; switch'e geçildiğinde yeniden fetch edilirse yeni evidence sayfa yenilemeden görünür (ZILAN-GAM-05 kabul kriteri).

## ZEYNEP-BE-03 — Açıklanabilir recommendation motoru

**Durum:** done (2026-11-28)

### Varsayımlar
- Saf fonksiyon: `app/recommender.py` → `recommend(twin, topic, contents, limit, similarity=None)`. DB/AI erişimi yok.
- Puan: +10 taban, +45 aktif yanılgı eşleşmesi, +20 format tercihi, +15 süre ≤ dikkat süresi, +10 zorluk uyumu, dikkat süresini aşan her dakika −1 (en fazla −10).
- Hedef zorluk bağımsız skordan: `<30 easy`, `30–69 medium`, `≥70 hard` (Ece 35 → medium).
- Sıralama: skor ↓, similarity ↓ (yalnız eşit skorlarda), süre ↑, content_id ↑.
- Pedagojik hard kurallar: konu eşleşmesi zorunlu (similarity bunu aşamaz); dikkat süresine uyan bir içerik varsa ilk öneri ona uyar.
- `why` = `why_template` + format/süre gerekçesi (öğrenci adı kullanılmaz; Türkçe ek uyumu sorunu olmasın diye).

### Test sonucu
- `cd services/api && .venv/Scripts/python -m pytest` → **82 passed** (9 yeni recommender testi: tam puan dökümü, −10 tavanı, Ece ilk öneri ≤ 6 dk, ilk öneri dikkat süresine terfi, girdi sırasından bağımsız determinizm, hard filter > similarity, similarity yalnız eşitlik bozar, limit, API çıktısı = `recommend.response.json` fixture).

### Değişen dosyalar
- `services/api/app/recommender.py` (yeni), `app/orchestration/services.py` (stub → motor)
- `packages/contracts/fixtures/recommend.response.json` (gerçek motor çıktısı)
- `tests/integration/test_recommender.py`

### Entegrasyon notları
- **Gizem:** pgvector benzerlik skoru gelirse `similarity: dict[content_id, float]` olarak verilir; yalnız tie-breaker. ContentTwin seed'lerinde `duration_min`, `format`, `difficulty`, `target_misconception` doğru doldurulmalı; skor tamamen bunlara dayanıyor.
- **Zilan:** "Neden bu içerik?" için `why`; sinyal rozetleri için `matched_signals[].signal/points/detail`.

## Ek — Kiko enerji ödülü (2026-11-28)
- `apply_evidence` (`app/orchestration/services.py`): çözülen yanılgı → `energy_level +18` (Ece 62 → 80), çözülmeyen deneme → `+5` (çaba ödülü), üst sınır 100. Assisted/independent fark etmez; enerji mastery değil motivasyon sinyalidir. Kontrat değişmedi.
- Test: demo sonrası twin `student_twin.after_demo.json` ile birebir eşit; çözülmeyen denemede enerji 67, mood `concerned`, bağımsız skor 35 kalır. `pytest` → **84 passed**.
- **Zilan:** `kiko_state.energy_level` artışı "ödül" animasyonu için kullanılabilir (önceki ve sonraki twin farkı).

## Entegrasyon hazırlığı (2026-11-28)

### Gizem'in CROSS_TEAM_REQUEST'lerine cevap
1. **DB bağımlılıkları:** Tek dosya `services/api/requirements.txt`. BE-04'te `app/db/requirements.txt` içeriğini oraya ben taşırım; sen kendi dosyanda tutmaya devam et, merge sonrası silinir. `.gitignore` kökte, sahibi Zeynep (hazır).
2. **`feat/zeynep-backend` → `dev`:** PR #1 açık (BE-01..03). Merge edildiğinde haber verilecek; `dev`'i branch'ine merge et.
3. **Embedding:** MVP'de **embedding yok**. Recommender kural tabanlı; similarity yalnız tie-breaker ve opsiyonel. `CREATE EXTENSION vector` kalsın (teknoloji kararı), embedding kolonu eklenmesin. Gerekirse sonra ayrı migration.

### Port değişikliği (Gizem için önemli)
`LearningEvidenceRepository.record_with_twin(session_id, transcript_hash, evidence, updated_twin) -> bool`
- `transcript_hash` backend'de `app.orchestration.ports.transcript_hash(transcript)` ile hesaplanır (sha256 hex, 64 karakter, kanonik JSON). Tablodaki `transcript_hash` kolonu bu değeri alır.
- Aynı `(session_id, transcript_hash)` → no-op, `False` döner; yeni kayıt → `True`.

### Docker
- Kök `docker-compose.yml`: `api` (varsayılan), `postgres` (`--profile db`, Gizem'in `infra/postgres` tanımından), `ollama` (`--profile ai`, Semra finalize edecek). `web` Zilan'ın uygulaması gelince eklenecek.
- `services/api/Dockerfile` (python:3.12-slim, root olmayan kullanıcı, healthcheck), `.dockerignore`, `.env.example`.
- Doğrulama: `docker compose config` ✅ (3 servis). **`docker compose up --build` çalıştırılamadı: Docker Desktop bu makinede kapalıydı.** Build doğrulaması bekliyor.
- `pytest` → **85 passed**.

## Uçtan uca kontrol ve ikinci inceleme turu (2026-11-28)

### Docker (doğrulandı)
- `docker compose up --build -d` → `kiko-api-1` **healthy**, root olmayan `kiko` kullanıcısı.
- HTTP üzerinden Ece akışı (container'a karşı): health → twin 35 → öneri ≤ 6 dk → chat 3 tur (`depth_probe → density_transfer → ready_to_evaluate`) → evaluate (70, yanılgı kalktı, mastered, enerji 80, happy) → tekrar evaluate idempotent → öğretmen paneli (quote + reasoning + disclaimer) → reset (35, 0 evidence) → 404/422 hata formatı: **12/12 PASS**. Container loglarında öğrenci metni yok.
- `--profile db`: `pgvector/pgvector:pg16` healthy, PostgreSQL 16.16, `vector` 0.8.7.
- Not: compose'ta `POSTGRES_PASSWORD` zorunlu (`:?`) yapılırsa profil kapalıyken bile `docker compose up` interpolasyon hatası veriyor; bu yüzden `:-` kaldı. `--profile db` için `.env` içinde şifre şart.

### Gizem'in branch'i (salt okunur inceleme, `origin/feat/gizem-database` @ c1d0f9f)
- Gizem'in 32 DB testi benim compose Postgres'ime karşı: **32 passed**.
- `tables.py` izinli değerleri `app/models.py` enum'larıyla otomatik karşılaştırıldı: 9/9 eşleşiyor; LearningEvidence ve ContentTwin'in tüm kontrat alanları tabloda mevcut.
- `transcript_hash` CHECK (`^[0-9a-f]{64}$`) backend'in `transcript_hash()` çıktısıyla uyumlu.
- Ortam notu: `pip install` PyPI'dan zaman aşımına düştü (ağ); paketler tek tek kurulunca sorun kalmadı. Sürümler (alembic 1.20.1, SQLAlchemy 2.1.9, psycopg 3.3.9) mevcut.

### CROSS_TEAM_REQUEST → Gizem (bloklamıyor)
1. `tables.py` içindeki izinli değer tuple'ları `app/models.py` merge edildikten sonra oradan türetilsin (ör. `tuple(e.value for e in Topic)`) veya benim yaptığım gibi bir eşleşme testi eklensin; kayma riski kalmaz.
2. `learning_evidences (session_id, student_id)` FK'sı nedeniyle Postgres evidence repository'si Postgres session repository'siyle birlikte kullanılmalı (BE-04'te öyle bağlayacağım).
3. `record_with_twin` içinde twin satırı `SELECT ... FOR UPDATE` ile kilitlensin: aynı öğrencinin iki farklı oturumu aynı anda değerlendirilirse son yazan diğerinin skorunu ezmesin. Backend'in hesapladığı twin'i yazmadan önce mevcut `independent_score`'un değişmediğini kontrol etmek de yeterli (optimistic check).

### İkinci tur bulguları (düzeltildi)
1. **evidence_id artık backend'de atanıyor** (`ev_<session>`); evaluator'ın verdiği ID yok sayılıyor. Model her seferinde `ev_9021` dönse bile PK çakışması olmaz.
2. **Tamamlanmış oturuma chat → 409 conflict.** Evidence oluştuktan sonra transcript donuk kalır.
3. **Eşzamanlı evaluate:** `record_with_twin` `False` dönerse cevap `duplicate=true`.
4. **Anlamsız kısa alıntı reddi:** `student_quote` en az 8 karakter (`evidence_rejected`).
- Yeni testler: sabit ID'li evaluator (2 oturum → 2 farklı evidence), kısa alıntı, uydurma alıntı, tamamlanmış oturum 409, yarış durumu. `pytest` → **90 passed**.

## CROSS_TEAM_REQUEST → Zilan: frontend tiplerini canonical kontrata geçir (2026-11-28)

`origin/feat/zilan-gamification` @ 006466b `apps/web/src/api/types.ts` gerçek backend'le uyumsuz (MSW mock'ta çalışıyor, gerçek API'de bozulur). Kontrat `dev`'de (PR #1 merge edildi).

**Yapılacak:** `packages/contracts/generated/contracts.ts` → `apps/web/src/types/generated.ts` olarak kopyala (elle düzenleme yok), `src/api/types.ts` yerine onu import et. MSW handler'ları için `packages/contracts/fixtures/*.json` kullan.

| Endpoint | Şu an (types.ts) | Kontrat | Etki |
|---|---|---|---|
| `POST /api/simulation/chat` istek | `performance_type` yok | **Sunucu belirler** (senaryodan; `derin_deniz_baraj_01` = independent). Alanı göndermeyin; gönderilirse senaryoyla aynı olmalı, yoksa **409** | Gönderilmezse sorun yok (güncellendi, aşağıya bkz.) |
| `POST /api/simulation/chat` istek | `session_id: string` zorunlu | İlk mesajda **gönderme**; cevaptaki `session_id` ile devam | Boş string → 422 |
| `POST /api/simulation/chat` cevap | `kiko_message`, `mood` | `reply: {role: "kiko", text}`, `kiko_mood`, `turn_index` | Kiko mesajı görünmez |
| `POST /api/simulation/evaluate` istek | `{session_id, student_id, scenario_id}` | `{student_id, session_id}` (fazla alan yasak) | **422** |
| `POST /api/simulation/evaluate` cevap | `{evidence, twin}` | + `duplicate`, `fallback_used` | `duplicate=true` iken kutlamayı tekrar gösterme |
| `POST /api/simulation/chat` hata | — | Tamamlanmış oturuma mesaj → **409 conflict** | Yeni görev başlat |
| `POST /api/recommend` cevap | `matched_signals: string[]` | `[{signal, points, detail}]`; ayrıca `student_id`, `topic` | Sinyal rozetleri bozulur |
| `GET /api/teacher/dashboard` | düz alanlar (`topic`, `assisted_score`, …) | `{generated_at, ai_disclaimer, students: [{student_id, name, grade, topic_mastery: {<topic>: TopicMastery}, evidences}]}` | Öğretmen paneli |
| `POST /api/demo/reset` cevap | `{status}` | `{status, student_id, independent_score, evidence_count}` | uyumlu (fazlası) |
| `TopicStatus` | 3 değer | + `in_progress` | çözülmüş ama skor < 70 |
| `resolved_tag`, `target_misconception` | `string` | `string \| null` | null kontrolü |
| Hatalar | — | Her zaman `{error: {code, message, request_id}}` | hata mesajı için `error.message` |

- Önceki isteğin ("Ece twin'ine `kati_basinci` / `gaz_basinci` ekle"): **zaten var** — `fixtures/student_twin.initial.json` üç konuyu da içerir (katı: mastered, sıvı: needs_simulation, gaz: foggy).
- Gerçek backend testi: `docker compose up --build` (API `http://127.0.0.1:8000`, CORS `http://localhost:5173` izinli) + `VITE_USE_MOCK=false VITE_API_BASE_URL=http://127.0.0.1:8000`.
- Diğer 4 isteğin (profil kaydetme, ContentTwin doğrulama alanları, XP/rozet, öğretmen kararı) ekip kararı bekliyor; sonuç buraya yazılacak.


## Gizem'in mesajına cevap (2026-11-28)

| Konu | Durum |
|---|---|
| PR #2 incelemesi | ✅ GitHub'da yorum bırakıldı. Mevcut içerik (DB-01) uyumlu: 32/32 test root compose Postgres'te geçti, enum eşleşmesi 9/9. |
| `dependencies.py` → `postgres_repositories()` | ⏳ **Kod GitHub'da yok.** PR #2'de yalnız DB-01 var (`c1d0f9f`); `app/repositories/`, `app.db.seed`, `data/seeds/` push'lanmamış. Push + PR #2 merge sonrası bağlanacak. |
| Dockerfile `data/seeds` → `/data/seeds`, compose `DATABASE_URL` + `depends_on: postgres`, başlangıçta `alembic upgrade head` + `python -m app.db.seed` | ⏳ Aynı sebeple bekliyor (olmayan klasörü `COPY` build'i kırar). Seed'ler gelince entrypoint olarak eklenecek. |
| Paketler `services/api/requirements.txt`'ye | ✅ Taşındı (alembic 1.20.1, psycopg[binary] 3.3.9, SQLAlchemy 2.1.9). Merge sonrası `app/db/requirements.txt`'yi silebilirsin. |
| Eski skora dayanan yazım → 409 | ✅ Port'a `StaleTwinError` eklendi (`app/orchestration/ports.py`). **Repository kendi exception'ı yerine bunu fırlatmalı ve hiçbir şey yazmamalı.** Backend twin'i yeniden okuyup 3 kez dener; olmazsa `409 conflict` döner, oturum `completed` olmaz → istemci evaluate'i güvenle tekrar dener. 2 test eklendi. |
| ce00931 için PR | ✅ PR #4 açık. |
| `cnt_sivi_04` adresi değişirse fixture | ✅ Fixture'lar bende; yeni URL'yi seed'de netleştirince yaz, `content_twin.example.json` + `recommend.response.json` + fake store aynı anda güncellenir (recommender testi fixture'ı karşılaştırıyor). |
| **Güvenlik: `performance_type` istemciden geliyor** | ✅ **Düzeltildi.** Artık senaryo kaydı belirliyor (`SCENARIOS`: `derin_deniz_baraj_01` = independent, `derin_deniz_destekli_01` = assisted). İstemci göndermezse senaryonun türü; farklı gönderirse 409. Oturum ortasında değiştirme de 409. Kontrat değişmedi. 3 test eklendi. |
| **Güvenlik: endpoint'lerde kimlik doğrulama yok** | ⚠️ **Bilinçli kabul edilen risk (ürün kararı: login yok, MVP).** Azaltımlar: tüm portlar yalnız `127.0.0.1`'e bağlı, CORS allow-list, veri sentetik. Production'a çıkmadan önce auth + rol (öğrenci yalnız kendi twin'i, `/demo/reset` ve `/teacher/*` yalnız öğretmen) zorunlu. |

`pytest` → **95 passed**.

## ZEYNEP-BE-04 (veritabanı yarısı) — Postgres entegrasyonu (2026-11-28)

**Durum:** done (DB). AI yarısı Semra'yı bekliyor.

### Yapılanlar
- PR #5 (Gizem DB-02..05) incelendi ve merge edildi. Benim API test paketi Gizem'in `postgres_repositories()` ile çalıştırıldı: 65/66 (tek fark `health.database == "ok"`, doğru davranış).
- `app/dependencies.py`: `DATABASE_URL` varsa `postgres_repositories()`, yoksa `memory_repositories()` (aynı `data/seeds`). Benim `InMemoryStore`/`SessionRepoView` fake'leri ve fixture yükleyicisi **silindi**; `fakes.py` artık yalnız sahte AI (260 → 109 satır). `KIKO_FIXTURES_DIR` kaldırıldı.
- `services/api/Dockerfile`: `data/seeds` → `/data/seeds`, `docker-entrypoint.sh` (DATABASE_URL varsa `alembic upgrade head` + `python -m app.db.seed`, sonra uvicorn), healthcheck `start-period=30s`.
- `docker-compose.yml`: `postgres` artık varsayılan servis (profil yok); `api` → `DATABASE_URL` (iç ağ `postgres:5432`) + `depends_on: service_healthy`. `POSTGRES_PASSWORD` zorunlu: **ilk kurulumda `cp .env.example .env` ve şifre gir** (harf/rakam; URL içine gömülüyor).
- `.gitattributes`: `*.sh` ve `Dockerfile` LF (Windows checkout'ta entrypoint bozulmasın).

### Doğrulama
- `pytest` → **95 passed** (memory repository ile).
- `docker compose up --build -d` → postgres healthy → api: `alembic upgrade head` → `seed` → healthy; `/api/health` → `database: ok`.
- HTTP Ece akışı container'a karşı: **11/11 PASS**.
- Postgres satırları: `learning_evidences` 1 kayıt (independent, +35, transcript_hash dolu), `topic_mastery` sıvı 70/mastered, `content_twins` 24.
- **Kalıcılık:** evaluate → `docker compose restart api` → skor 70, enerji 80, dashboard'da 1 evidence (seed tekrar çalıştı, ilerlemeyi ezmedi).
- API ve Postgres loglarında öğrenci metni: 0.

### Ekip için not
- Docker ile çalışan herkes (Zilan, Semra) bir kez `cp .env.example .env` yapıp `POSTGRES_PASSWORD` doldurmalı; yoksa compose açık bir hata mesajıyla durur.
- Docker'sız geliştirme değişmedi: `cd services/api && .venv/Scripts/python -m uvicorn app.main:app --reload` → memory repository.
- **Gizem:** `infra/postgres/docker-compose.yml` artık kök compose'a taşındı; istersen kaldırabilirsin (ya da yalnız DB testleri için tut).

## Kontrat v2.0.0 — öğretmen girişli profil ve içerik süresi kaldırıldı (2026-11-28)

**Ürün kararı (Zeynep):** Öğretmen öğrenci hakkında dikkat süresi / format tercihi / güçlü-zayıf yön girmeyecek; bu veriler gerçekte girilmez ve ölçülmez. İçerik süresi (`duration_min`) de ölçülmüyor (Gizem'in önerisi). İkisi de kontrattan, puanlamadan ve `why` metninden çıktı.

### Kontrat değişikliği (`app/models.py`, `CONTRACT_VERSION = "2.0.0"`)
- `StudentTwin.learning_profile` **kaldırıldı** (preferred_formats, attention_span_min, strengths, challenges).
- `ContentTwin.duration_min` **kaldırıldı**.
- `SignalType`: `base`, `misconception_match`, `difficulty_fit`, `active_format` (eskiler: `format_preference`, `attention_span_fit`, `duration_penalty` kalktı). `MatchedSignal.points` 0..50, `Recommendation.score` 0..100.
- **Geçiş:** eski seed/DB satırlarından gelen `learning_profile` ve `duration_min` anahtarları model tarafından sessizce atılır (başka her fazla alan hâlâ reddedilir). `LearningProfile` sınıfı yalnız `postgres.py` import'u kırılmasın diye geçici olarak duruyor, kontratın parçası değil. Gizem'in PR'ı merge olunca ikisini de sileceğim.

### Yeni öneri puanlaması (yalnız ölçülmüş veri, toplam 100)
| Sinyal | Puan | Dayanak |
|---|---|---|
| base | 10 | Konu filtresi |
| misconception_match | 50 | Öğrencinin aktif yanılgısı |
| difficulty_fit | 25 | Bağımsız skordan hedef zorluk (<30 kolay, <70 orta, ≥70 zor) |
| active_format | 15 | interactive_sim / experiment ("deneyerek gör") |
- Yanılgıyı hedefleyen içerik her zaman hedeflemeyenin önüne geçer (en az 60 > en fazla 50). Dikkat süresine göre "ilk öneriyi öne alma" kuralı kalktı.
- **Demo kriteri değişikliği:** "Ece için ilk öneri 6 dakikadan uzun değil" → **"Ece'nin ilk önerisi aktif yanılgısını (`sivi_basinci_kap_sekline_baglidir`) hedefler."** AGENTS.md'yi agentlar değiştiremez; §6 StudentTwin örneği, ZEYNEP-BE-03 puan tablosu ve bu kriter ekip tarafından güncellenmeli.

### Test
- `pytest` (backend) → **97 passed**. Recommender testleri yeni kurallara göre yeniden yazıldı; `test_api_matches_contract_fixture` → `test_api_returns_valid_explainable_recommendations` (yapı + kurallar, seed'e birebir bağlı değil) ve `test_contract_example_is_what_the_engine_produces` (fixture, kontrat örneklerinden üretilir).
- `tests/database` benim değişikliğimle: bellek varyantları geçiyor, **Postgres varyantları kırılıyor** (`seed.student_columns` → `KeyError: 'learning_profile'`, `test_seed` eski kısa-öneri kriteri). → Gizem'in PR'ı ile **birlikte merge edilmeli.**

### CROSS_TEAM_REQUEST → Gizem (birlikte merge)
1. Migration `0002`: `student_twins`'ten `preferred_formats`, `attention_span_min`, `strengths`, `challenges` (+ ilgili CHECK'ler); `content_twins`'ten `duration_min` (+ `duration_min_positive`) ve `duration_verified` kolonlarını kaldır. Downgrade'de geri ekle.
2. `data/seeds/student_twins.initial.json`: `learning_profile` bloğunu sil. `data/seeds/content_twins.json`: `duration_min`, `duration_verified` sil.
3. `app/db/seed.py`: `student_columns()` artık `learning_profile` açmasın; `load_contents()` `_METADATA`'dan `duration_verified` çıksın.
4. `app/repositories/postgres.py`: `_twin()` içinde `LearningProfile` kullanımı ve import'u kalksın.
5. `tests/database/test_seed.py`: "short first recommendation" → "ilk öneri aktif yanılgıyı hedefler".
6. Seed'deki gerçek içerikler serbestçe değişebilir: API testi artık seed içeriğine birebir bağlı değil.

### CROSS_TEAM_REQUEST → Zilan
- `generated/contracts.ts` (v2) yeniden kopyalanmalı. Öğrenci tarafında "Dikkat süren 6 dakika / en fazla 3 kısa içerik" filtresi, süre etiketleri ve öğretmen "Öğrenci Profilleri" formundaki dikkat süresi/format/güçlü-zayıf yön alanları kaldırılmalı. Yeni sinyal: `active_format` (öğrenci dili önerisi: "Deneyerek öğren").

### Gizem'in sorularına cevap
1. **Fixture testi:** birebir karşılaştırma gerekmiyor; artık yapı + kural kontrolü yapılıyor. Fixture'lar kontrat örneği olarak kalıyor, seed'den bağımsız. Yeni `cnt_sivi_04` (U Borusu, YouTube) için fixture güncellemesi gerekmiyor.
2. **Süre:** kaldırıldı (yukarıda). Kriterin yerine: ilk öneri aktif yanılgıyı hedefler.
3. **İçerik sonrası kontrol:** yeni endpoint gerekmez; mevcut `/simulation/chat` + `/simulation/evaluate` ayrı bir senaryo türüyle (ör. `icerik_kontrol_<content>`) kullanılabilir (Semra'nın state machine'i). Kanıtta kaynak içerik için **isteğe bağlı** `source_content_id` alanı önerilir; özellik yapılırken kontrata (v2.1) eklenir, şimdi değil. Performans türü **assisted** olmalı: içerik izlendikten hemen sonraki cevap destekli performanstır; yalnız `assisted_score`'u artırır, bağımsız ustalık yine bağımsız Kiko görevinden gelir.
4. **MVP kapsamı:** "Keşfet" listesi sığar (mevcut `/recommend` ile `limit` artırılarak yapılabilir, yeni endpoint gerektirmez — Zilan). İpucu kartı ve altyazı tercihi MVP sonrası: ipucu kartı assisted/independent anlamını değiştirir (Semra), altyazı tercihi öğrenci tarafı tercih toplamayı gerektirir (az önce kaldırdığımız türden veri).

### Kontrat v2 birleştirme (2026-11-28)
- PR #8 (kontrat v2) ve PR #7 (Gizem: migration 0002, gerçek içerik, seed) birlikte merge edildi. Birleşik hâl: backend 97, DB 90 passed / 2 skipped (Postgres), kontrat dosyaları güncel.
- Docker (mevcut volume): `alembic upgrade head` → 0002, eski 6 kolon kalktı, 24 gerçek içerik; HTTP Ece akışı 11/11. Ece'nin ilk önerisi: `cnt_sivi_04` "Sıvı Basıncı ve Derinlik: U Borusu" (YouTube), aktif yanılgıyı hedefliyor.
- Geçiş kodu kaldırıldı (`_drop_legacy`, `LearningProfile`): `learning_profile` / `duration_min` artık her bilinmeyen alan gibi reddediliyor (yeni test). Backend 98 passed, DB testleri exit 0.

## ZEYNEP-BE-04 (AI yarısı) — gerçek Kiko bağlantısı + K-013 (2026-11-29)

Semra'nın PR #11 notu (P2, sağlık, K-013) ve entegrasyon yorumundaki Zeynep maddeleri 1–4.

### Ne değişti
- `app/dependencies.py`: `FakeKikoChat`/`FakeEvidenceEvaluator` yerine `build_chat_service(ai)` ve `build_evidence_evaluator(ai)`; ayarlar `AISettings.from_env()`. Eksik AI ayarında uygulama açılmaz (`AIConfigError`, Semra'nın kuralı). `orchestration/fakes.py` silinmedi: `tests/database` (Gizem) kullanıyor.
- `app/orchestration/ai_health.py` (yeni): `/api/health` → `ai`: MOCK_MODE → `mock`; model `GET /models` cevap veriyor → `ok`; model kapalı + yedek açık → `degraded` (genel durum `ok`); model kapalı + STRICT_AI → `unavailable` (genel durum `degraded`). 1,5 sn zaman aşımı, 5 sn önbellek; öğrenci verisi gönderilmez.
- `app/errors.py`: `AIError` ailesi → `ai_unavailable` 503, `ai_timeout` 504, `ai_invalid_output` 502 (yalnız STRICT_AI'da istemciye ulaşır). Önce 500 `internal_error` dönüyordu.
- `app/orchestration/services.py` `_ground_evidence`: **K-013** — değerlendirici türü yalnız **düşürebilir** (independent → assisted); yükseltme hâlâ `evidence_rejected`. `apply_evidence` assisted kanıtta yalnız destekli skoru artırır, bağımsız skoru ve yanılgı etiketini değiştirmez.
- `docker-compose.yml` `api` + `.env.example`: `LLM_BASE_URL` (varsayılan `http://host.docker.internal:11434/v1`, Ollama sunum makinesinde), `LLM_MODEL=qwen3:8b`, `LLM_EXTRA_BODY`, `LLM_TIMEOUT_S=12`, `MOCK_MODE=false`, `DEMO_FALLBACK=true`, `STRICT_AI=false`, `EVALUATOR_LLM=false`, **`EVIDENCE_HINT_DOWNGRADE=true`**, `extra_hosts: host.docker.internal:host-gateway`. Bulut yedeği (`LLM_FALLBACK_*`) `.env.example`'da kapalı.
- Testler: `tests/conftest.py` (ortak; AI ayarı yoksa `MOCK_MODE=true` varsayılanı — yalnız `setdefault`), `tests/{integration,contract}/conftest.py` (bellek deposu), `packages/contracts/scripts/export_contracts.py` OpenAPI üretirken `MOCK_MODE` varsayılanı. Yeni `tests/integration/test_ai_wiring.py` (13 test): gerçek Kiko bağlı, ayar eksikse açılmama, sağlık 4 durum, STRICT_AI 503/504/502 (öğrenci metni yankılanmaz), DEMO_FALLBACK görevi sürdürür, K-013 düşürme kabul / yükseltme red, compose varsayılanları geçerli. `test_evaluate_success_updates_twin` artık alıntının öğrencinin kendi cümlesi olduğunu kontrol ediyor (hangi cümle seçildiği değerlendiricinin işi).

### Doğrulama
- Backend `pytest` → **110 passed**. DB testleri (Postgres) → geçti. Kontratlar güncel.
- `tests/ai` → 426 passed, **2 beklenen başarısız**: (1) `test_hinted_session_through_backend_keeps_independent_score` **XPASS(strict)** — K-013 artık çalışıyor; Semra'nın notuna göre xfail işaretini o kaldırır. (2) `test_refused_connection_maps_to_ai_unavailable` (Windows; PR #11'de düzeliyor).
- Docker (`docker compose up --build`, Ollama yok): container healthy, `/api/health` → `ai: degraded`; HTTP Ece akışı **11/11**; ipuçlu oturum → `assisted`, bağımsız 35 kalır, destekli 100; tur süresi ~0,03 sn; loglarda öğrenci metni yok.

### CROSS_TEAM_REQUEST → Semra
- PR #11'de `test_hinted_session_through_backend_keeps_independent_score` üzerindeki `xfail(strict=True)` kaldırılmalı (K-013 backend izni bu PR'da).
- `tests/ai`'yi varsayılan `testpaths`'e ekleme isteğin: xfail işareti kalkınca ekleyeceğim (şimdi eklenirse varsayılan komut kırmızı olur).
- Testlerin `build_backend()`'i yalnız depolar için çağırıyor; ileride `build_repositories()` kullanırsan AI ayarına bağımlılık kalkar (zorunlu değil, `tests/conftest.py` bunu karşılıyor).

### Açık kalanlar (benim alanım, bu PR'da yok)
- ~~Evaluate ile eşzamanlı chat yarışı~~ → kapatıldı (aşağıda).
- ~~Veritabanı kapalıyken Docker healthcheck'in "healthy" görmesi~~ → kapatıldı (aşağıda).
- Compose'a `web` servisi (Zilan'ın `apps/web/Dockerfile`'ı gelince).

## Açıkların kapatılması — oturum yarışı ve container sağlığı (2026-11-29)

### 1. Evaluate ile eşzamanlı chat yarışı
**Sorun:** Bir chat turu sürerken gelen evaluate, transcript T1 için evidence yazabiliyordu. Bu sırada chat T2'yi ekleyince oturum kaydı (`save`) 409 veriyordu. Sonuçta evidence vardı ama oturum hiç `completed` olmuyordu; öğrenci donmuş görevde konuşmaya devam edebiliyordu.
**Çözüm (`app/orchestration/services.py`):**
- Aynı oturumun chat ve evaluate istekleri sıraya giriyor. 64 kilitlik sabit havuz kullanılıyor (`crc32(session_id) % 64`); bellek kullanımı sınırlı, farklı oturumlar birbirini beklemiyor (havuz çakışması hariç).
- `_ensure_open`: chat, oturum `completed` değilse bile evidence var mı diye bakıyor. Varsa oturumu `completed`'a çekiyor (onarım) ve 409 dönüyor.
- Evaluate'in duplicate yolu da `completed` olmayan oturumu onarıyor. `record_with_twin` `False` dönse bile (başka istek kazandı) oturum `completed` yapılıyor.
- Sınır: kilit yalnız süreç içi çalışıyor (API tek uvicorn worker'ıyla çalışıyor). Birden fazla süreçte evidence kontrolü ve repository'nin transcript-önek kontrolü chat'i yine reddediyor; yarışın kapanma noktası onarım.

### 2. Veritabanı kapalıyken container "healthy"
**Sorun:** HEALTHCHECK yalnız 200'e bakıyordu; `/api/health` DB kapalıyken de 200 dönüyor (UI hangi parçanın düştüğünü gösterebilsin diye).
**Çözüm:** `app/healthcheck.py` (yeni). Dockerfile `python -m app.healthcheck` kullanıyor. Container `api=ok` ve `database ≠ unavailable` iken sağlıklı. AI kapalıyken sağlıklı kalıyor: restart Ollama'yı geri getirmez, yedek mod demoyu sürdürüyor. Endpoint davranışı ve kontrat değişmedi.

### Doğrulama
- Yeni `tests/integration/test_session_races.py` (13 test). Yarış testleri eski `services.py` ile **5/5 kırmızı**, yenisiyle yeşil.
- Backend `pytest` → **123 passed** (110 → 123). DB testleri compose Postgres'e karşı → **90 passed, 2 skipped**. `export_contracts.py --check` → güncel. `tests/ai` → 426 passed, 2 bilinen kırmızı (Semra PR #11; değişmedi).
- Docker: `docker compose up --build` → healthy. `postgres` durdurulunca api ~80 sn'de `unhealthy` (`/api/health`: `database: unavailable`, HTTP 200). Postgres açılınca tekrar `healthy`. HTTP Ece akışı: 35 → 70, ikinci evaluate `duplicate`, bitmiş oturuma chat 409, reset 35/0.

### Değişen dosyalar
- `services/api/app/orchestration/services.py`, `services/api/app/healthcheck.py` (yeni), `services/api/Dockerfile`
- `tests/integration/test_session_races.py` (yeni), `docs/worklogs/zeynep.md`

## Semra'nın PR #11 istekleri ve yeni AI işleriyle uyum (2026-11-29)

PR #11 (`origin/feat/semra-ai` @ 73bc711: SEMRA-AI-07 "tahmin" dili, `answer_request` niyetleri, `test_api_wiring`, `app.ai.warmup`) takip edildi. PR yorumundaki Zeynep maddeleri 1–4 (gerçek Kiko bağlantısı, `AIError` çevirisi, compose LLM env'leri, `.env.example`) ve K-013 zaten PR #9'da (4521c7d). Bu turda kalanlar yapıldı:

### Ne değişti
- **Kontrat fixture'ı (CROSS_TEAM_REQUEST 2, K-002/K-018):** `packages/contracts/fixtures/simulation_chat.response.json` artık gerçek Kiko açılışı. Yanılgıyı Kiko kendisi, "tahminim var ama emin değilim" diye ortaya atıyor (`depth_probe`, `curious`, `turn_index` 1, `fallback_used` false). Metin, PR #11 kodunun `Başlayalım!` cevabından birebir alındı. Alan adları aynı.
- **Ortak kalite kapısı (CROSS_TEAM_REQUEST 4):** `services/api/pyproject.toml` içine `[tool.ruff]` (line-length 100, py312, `E,F,W,I,B,UP`; FastAPI `Depends` için `B008` hariç) ve `[tool.mypy]` (strict, pydantic eklentisi; kapsam `app/ai`, `app/simulation`, `app/orchestration`, `app/errors.py`, `app/healthcheck.py`) eklendi. Benim alanım bu ayarla temiz (`ruff format` uygulandı, 2 mypy düzeltmesi). Başka sahiplerin dosyalarına dokunulmadı; Gizem'in alanı (`app/db`, migration'lar) hazır olduğunda kapsama girer.
- **Model ısınması:** `docker-entrypoint.sh`, `MOCK_MODE` değilken ve `AI_WARMUP=true` iken `python -m app.ai.warmup`'ı **arka planda** çalıştırıyor. Açılışı bloklamıyor; model yoksa yalnız log yazıyor. `app/ai/warmup.py` henüz `dev`'de değil; dosya yoksa adım atlanıyor, PR #11 merge edilince kendiliğinden devreye giriyor. Compose ve `.env.example`'a `AI_WARMUP=true` eklendi.

### Doğrulama
- Benim branch'im: backend `pytest` → **123 passed**, kontratlar güncel, `mypy` → 0 hata, ruff temiz.
- **Deneme merge'ü** (geçici worktree: bu branch + `origin/feat/semra-ai`): çakışma yok. Backend 123 passed. `tests/ai` 560 passed, 1 skipped, 1 xfailed, **1 failed** (aşağıdaki beklenen XPASS). Ortak ruff, format ve mypy Semra'nın koduyla birlikte temiz.
- Docker (birleşik ağaçtan imaj, Ollama erişilemez): log `kiko: ai warmup (background)` → `warmup failed error=AIUnavailableError`, uvicorn hemen açıldı, container `healthy`, `/api/health` → `ai: degraded`.

### CROSS_TEAM_REQUEST → Semra
1. `tests/ai/test_evidence_honesty.py::test_hinted_session_through_backend_keeps_independent_score`: K-013 backend'de (PR #9). `dev` ile birleşince **XPASS(strict) → kırmızı**; xfail işaretini kaldır.
2. `tests/ai/test_api_wiring.py::test_strict_ai_surfaces_model_outage_as_domain_error`: `AIError` çevirisi PR #9'da var. Windows'ta kapalı porta bağlanmak 2 sn'lik `LLM_TIMEOUT_S`'e takıldığı için cevap **504 `ai_timeout`** oluyor (testin beklediği 503 değil; `--runxfail` ile doğrulandı). Test `status in {503, 504}` ve `code in {ai_unavailable, ai_timeout}` kabul etmeli ya da timeout bağlantı süresinden uzun olmalı. Sonra xfail kaldırılmalı.
3. İkisi kalkınca `tests/ai`'yi varsayılan `testpaths`'e eklerim (söz verildiği gibi).
4. Ortak lint ayarı artık `pyproject.toml`'da. `.claude/kalite/kontrol.sh` aynı ayarları kullanırsa sonuçlar herkeste aynı olur.

### Bilerek yapılmayanlar
- Öğretmen karar düğmeleri ("onayla / daha fazla kanıt iste"): kilitli API'de olmayan yeni bir endpoint ve kontrat değişikliği gerektiriyor. Ekip kararı bekliyor (Semra O7/O8).
- Compose `web` servisi: Zilan'ın `apps/web/Dockerfile`'ı bekleniyor.

## ARCHITECTURE_CHANGE_REQUEST — OYSS kazanım uçları (2026-11-29)

**Neden:** OYSS kazanım sonucu yükleme özelliği (`docs/specs/oyss-kazanim-spec.md`, demoya yetişecek: OYSS-K10)
kilitli API'de (AGENTS.md §7) olmayan uçlar ve modeller gerektiriyor. Teknoloji kararı değişmiyor (§4); yeni
kütüphaneler yalnız Excel okumak ve güvenli XML için: `openpyxl`, `defusedxml`, dosya yükleme için `python-multipart`.
Semra'nın öğretmen paneli planındaki Z-1 (K-021) ile tek istek olarak sunulur; sınıf yolları onunla aynı ailededir.

**Eklenecek uçlar (yalnız ekleme; mevcut uçların ve alanların hiçbiri değişmez):**

| Metot | Uç | Amaç | Dilim |
|---|---|---|---|
| POST | `/api/teacher/exams/preview` | OYS raporlarını oku, hiçbir şey saklamadan önizleme döndür (sha256 dahil) | Demo |
| POST | `/api/teacher/exams/confirm` | Dosyalar yeniden gönderilir, sha256 karşılaştırılır, sonuçlar kaydedilir | Demo |
| GET | `/api/teacher/students/{studentId}/outcomes` | Öğrencinin sınav kazanım sonuçları | Demo |
| GET | `/api/teacher/classes/{classId}/outcomes` | Sınıf kazanım özeti, en çok zorlanılan kazanım, öneriler (eşik parametresi) | Demo |
| POST | `/api/students` | "Yeni öğrenci ekle" (OYSS-K8 başlangıç durumuyla) | Demo |
| POST | `/api/teacher/assignments` | Öneriden atama | Demo sonrası |

**Etkiler:**
- Kontrat sürümü K-021 değişiklikleriyle birlikte artar; `StudentTwin` dahil mevcut modeller aynı kalır. `full_name`
  yalnız veritabanında (`student_twins.full_name`), kontrata girmez.
- `/api/demo/reset` sınıfın OYSS verisini ve eklenen öğrencileri de siler.
- Kimlik doğrulama yok (mevcut ürün kararı). Bu yüzden demo yalnız sentetik dosyalarla yapılır; gerçek MEB dosyası
  kullanımı giriş yetkisi ve KVKK aydınlatması gelene kadar kapsam dışıdır.

**Onay:** ekip (Semra, Gizem, Zilan). Onay gelene kadar kod yazılmaz; görevler `docs/specs/oyss-kazanim-gorevler.md`.

## ZEYNEP-BE-06 + BE-07 (+ BE-08/09/11 bellek sürümü) — OYSS demo dilimi (2026-11-29)

**Durum:** başladı. Ekip onayı (ARCHITECTURE_CHANGE_REQUEST) henüz gelmedi; ürün sahibinin "başla" kararıyla
`feat/zeynep-backend`'de ilerleniyor, `dev`'e onaydan sonra girer.

### Varsayımlar
- Kontrat yalnız ekleme: `CONTRACT_VERSION` 2.0.0 → 2.1.0; mevcut modeller ve alanlar aynı.
- K-021 G-1/G-6 henüz yok. Sınıf kimliği `cls_8a` (K-021 ile aynı), sınıf listesi ve tam adlar Gizem'in DB-06'sı
  gelene kadar **benim alanımda geçici bellek adaptörüyle** (`app/orchestration/oyss_memory.py`) tutulur;
  Gizem'in koduna dokunulmaz. Port imzaları `app/orchestration/ports.py`'de.
- Excel okuyucu ve hesaplar saf fonksiyonlar: `app/oyss/` (yeni paket, sahibi Zeynep).
- Yeni öğrenci bellek modunda Kiko görevine giremez (twin Gizem'in deposunda değil); DB-06 ile kalkar.

### Beklenen çıktı
- Kontrat + OpenAPI + TS + fixture'lar; 5 demo ucu (önizleme, onay, öğrenci kazanımları, sınıf özeti, öğrenci oluşturma).
- `tests/integration/test_oyss.py`: sentetik raporlarla kabul kriterleri (BE-07/08/09/11).

### Sonuç (2026-11-29)
**Durum:** BE-06, BE-07 done; BE-08, BE-09, BE-11 **bellek sürümüyle** done (Postgres: GIZEM-DB-06 bekliyor). BE-10 (uçtan uca) testlerin içinde; tek komut: `pytest`.

**Ne değişti**
- Kontrat 2.1.0 (yalnız ekleme): `ExamPreviewResponse`, `ExamConfirmResponse`, `StudentOutcomesResponse`,
  `ClassOutcomesResponse`, `CreateStudentRequest/Response` ve yardımcı modeller; OpenAPI + TS + 4 fixture.
- Uçlar: `POST /api/teacher/exams/preview`, `POST /api/teacher/exams/confirm` (dosyalar + `sha256` listesi yeniden gönderilir),
  `GET /api/teacher/students/{id}/outcomes`, `GET /api/teacher/classes/{id}/outcomes?exam_id&threshold`, `POST /api/students` (201).
- `app/oyss/parser.py`: etiketle okuma, boş puanı atlama, TOPLAM kontrolü, Asıl/Mazeret aynı sınav; güvenlik: 2 MB dosya,
  20 MB açılmış boyut, sıkıştırma oranı ≤ 100, ≤ 200 zip üyesi, makrolu çalışma kitabı reddi, `defusedxml` (XXE reddi).
- `app/oyss/analysis.py`: öğrenci kazanım oranı (Decimal), sınıf özeti, en çok zorlanılan (≥ 5 öğrenci), öneri ve sayısal gerekçe.
- `app/orchestration/oyss_service.py` + port'lar (`ClassDirectory`, `ExamResultRepository`, `OutcomeTopicMap`) +
  geçici bellek adaptörü `oyss_memory.py`. Demo reset sınıfın OYSS verisini ve eklenen öğrencileri de siler.
- Bağımlılıklar: `openpyxl==3.1.5`, `defusedxml==0.7.1`, `python-multipart`.

**Gerçek dosyadan çıkan bulgu:** MEB raporunun `[Content_Types].xml`'inde kullanılmayan bir `Default Extension="bin" …macroEnabled…`
satırı var. İlk makro kontrolü bunu makro sandı ve gerçek dosyayı reddetti; kontrol artık yalnız çalışma kitabının kendi türüne
ve `vbaProject.bin`'e bakıyor (regresyon testi: `test_meb_default_bin_content_type_is_not_a_macro`). Gerçek dosya okunuyor:
5 soru, toplam 63, uyuşmazlık yok. Dosya repoya eklenmedi.

**Doğrulama**
- Backend `pytest` → **148 passed** (123 + 21 OYSS + 4 fixture). `tests/integration/test_oyss.py`: Ece 25/35 (2 soru) ve 4/15;
  sıvı basıncı 12/20 (%60, ortalama %35) → sınıfla tekrar; gaz 2/19 → çalışma; kapsama 24/20; tekrar yükleme 0 kayıt;
  Asıl + Mazeret aynı onayda ikinci reddedilir; önizlemeden sonra değişen dosya reddedilir; CSV/PDF/xlsm/zip bombası/XXE okunamaz;
  öneri metinlerinde yasak kelime yok; Kiko bağımsız skoru 35'te kalır; reset sonrası aynı dosyalar yeniden yüklenebilir.
- `ruff` + `ruff format --check` + `mypy --strict` (28 dosya, `app/oyss` dahil) temiz; kontratlar güncel.
- `tests/ai`: 426 passed, 2 failed — ikisi de önceki (dev'de Semra'nın PR'ıyla düzeldi), OYSS'ten bağımsız.
- DB testleri (bellek varyantı) 16 passed.
- Docker (Postgres'li yığın): 23 öğrenci eklendi, `D:\Downloads\OYS_sentetik_ornek` 20/20 önizlendi ve kaydedildi, sınıf özeti doğru,
  tekrar yükleme `already_imported`, reset temiz, container loglarında öğrenci adı yok.

**Bilinen sınırlar**
- OYSS verisi ve eklenen öğrenciler bellekte (container yeniden başlayınca gider) — GIZEM-DB-06 ile kalıcı olur.
- Bellek modunda eklenen öğrenci Kiko görevine giremez (kanıt Gizem'in deposundan yazılıyor).
- Gerçek Fen raporunun kazanım metinleri görülmedi; `outcome_topic_map` sentetik üç satırla duruyor.

### CROSS_TEAM_REQUEST → Gizem (GIZEM-DB-06/07)
- Port'lar `app/orchestration/ports.py` sonunda: `ClassDirectory` (`class_exists`, `roster`, `class_of`, `add_student` → `DuplicateStudentError`),
  `ExamResultRepository` (`save_imports` tek transaction, sha256 ve (öğrenci, sınav, soru) benzersiz), `OutcomeTopicMap`.
  Davranış referansı: `app/orchestration/oyss_memory.py`; testler `tests/integration/test_oyss.py` aynen geçmeli.
- Sınav kimliği `app.oyss.analysis.exam_id_for(...)`; tablo bunu saklamalı.
- Sentetik rapor üreticisi `tests/integration/oyss_reports.py` (G-6 isimleri gelince `ROSTER` güncellenir).

### CROSS_TEAM_REQUEST → Zilan (GAM-07/08/09/11)
- Tipler `packages/contracts/generated/contracts.ts`, örnekler `packages/contracts/fixtures/oyss_*.json` ve `student_create.response.json`.
- Önizleme `multipart/form-data`: `class_id` + `files[]`. Onay: aynı `files[]` + her biri için `sha256` (önizlemedeki sırayla).
  Satırı çıkarmak = o dosyayı onaya göndermemek. Sınıf kimliği şimdilik `cls_8a`.

## Y6.3 (K-027 b) — Aynı senaryonun tekrarı +0 (2026-11-29)

**Durum:** başladı. PR #11 (`da38282`) ve PR #13 (`e400624`) dev'e alındı (O2); dev'de backend 148 passed, kontratlar güncel,
20 sentetik rapor önizlenip kaydediliyor ve sınıf özeti doğru (sıvı basıncı 12/20 → sınıfla tekrar).

### Varsayımlar
- "Tekrar" = aynı `student_id` + `scenario_id` için daha önce kaydedilmiş herhangi bir kanıt (destekli ya da bağımsız).
- Tekrarın kanıtı kaydedilir (öğretmen görür) ama `confidence_delta=0`, `teacher_flag=needs_teacher_review`; skorlar, durum ve
  yanılgı etiketleri değişmez. Kiko enerjisi yalnız çaba ödülü (+5) alır. Kontrat değişmez; AI değerlendirici geçmişi görmez.
- Kontrol optimistic-concurrency döngüsünün içinde: eşzamanlı ikinci değerlendirme birincinin kanıtını görür.

### Sonuç
**Durum:** done. `services/api/app/orchestration/services.py`: `_is_repeat`, `as_repeat`, `apply_evidence(..., repeat=)`.
- Test: `tests/integration/test_repeat_scenario.py` (5): Yol A iki kez → 70'te kalır, ikinci kanıt `+0` ve `needs_teacher_review`;
  Yol B sonra Yol A → bağımsız 35, yanılgı etiketi durur; reset sonrası ilk oturum yine +35; aynı oturumun tekrarı hâlâ `duplicate`;
  eşzamanlı ilk kanıt yeniden denemede görülür (70, 105 değil). Eski kodla 3/5 kırmızı.
- Backend 153 passed; `tests/ai` 726 passed (tek kırmızı bilinen Windows 503/504 testi); ruff, format, mypy temiz.
- **Zilan (Y6.2):** ikinci kanıt `teacher_flag=needs_teacher_review` ve `confidence_delta=0` ile gelir; skor değişmez.

## E4.2 + E4.4 — Çalıştırma kılavuzu (2026-11-29)

**Durum:** done. `docs/calistirma-kilavuzu.md`: 6 adımlık kurulum (Mac; Windows farkları yazılı), sağlık kontrolü, port/CORS
(E4.4: `lsof` adımı, web portu ile `CORS_ORIGINS` eşleşmesi), model ısınması, demo reset, Plan B (`MOCK_MODE=true`),
OYSS verisinin bellekte olduğu, K-027 tekrar kuralı, temiz imaj (E4.3).
- Komutlar bu makinede Docker'da denendi (compose `--wait`, health, reset, `MOCK_MODE`/`CORS_ORIGINS` compose'a geçiyor).
- **E4.5 (Zeynep ya da Gizem):** temiz klondan kılavuz denemesi — Gizem G-9 kurulumunda bu kılavuzu kullanabilir.
- **E4.3:** Semra AI-08'i commit edince temiz dev ağacından imaj; SHA buraya.

## E4.3, V6, E4.5 + Y11 analizi, K-026 b durumu (2026-11-29)

### E4.3 — Temiz dev ağacından imaj
- Ağaç: `origin/dev` @ **`10e0836`** (worktree, `git status` temiz). `docker compose -p kiko build --no-cache api` →
  imaj `sha256:cd6302d5199c…`. Duman testi (Postgres'li yığın, MOCK yok, Ollama yok → `ai: degraded`): Ece 35 → 70,
  tekrar +0 `needs_teacher_review` (Y6.3), API yeniden başlatılınca 70 ve 2 kanıt duruyor, reset 35/0, OYSS 20/20 kaydedildi
  ve özet doğru, loglarda öğrenci metni yok.
- **Yeniden yapılacak:** Semra AI-08'i commit edince ve bu PR dev'e girince (entrypoint değişti) aynı adımlar; SHA buraya.

### V6 — Veritabanı kapalı (izole yığın)
- Ayrı proje `kikov6`, API 8100, Postgres 5440, kendi volume'u; paylaşılan veriye dokunulmadı, sonunda `down -v` ile kaldırıldı.
- Postgres durdurulunca: `/api/health` 200 + `database: unavailable`; twin, recommend, chat, dashboard, demo/reset ve
  öğrenci oluşturma **503 `db_unavailable`** ("Veritabanına erişilemiyor."); 500 ve traceback yok. OYSS sınıf özeti 404 (bellekte sınav yok).
  Postgres açılınca kendiliğinden toparlandı (`database: ok`, twin 200). Kabul: ✅ (ekrandaki mesaj Zilan'da).

### E4.5 — Temiz klondan kılavuz denemesi
- GitHub'dan `dev` klonu, kılavuz adım adım: `.env`, port kontrolü, compose (14 sn), Ece akışı, `npm ci` (7 sn),
  `npm run dev -- --port 5173` → 200; 5173'ten CORS izinli, 3000'den 400.
- **Bulgu (sunum riski):** compose `name: kiko` sabit olduğu için makinedeki her klon **aynı volume'u** kullanıyor. Yeni klonda
  `.env`'e farklı `POSTGRES_PASSWORD` yazılınca API `password authentication failed` ile çöküyordu (yalnız traceback).
  Düzeltme: `docker-entrypoint.sh` migration başarısız olursa nedenini ve çözümünü (`docker compose down -v`) Türkçe yazıyor
  (yanlış şifreyle denendi, mesaj görünüyor); kılavuzun 1. bölümüne şifre uyarısı eklendi.
- **Semra (sunum Mac'i):** Mac'te daha önce compose çalıştırıldıysa ilk şifreyi kullan ya da `down -v`.

### Y11 — Öneri eşitliği (Zeynep payı)
- Sıralama zaten belirli: `(-puan, -benzerlik, content_id)`; Ece için 85'te berabere `cnt_sivi_04` ve `cnt_sivi_06` her seferinde
  bu sırayla (test: `test_deterministic_regardless_of_input_order`). Kod değişikliği gerekmedi.
- `cnt_sivi_08` (Bileşik Kaplar) **elenmiyor**: zorluk filtre değil, +25'lik sinyal. Yanılgıyı hedefliyor ama `hard`; Ece'nin hedefi
  `medium` (bağımsız 35) → 60 puan, 4. sırada; varsayılan `limit=3` olduğu için listede görünmüyor. Bilinçli: içerik seviyesi
  öğrencinin bağımsız skoruna göre seçiliyor; Ece 70'e çıkınca hedef `hard` olur ve 08 öne geçer.

### K-026 b — Yapılmadı (engel)
- Backend tarafı tek satırlık (iddia `assisted` ise oturumu düşür, yükseltme 409), ama oturum depoları `save()` içinde yalnız
  `state` ve `transcript` yazıyor; `performance_type` kalıcı olmuyor. Yarım uygulama, yardım alan öğrenciye yine bağımsız +35 verirdi.

### CROSS_TEAM_REQUEST → Gizem (K-026 b için)
- `PostgresSimulationSessionRepository.save` ve `MemorySimulationSessionRepository.save`: `performance_type`'ı da yazsın,
  ama yalnız `independent → assisted` yönünde (yükseltme reddedilsin). Gelince backend değişikliği + testler 30 dk.

## S2-11 / F5.4 — Web servisi compose'ta + PR #12 merge (2026-11-29)

**Durum:** done.
- PR #12 (Zilan, kontrat v2 frontend) dev'e alındı (`da0ae8c`). Taslaktı; açıklamasındaki koşul "CI yeşil olana kadar" — repoda CI yok,
  bunun yerine elle doğrulandı: dev ile çakışmasız, `tsc -b` temiz, gerçek backend'e karşı `test:e2e:live` **5/5**. Ürün sahibinin kararıyla
  "ready" yapılıp merge edildi. Not: PR ~18 MB ekran görüntüsü (`artifacts/ui`) ve `assests/` taşıyor (Zilan'ın `979bee7`); imaja girmesin diye
  `.dockerignore`'a eklendi.
- `infra/web/Dockerfile` (node:22 build → nginx), `infra/web/nginx.conf` (`/api/` → `api:8000`, aynı origin, CORS gerekmez; 130 MB gövde sınırı
  OYSS için; `/healthz`), compose'a `web` servisi (`127.0.0.1:8080`, api sağlıklı olunca başlar). Zilan'ın `apps/web` dosyalarına dokunulmadı.
- Doğrulama: `docker compose up --build -d --wait` → 3 container healthy (37 sn); `GET /` 200, `/api/health` web üzerinden `database: ok`,
  derin link 200; `test:e2e:live` Docker web'ine (8080) karşı **5/5** (Postgres'li yığın, Ollama yok → yedek Kiko).
- Kılavuz: tek komut + http://localhost:8080; Vite geliştirme modu isteğe bağlı.
- Not (ortam): bu makinede Node 22.14 → frontend birim testleri (vitest/jsdom, undici ≥ 22.19 istiyor) çalışmıyor; Docker imajı node:22 ile derliyor.

## E1.6 — Tarayıcıda Yol A (Docker web) ve Semra listesindeki görevlerin durumu (2026-11-29)

### E1.6
- `test:e2e:live` Docker yığınına karşı 5/5 (önceki bölüm). Ek olarak uygulama içi tarayıcıda http://localhost:8080 (Postgres'li Docker
  yığını, Ollama yok → yedek Kiko): ana sayfa → görev → derinlik cevabı → yoğunluk cevabı → "Öğrenme kanıtımı değerlendir" →
  **35 → 70**, kanıt öğretmene gitti; "Yedek mod" bildirimi görünüyor, görev düşmüyor. Öneriler sayfası açılıyor. **Konsol hatası yok.** Kabul: ✅

### CROSS_TEAM_REQUEST → Zilan (tarayıcıda görülen, Semra'nın 29.11 kararlarıyla uyumsuz)
1. **Senaryo (K-022):** görev kartı ve sahne "A Kuyusu (50 m, dar) / B Gölü (10 m, geniş)"; Kiko ise "iki tank, ikisi de 5 m" anlatıyor.
   Hikâye ikiye bölünüyor (UX-01 bulgu 4).
2. **Formül alt yazısı (K-026 a):** sahnede "basınç yoğunluk × derinlik ile orantılıdır" görünüyor; cevabı veriyor.
3. **Cümle başlatıcılar (K-026 a):** içerikli üç başlatıcı duruyor ("Bence toplam su miktarından çok …", "Suyun yoğunluğu arttığında basınç …");
   karar tek nötr "Bence … çünkü …".
4. **Öneriler önbelleği:** değerlendirmeden sonra "Sana Önerilenler" eski listeyi (orta, yanılgıyı hedefleyen) gösteriyor; sayfa yenilenince doğru
   liste (zor) geliyor. Değerlendirme başarılı olunca öneri sorgusu yenilenmeli (backend doğru: `/api/recommend` 70 sonrası `hard` döndürüyor).
5. Küçük: kapanış kartında alıntı sonrası çift nokta ("yüksek..").

### Semra listesindeki Zeynep görevleri — durum
| Görev | Durum |
|---|---|
| E1.6 PR'ı incele, birleştir, canlı e2e | ✅ (PR #12 merge, e2e 5/5, tarayıcıda Yol A) |
| E3.2 PR #11 incele ve birleştir | ✅ (`da38282`) |
| O2 PR #13 dev'e | ✅ (`e400624`) |
| E4.2 kılavuz, E4.4 port/CORS | ✅ (PR #14) |
| Y6.3 tekrar +0 | ✅ (PR #14) |
| E4.5 temiz klon, V6 DB kapalı, S2-11 web servisi | ✅ (PR #15, inceleme bekliyor) |
| Y11 öneri eşitliği | ✅ (kod gerekmedi; analiz yukarıda). Gizem'in `needs_human_review` payı açık |
| E4.3 temiz imaj | ⏳ `10e0836` alındı; Semra AI-08 + PR #15 sonrası tekrar |
| V1 12:45 son dev | ⏳ dondurmada |
| Y12 / K-026 b | ⛔ Gizem'in oturum depoları `performance_type`'ı yazmalı; Zilan'ın yardım butonu da gerekli |
| S2-10 karar düğmeleri | ⛔ Önce ekip kararı K-2 (öğretmen kararının skora etkisi) gerekiyor |
| F1.x, F2.x, F5.x | Teslim sonrası (F1.2 ve F5.4 bugün yapıldı) |

Not (süreç): bundan sonra açılan her PR'a Semra inceleyici olarak eklenir; kendi PR'larımızı merge etmeyiz.

## PR #15 inceleme notları + 12:45 provası (E4.3 / V1 ön koşusu) (2026-11-29)

### Semra'nın PR #15 incelemesi (engelleyici yok) — uygulandı
- nginx: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` (index.html konumunda da; doğrulandı).
- Kılavuz: isteğe bağlı `ollama pull bge-m3` (öğretmen asistanının kanıt araması; yoksa kelime eşleşmesi).
- E4.3: Semra'nın notu doğru — AI-08 PR #16'da (`8d0fe9d`); gerçek E4.3 PR #15 ve #16 dev'e girince.

### Prova: dev + PR #15 + PR #16 (geçici birleşim `1bba579`, temiz ağaç)
- Backend 153 passed; `tests/ai` **1188 passed** (tek kırmızı bilinen Windows 503/504); ruff + mypy (37 dosya) temiz; kontratlar güncel.
- `build --no-cache api web` + up: 3 container healthy (38 sn); öğretmen AI modülü container'da import ediliyor (yeni bağımlılık yok).
- Duman: Ece 35 → 70, tekrar +0 `needs_teacher_review`, OYSS 20/20 ve doğru özet, loglarda öğrenci metni yok.
- **`test:e2e:live` Docker'a karşı 4/5** — PR #16 olmadan 5/5'ti. Kırılan: "student finishes the chat" (`apps/web/e2e/live.spec.ts`).

### Bulgu: PR #16 doğru bir yoğunluk cevabını reddediyor (gerileme)
Derinlik cevabından sonra (MOCK, aynı kod):

| Yoğunluk cevabı | dev (PR #16 yok) | PR #16 |
|---|---|---|
| "Tuzlu su daha yoğun olduğu için dipteki basınç daha büyük olur, çünkü basınç derinlik ve yoğunlukla artar" | `ready_to_evaluate` | `density_transfer` (Kiko: "Tuzlu suyu tatlı sudan farklı kılan şey sence ne?", sonra ipucu) |
| "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek." | `ready_to_evaluate` | `ready_to_evaluate` |
| "Yoğunluk büyükse basınç artar" | `density_transfer` | `density_transfer` |

Etki: gerekçeyi "çünkü …" ile uzatan doğru cevap ipucu basamağına düşüyor → kanıt yanlışlıkla destekli olabilir.

### CROSS_TEAM_REQUEST → Semra (PR #16, merge öncesi)
- Yukarıdaki cümle (ve benzerleri: sonuç + "çünkü" + genel kural) yoğunluk aşamasında kabul edilmeli; regresyon testi eklenmeli.
- Düzeltme gelince `test:e2e:live` (Zilan'ın cümleleri) Docker'a karşı yeniden 5/5 olmalı.

### CROSS_TEAM_REQUEST → Zilan
- `e2e/live.spec.ts` `ANSWERS` anahtar kelime yığını cümlelerle başlıyor ("Kap şekli önemli", "Yoğunluk büyükse basınç artar"); Semra'nın
  K-017 kuralı bunları bilerek ilerletmiyor. Demo cümleleriyle (tests/ai/test_api_wiring.py `DEMO`) hizalanması testi sağlamlaştırır.

### Kalan (zamana bağlı)
- E4.3 + V1: PR #15 (Semra incelemesi) ve PR #16 (gerileme düzeltmesi) dev'e girince: temiz dev'den `build --no-cache`, `test:e2e:live` 5/5, SHA buraya.

## GIZEM-DB-06 bağlantısı — OYSS Postgres'te (2026-11-29)

**Durum:** done (PR #15'e eklendi; PR #17 ile birlikte anlamlı).
- `app/dependencies.py` `build_oyss(repos)`: depo paketinde `directory`, `exams`, `outcome_topics` varsa (Postgres, PR #17) onları kullanır;
  yoksa bellek adaptörleri. Gizem'in önerdiği koddan farkı: `DATABASE_URL`'e değil depo paketine bakar, bu yüzden PR #17'den önce de
  açılır (`DATABASE_URL` var ama OYSS depoları yoksa uyarı + bellek). Merge sırası serbest.
- Test: `tests/integration/test_oyss_wiring.py` (3): Postgres depoları seçiliyor; yoksa bellek; `DATABASE_URL` + eksik depo → uyarı.
- Doğrulama: backend 156 passed. `dev` + bu branch + PR #17 birleşimi: backend 156, `tests/database` (Postgres) 135 passed
  (`test_oyss_postgres.py` dahil). Docker: container `PostgresClassDirectory` / `PostgresExamResultRepository` kullanıyor;
  örnek sınıf 23 öğrenci; 20 rapor kaydedildi; **API yeniden başlatılınca OYSS özeti duruyor** (24 öğrenci · 20 yüklendi, sıvı 12/20);
  tekrar yükleme `already_imported`; "Yeni öğrenci ekle" ile eklenen öğrenci artık Kiko görevini tamamlıyor (0 → 35); reset onu siliyor.
- Not: API'nin INFO logları container'da görünmüyor (önceden de böyle; `storage=postgres` satırı da yok). Gerekirse ayrı iş.
- PR #17 incelemesi (Zeynep): çakışma yok; backend 6 koşuda 6/6 yeşil (Gizem'in gördüğü tek seferlik düşüş tekrarlanmadı);
  Postgres 135 passed. Notlar: örnek sınıf yüklüyken `student_id`'siz dashboard 24 kart; `0003` uygulandıktan sonra eski koda dönülürse
  API "bilinmeyen revision" ile açılmaz; Gizem'in dosyalarında 106 ruff uyarısı (ortak kapsam dışında, bilgi).

## Öğretmen "İçerik Önerileri" sayfası revizyonu — PR #20 (2026-11-29)

**Durum:** PR #20 açık (`feat/zeynep-content-review`), Semra inceleyici. Ürün sahibi kararı; alan Zilan'ın (`apps/web`), Zilan bilgilendirilecek.
- Sayfa artık yalnız öğrencilere **gösterilen** içerikleri listeliyor (öğrenci ekranıyla aynı kural), tüm sınıf için gruplu ("N öğrenciye gösteriliyor"),
  öğrenci filtresiyle; üstte "Öğrencilerinize en uygun içerikleri seçip sunuyoruz; aşağıdan inceleyebilirsiniz." Gizlenen içerik, kural kutusu ve
  "Kuralla gizlenen" sayacı kaldırıldı.
- Doğrulama: tsc + oxlint temiz; vitest (Docker'da Node 22) 191/191; Playwright mock 99/99; gerçek veriyle 24 öğrenci, 6 içerik, filtre çalışıyor.
- Gözlem: öneriler kişisel (yanılgı, bağımsız skordan seviye, etkin format) ama örnek sınıfın 23 öğrencisi aynı başlangıç durumunda → hepsine
  aynı 3 içerik. Demoda kişiselleştirmeyi göstermek için örnek sınıf verisi çeşitlenmeli (Semra'nın G-6 dağılımı; Gizem).
- Not: Playwright mock suite `artifacts/ui/final/*.png`'yi her koşuda yeniden yazıyor (Zilan); commit'lere girmemeli.

## K-026 b (backend) + yeni senaryoların kaydı (K-031, K-032) (2026-11-29)

**Durum:** done. PR açık; **önce Gizem'in PR #19'u** (oturum `performance_type`'ını kalıcı yazar) merge edilmeli — bu branch onu içeriyor.

### Ne değişti
- `orchestration/services.py` `_chat`: mesajdaki `performance_type="assisted"` bağımsız oturumu **tek yönlü** destekliye düşürür (yardım,
  ör. cümle başlatıcı, kullanıldı). Yükseltme (destekli → bağımsız) hâlâ 409. Yeni oturumda da geçerli. Kanıt destekli olur: destekli skoru artırır,
  bağımsız skoru ve yanılgı etiketini değiştirmez.
- `SCENARIOS`: `dalgic_gol_01` (sıvı), `bataklik_kar_ayakkabisi_01` (katı), `zirve_balon_01` (gaz) — hepsi bağımsız. Senaryo içerikleri Semra'nın
  PR #16'sında (`app/simulation/scenarios.py`).

### Doğrulama
- `tests/integration/test_assisted_claim.py` (5): yardımla gönderilen yoğunluk cevabı → kanıt `assisted`, bağımsız 35 kalır, yanılgı durur; düşürme
  sonraki mesajlarda korunur ve geri yükseltme 409; üç yeni senaryo kayıtlı ve bağımsız başlıyor. `test_api.py`: eski "düşürme 409" testi yeni kurala
  çevrildi. PR #19 olmadan kalıcılık testi kırmızı (bağımlılık kanıtı).
- Backend 161 passed; Postgres 92 passed; ruff + mypy temiz.
- Birleşik deneme (bu branch + PR #16 + PR #21): backend 161, `tests/ai` 1498 passed (tek kırmızı bilinen Windows testi). Üç yeni senaryo HTTP
  üzerinden tamamlanıyor: dalgıç sıvı +35 `ready_for_gaz_basinci`; bataklık katı +35 ve zirve gaz +35 `needs_teacher_review`.
- Zilan'ın PR #21'i yardım kullanılınca `performance_type: "assisted"` gönderiyor; bu PR'dan önce merge edilirse backend 409 döner.

### Merge sırası
1. PR #19 (Gizem) → 2. bu PR → 3. PR #21 (Zilan) ve PR #16 (Semra; yeni senaryolar backend'de kayıtlı olunca uçtan uca çalışır).

## GET /api/scenarios — görev kataloğu (kontrat 2.2.0) (2026-11-29)

**Durum:** done. Branch `feat/zeynep-scenarios-api` = dev + PR #16 (Semra, senaryo kaydı) + PR #23 (backend kaydı). **Önce #16 ve #23 merge edilmeli.**

### Ne değişti
- Kontrat 2.2.0 (yalnız ekleme): `ScenarioStage {state, title}`, `ScenarioSummary {scenario_id, assisted_ids, title, topic, zone, setting, opening, stages, misconception}`.
  Fixture `scenario_summary.example.json`; OpenAPI + TS yeniden üretildi.
- `app/orchestration/scenario_catalog.py`: alanlar kayıttan üretilir — içerik Semra'nın `app.simulation.scenarios.SCENARIOS`'u (`title`, `setting`,
  `first/second.title`, `target_misconception`, açılış `reply_options(opening_misconception)`), açılabilirlik backend `SCENARIOS`'u; `zone` = `ZONE_TOPIC`'in tersi.
  Yalnız ikisinin de bildiği bağımsız görevler listelenir; destekli sürümler (`other_ids` ∩ backend'de assisted) `assisted_ids`'te.
- `misconception` alanı **hedef yanılgı etiketi** (`target_misconception`); spec'teki `misconception` bir denetleyici adı, arayüze anlamsız.
- `GET /api/scenarios` → `list[ScenarioSummary]` (kayıt sırası: Derin Deniz, dalgıç, bataklık, zirve).

### Doğrulama
- `tests/integration/test_scenarios_api.py` (4): dört görev sırayla; Derin Deniz'in destekli sürümü; konu/bölge eşleşmesi; aşama durumları
  `depth_probe`/`density_transfer`; yanılgı etiketi izinli listede; **`opening` = görev başlarken Kiko'nun gerçek ilk cümlesi** (her görev);
  destekli sürüm destekli başlıyor; spec'i olmayan ya da yalnız destekli kayıt listelenmiyor.
- Backend 166 passed; `tests/ai` 1550 passed (UTF-8 modunda; tek kırmızı bilinen Windows 503/504); ruff + mypy temiz; kontratlar güncel.

### Zilan için
- Tipler `packages/contracts/generated/contracts.ts` (`ScenarioSummary`), örnek `fixtures/scenario_summary.example.json`. Görev kartı başlığı `title`,
  bölge `zone`, aşama adları `stages[].title`; yardım/destekli başlatma için `assisted_ids[0]`.

## E4.3 — Temiz dev ağacından imaj (AI-08 sonrası) + yardım bayrağı derleme ayarı (2026-11-29)

### E4.3
- Ağaç: `origin/dev` @ **`cab571c`** (PR #16 AI-08, #17, #18, #19, #21, #22, #23, #24, #26, #29 dahil; worktree, `git status` temiz).
- `docker compose -p kiko build --no-cache api web` → `kiko-api` `sha256:582c90b75720…`, `kiko-web` `sha256:5d973f15b52e…`; 3 container healthy.
- Duman: Ece 35 → 70, tekrar +0 `needs_teacher_review`; OYSS 20/20, sınıf özeti doğru (sıvı 12/20); `/api/scenarios` 4 görev;
  `test:e2e:live` Docker web'ine (8080) karşı **5/5**; container loglarında öğrenci metni yok.
- Semra (sunum Mac'i): örnek sınıf hiç yüklenmemiş (`stu_ornek_01` → not_found), `down -v` gerekmiyor; Mac'te tek `.env`, şifre değişmedi.
  Prova `cab571c` ile: temiz kopyadan `docker compose up --build -d --wait` + `--sample-class`.

### Zilan için (K-026 b SHA)
- K-026 b backend `dev`'de: PR #23 → **`9072788`** (oturum kalıcılığı PR #19 → `efe15e6`). Yardımlı mesaj bağımsız oturumu destekliye düşürür,
  geri yükseltme 409; Semra birleşme sonrası doğruladı (PR #21 yorumu).

### Yardım bayrağı (`VITE_STARTER_HELP`) Docker'da
- `infra/web/Dockerfile` `ARG VITE_STARTER_HELP`, compose `web.build.args`, `.env.example`. İlk sürümde varsayılan kapalıydı; **`70d103e` ile demo için `true`** (aşağıdaki "Uçtan uca test bulguları", madde 2).
  Kapatmak: `.env`'de `VITE_STARTER_HELP=false` + `docker compose up --build -d web`.
- **(Eski not, artık geçerli değil; Semra E2E 29.11 açılmasını istedi.)** Önceki gerekçe (PR #21): birinci başlatıcıyla tamamlanan doğru cümleler derinlik açıklaması sayılmıyor (AI düzeltmesi bekleniyor);
  ayrıca "yardımı açıp okuyup kendi cümlesini yazan öğrenci bağımsız sayılıyor" konusu ürün kararı bekliyor.

## K-030 — öğretmen AI API bağlantısı (2026-11-29)

Görev: issue #32'deki Semra yamasını incele, kendi backend dalında uygula ve dev'e al.
Dal: feat/zeynep-k030. Kullanıcı uygulama, inceleme ve merge için yetki verdi.

- Üç uç: sınıf overview, atıflı asistan cevabı, oturum özeti.
- Sınıf arkadaşları sentetik örnek, Ece'nin twin/kanıt/oturumları canlı depodan.
- Sınav sonuçları ayrı kaynak olarak asistan bağlamına eklenir.
- İnceleme düzeltmesi: canlı Ece oturumu yoksa sentetik Ece özeti dönmez.
  Reset sonrası silinen oturum 404, sentetik sınıf arkadaşlarının örnek özetleri kullanılabilir.
- Backend parametresi TYPE_CHECKING ile KikoBackend olarak tiplendi.
- Beklenen: PR #31'in tükettiği yanıt biçimleri korunur, testler ve kontrat üretimi geçer.

Bilinen demo sınırı: AI örnek sınıf kimlikleri ile DB örnek öğrencilerinin kimlikleri
Ece dışında farklıdır. is_sample=true döner. Analiz bugün Derin Deniz görevi içindir.

Doğrulama (Windows, MOCK_MODE=true, bellek deposu)
- tests/contract + tests/integration — 174 passed (8 K-030 testi dahil).
- Değişen Python dosyalarında ruff check ve ruff format --check temiz.
- mypy — 47 kaynak dosyasında hata yok.
- export_contracts.py — contracts up to date.
- Canlı Ollama/PostgreSQL ve PR #31 arayüzü bu koşuda çalıştırılmadı.

## Uçtan uca test bulguları (Semra, 2026-11-29)

1. **Test adı çakışması:** `tests/integration/test_teacher_ai.py` → `test_teacher_ai_api.py` (`tests/ai/test_teacher_ai.py` ile aynı addaydı;
   iki klasör birlikte çalışınca pytest toplama hatası veriyordu). Başka aynı adlı test dosyası yok.
   `pytest tests/ai tests/integration` → 1900 passed, 1 skipped, 1 failed (madde 4).
2. **Web derleme bayrakları:** `VITE_TEACHER_AI` artık kodda yok (Zilan `fecb646` ile Sınıf Analizi menüsünü her zaman gösteriyor), bu yüzden
   derleme argümanı eklenmedi. `VITE_STARTER_HELP` varsayılanı demo için **true** (Dockerfile, compose, `.env.example`); kapatmak için `.env`'de false.
3. **Demo sıfırlama OYSS sonuçlarını da siler** (tasarım gereği). Prova sırası: önce sıfırla, sonra sınavları yükle.
   CROSS_TEAM_REQUEST → Zilan: Demo Ayarları ekranındaki sıfırlama açıklamasına "yüklenen sınav sonuçları da silinir" eklensin.
4. **Kararsız test:** `tests/integration` + `tests/contract` 6 tekrar 174/174; `test_ai_wiring.py` + `test_session_races.py` 25 tekrar 25/25.
   Kalan kararsız test `tests/ai/test_api_wiring.py::test_strict_ai_surfaces_model_outage_as_domain_error`: kapalı porta bağlanmak
   Windows'ta ~2 sn sürüyor (bağlantı yeniden denemeleri), test `LLM_TIMEOUT_S=2` → sonuç 503/504 arasında yarışıyor.
   CROSS_TEAM_REQUEST → Semra: kapalı port yerine bağlantıyı cevapsız kapatan sahte sunucu (`tests/integration/test_ai_wiring.py::_Hangup`)
   ya da daha uzun zaman aşımı; aynı `_closed_port` kalıbı dosyada 3 yerde var.
