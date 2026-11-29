# Gizem — Database & Data worklog

Branch: `feat/gizem-database`

## Aktif task: GIZEM-DB-01 — PostgreSQL ve pgvector şeması

Durum: tamamlandı, merge edildi (2026-11-28)

### Beklenen çıktı

- `student_twins`, `content_twins`, `learning_evidences`, `simulation_sessions` tabloları
- Sıfırdan çalışan ve geri alınabilen migration
- PK, FK ve check constraint'ler; `learning_evidences.student_id` → `student_twins`
- `performance_type` yalnız `assisted` | `independent`
- `tests/database/` altında migration, rollback ve constraint testleri

### Varsayımlar (ekip teyidi bekliyor)

- Araçlar (karar 2026-11-28): Alembic, SQLAlchemy 2, psycopg 3. AGENTS.md bunları belirlemiyor; Zeynep'e bildirilecek.
- Bağımlılıklar `services/api/requirements.txt` içinde (Zeynep taşıdı, 2026-11-28).
- Alan adları AGENTS.md bölüm 6'daki kilitli kontratlardan alınır.
- Yerel PostgreSQL tanımı `infra/postgres/` altında tutulur; kök `docker-compose.yml` birleştirmesi Zeynep'te.

### CROSS_TEAM_REQUEST (açık sorular)

- Zeynep: bağımlılıklar `services/api/requirements.txt` içinde; DB paketleri oraya eklensin mi, ayrı mı kalsın? `.gitignore` kimde?
- Zeynep: `feat/zeynep-backend` `dev`'e ne zaman merge edilecek?
- Semra / Zeynep: pgvector için embedding modeli ve boyutu ne olacak?

## GIZEM-DB-02 — Repository katmanı (2026-11-28)

- `app/repositories/`: `postgres_repositories()` ve `memory_repositories()`; ikisi de `ports.py` arayüzlerini uygular.
- DB erişilemezse health `unavailable`, diğer çağrılar `db_unavailable`; bütünlük ihlali `conflict`. Hata ve loglara satır içeriği taşınmaz.
- `save()` kayıtlı transcript'i ezen eski kopyayı `conflict` ile reddeder.
- Test: `python -m pytest -c tests/database/pytest.ini tests/database` → 45 passed (repository testleri iki uygulamada, backend demo akışı dahil). API testleri → 85 passed. Lint/type-check çalıştırılmadı.
- Sınır: `record_with_twin` önceden hesaplanmış twin'i yazar (DB-04). `DemoResetService` DB-05'te. Health yalnız bağlantıyı yoklar, migration sürümünü değil.

### CROSS_TEAM_REQUEST

- Zeynep: `dependencies.py` içinde `InMemoryStore` veri portları yerine bu repository'ler bağlanabilir (reset DB-05'e kadar yok).
- Zeynep: `record_with_twin` hesaplanmış twin aldığı için aynı öğrencinin iki oturumu aynı anda değerlendirilirse bir skor artışı kaybolabilir. DB-04 için port'un delta uygulayacak şekilde veya sürüm kontrolüyle değişmesini konuşalım.

## GIZEM-DB-03 — Seed verileri (2026-11-28)

- `data/seeds/`: Ece başlangıç twin'i ve 24 ContentTwin (katı, sıvı, gaz 8'er). Yükleme: `services/api` içinden `python -m app.db.seed`.
- İçerikler sentetik: `example.org` adresleri, `url_verified_on` boş, `duration_verified=false`, `needs_human_review=true`. `cnt_sivi_04` kontrat örneğiyle aynı.
- Tekrar çalıştırma kopya üretmez; içerik dosyadaki hale döner, öğrencinin ilerlemesi korunur. Reset DB-05'te.
- Zeynep'in 1. isteği: DB izinli değerlerinin `app/models.py` enum'larıyla eşleştiği testle doğrulanıyor.
- Test: DB testleri 59 passed, API testleri 85 passed; seed geliştirme DB'sinde iki kez çalıştırıldı (24 içerik, 1 öğrenci). Lint/type-check çalıştırılmadı.

### CROSS_TEAM_REQUEST

- Zeynep: `services/api/Dockerfile` `data/seeds` dizinini kopyalamıyor; container'da seed çalışacaksa gerekli.
- Zilan / ekip: gerçek ve doğrulanmış kaynak URL'leri sağlanırsa aynı ID'lerle güncellenir.

## GIZEM-DB-04 — Evidence transaction ve concurrency (2026-11-28)

- `record_with_twin`: öğrenci satırı `FOR UPDATE` ile kilitlenir; evidence ve twin tek transaction'da yazılır.
- Gelen skor "güncel skor + `confidence_delta`" değilse veya yanılgı listesi eskiyse `conflict` (409); hiçbir şey yazılmaz. `assisted` evidence bağımsız skoru değiştiremez. Port değişmedi.
- Yalnız evidence'ın konusu ve `kiko_state` yazılır.
- Test: DB 76 passed, 1 skipped (memory'de transaction rollback testi); API 85 passed. Lint/type-check çalıştırılmadı.
- Bilinen sınır: `confidence_delta=0` olan iki eşzamanlı değerlendirmede `energy_level` ödülünün biri kaybolabilir.

### Entegrasyon notu

- Zeynep: `conflict` gelirse istemci `evaluate`'i tekrar deneyebilir. Önceki CROSS_TEAM_REQUEST'lerin (3. istek ve port değişikliği) için ek değişiklik gerekmiyor.

## GIZEM-DB-05 — Demo reset ve veri doğrulama (2026-11-28)

- `demo_reset.reset(student_id)`: tek transaction'da evidence, oturum ve skorlar silinir; öğrenci ve içerikler seed haline döner. Seed'de olmayan öğrenci `not_found`, hiçbir şey silinmez.
- DB health: `db_health.health()` → `ok` | `unavailable`.
- Test: DB 81 passed, 2 skipped (transaction rollback testleri memory'de); API 85 passed. Lint/type-check çalıştırılmadı.
- Sınır: reset yalnız verilen öğrenciyi sıfırlar; seed dışı eklenmiş içerik silinmez.

### Entegrasyon notu (Zeynep, BE-04)

- `postgres_repositories()` → `twins`, `contents`, `evidence`, `sessions`, `demo_reset`, `db_health`.
- Reset ve seed `data/seeds/` dosyalarını okur: Dockerfile bu dizini kopyalamalı.
- Başlangıçta: `alembic upgrade head`, sonra `python -m app.db.seed`.

## 2026-11-28 — #2 ve #4 sonrası uyarlama

- Eski veriyle yazım artık `StaleTwinError` (port tanımı); backend yeniden dener. DB-04 bölümündeki `conflict` notu bunun yerini aldı.
- `app/db/requirements.txt` silindi; paketler `services/api/requirements.txt`'de.

## İçerik seçimi ve öneri (2026-11-28)

- Seçim ölçütü, onay akışı ve algoritma iyileştirme önerisi: `data/seeds/README.md`.
- `app/db/check_links.py` eklendi; DB testleri 92 passed, 2 skipped.

### CROSS_TEAM_REQUEST

- Zeynep: öneri motorunda onaylı içerik filtresi, tür çeşitliliği ve görülen içerik takibi için `data/seeds/README.md` tablosunu birlikte değerlendirelim.

## DB-03 gerçek kaynaklar (2026-11-28)

- Seed'deki 24 içerik gerçek kaynaklarla değiştirildi; Gizem'in onayıyla `url_verified_on=2026-11-28`, `needs_human_review=false`. Bağlantı kontrolü 24/24 `ok`.
- Süreler ölçülmedi, `duration_verified=false`.
- Test: DB 109 passed, 2 skipped; API 95 passed.

### CROSS_TEAM_REQUEST

- Zeynep: `duration_verified=false` iken `duration_min` kullanıcıya kesin süre gibi gösterilmesin ve öneri puanında nasıl ele alınacağı konuşulsun (alan kontratta zorunlu).
- Zeynep: `content_twin.example.json` başlık ve adresi artık seed'den farklı (örnek veri).

## ARCHITECTURE_CHANGE_REQUEST — içerik süresinin kaldırılması (2026-11-28)

- Gerekçe: `duration_min` ölçülmüyor; yer tutucu değer öğrenciye ve öneri motoruna gerçek süre gibi görünüyor.
- İstenen (Zeynep): `ContentTwin.duration_min`; `SignalType.attention_span_fit` ve `duration_penalty`; `recommender.py`'deki süre puanı, süreye göre sıralama ve ilk öneri kuralı; fixture'lar, üretilen TS/OpenAPI ve testler.
- Etki: "Ece için ilk öneri ≤ 6 dk" kabul kriteri düşer; Zilan'ın arayüzü süre gösteriyorsa güncellenmeli.
- Gizem (Zeynep'in değişikliğiyle birlikte): `0002` migration ile `duration_min` ve `duration_verified` sütunları, seed ve testler.
- Kendi alanımda yapılan: süre çekme aracı kaldırıldı.

## #6 sonrası durum (2026-11-28)

- `origin/dev` (#6) alındıktan sonra: DB testleri geçiyor; API testlerinden `test_api_matches_contract_fixture` kalıyor.
- Neden: `cnt_sivi_04` gerçek kayıtla değişti; `recommend.response.json` eski örnek değerleri bekliyor. Yukarıdaki "API 95 passed" bu birleşmeden önceydi.
- Zeynep: örnek dosyaların güncellenmesi bekleniyor; PR o zamana kadar taslak.

## Kontrat v2 veritabanı uyarlaması (2026-11-28)

- `feat/zeynep-backend` (#8, e270f28) bu dala yerelde merge edildi; #8 ve bu değişiklik `dev`'e birlikte girmeli.
- Migration `0002`: `student_twins` profil sütunları ile `content_twins.duration_min` ve `duration_verified` kaldırıldı. Seed, `tables.py`, `seed.py`, `postgres.py`, testler ve `data/seeds/README.md` uyarlandı.
- Upgrade bu sütunların verisini siler; downgrade sütunları yer tutucu değerlerle geri açar. Satırlar iki yönde de korunuyor (testli).
- Test: DB 90 passed, 2 skipped; API 97 passed; `alembic check` fark bulmadı. Lint/type-check çalıştırılmadı (yapılandırma yok).
- Ece akışı, 0001 verisi olan PostgreSQL yükseltilerek denendi: 35 → 70, reset 35. API container'ı bu makinede DNS yüzünden derlenemediği için API doğrudan çalıştırıldı.
- Yukarıdaki süre kaldırma isteği ve `cnt_sivi_04` testi bu değişiklikle kapanıyor.

### CROSS_TEAM_REQUEST

- Zeynep / Semra: sahte değerlendirici yalnız anahtar kelimeye bakıyor; "Derinlik hiç önemli değil" + "Yoğunluk da önemsiz" cevapları 35 → 70 ve `mastered` veriyor.
- Zeynep: geçiş kodu (`LearningProfile`, eski anahtarları atan doğrulayıcı) artık kaldırılabilir.

## Kapanış durumu (2026-11-28)

- GIZEM-DB-01..05 ve kontrat v2 uyarlaması `dev`'de (#7, #8 merge edildi). Dal `dev` ile eşitlendi (d604b4a).
- API container testi: geçici host eşlemesiyle derlendi, boş veritabanında Ece akışı 35 → 70, restart sonrası skor korundu, reset 35.
- Bu makinede Docker DNS ayarı değiştirildi; Docker Desktop yeniden başlatılamadığı için doğrulanmadı.
- #9 (geçiş kodunun silinmesi) `dev` üzerinde denendi: API 98 passed; DB testlerinin yalnız veritabanı gerektirmeyen kısmı 38 passed, 2 skipped. PostgreSQL testleri çalıştırılmadı.
- #10 incelemesi PR yorumu olarak yazıldı.

## GIZEM-DB-06 — OYSS tabloları (2026-11-29, devam ediyor)

Adımlar: (1) migration `0003`, (2) örnek sınıf 8-A (G-6 / DB-07'nin sınıf kısmı), (3) Postgres repository'leri ve reset, (4) doğrulama, (5) PR.

### Varsayımlar

- K-021 G-1'in yalnız `classes` ve `student_twins.class_id` kısmı yapılır; `teachers` eklenmez (demoda giriş yok).
- `full_name`, `full_name_key`, `is_sample`, `added_in_app` yalnız veritabanında; kontrat değişmez.
- Ad eşleştirme anahtarı uygulamada üretilir (`app.oyss.parser.tr_normalize`); DB sınıf içinde benzersizliğini korur.
- Mevcut Ece satırı migration'da değil, seed'de sınıfa bağlanır (adım 2).

### Beklenen çıktı

- İleri ve geri çalışan migration `0003`, `tables.py` ile farksız; kısıt testleri.

### Adım 1 sonucu (migration `0003`)

- Dosyalar: `0003_classes_and_exam_results.py`, `app/db/tables.py`, `tests/database/test_migrations.py`, `tests/database/test_oyss_constraints.py`.
- Test: DB testleri 103 passed, 2 skipped (gerçek Postgres, geçici veritabanı; `alembic check` testi dahil). API, kontrat ve AI testleri bu adımda çalıştırılmadı. Lint/type-check yapılandırması yok.
- Geliştirme ve demo veritabanlarına migration uygulanmadı.

### Adım 2 sonucu (örnek sınıf 8-A)

- `data/seeds/`: `classes.json`, `outcome_topics.json` (varsayılan seed), `sample_class.json` (23 sentetik öğrenci; yalnız `python -m app.db.seed --sample-class`).
- Varsayılan seed Ece'yi `cls_8a`'ya bağlar ve açılışta çalışır; öğrenci sayısı değişmez.
- Test: DB testleri 107 passed, 2 skipped. `openpyxl` yerel `.venv`'de kurulu olmadığından koşuda yalnız importu geçici olarak taklit edildi; Excel okuma testleri çalıştırılmadı. `--sample-class` komut satırından denenmedi (fonksiyonu testli).
- Örnek sınıf yüklenirse `student_id` verilmeyen `/api/teacher/dashboard` 24 kart döner. `is_sample` yalnız veritabanında; arayüzde "örnek veri" etiketi için kontrat alanı yok.

### Adım 3–4 sonucu (Postgres repository'leri ve doğrulama)

- `app/repositories/postgres.py`: `PostgresClassDirectory`, `PostgresExamResultRepository`, `PostgresOutcomeTopicMap`; `postgres_repositories()` artık `directory`, `exams`, `outcome_topics` de döndürür.
- `tests/database/test_oyss_postgres.py`: Zeynep'in `test_oyss.py` testleri aynen Postgres ile geçiyor; ayrıca yarım kalan kayıt, yeniden başlatma ve reset testleri.
- Test: DB 135 passed, 2 skipped. API + kontrat + entegrasyon 153 passed (art arda 6 koşu); bir ara koşuda 1 test bir kez düştü, adı yakalanamadı. AI testlerinde `test_strict_ai_surfaces_model_outage_as_domain_error` 503 yerine 504 alıyor; temiz `origin/dev` kopyasında da düşüyor (bu bilgisayarda).
- `python -m app.db.seed --sample-class` geçici veritabanında denendi: 23, ikinci koşuda 0 öğrenci. Lint ve type-check çalıştırılmadı (ruff/mypy kurulu değil).
- Sınırlar: demo reset OYSS verisini ve öğrenciyi iki ayrı transaction'da siler (servis iki çağrı yapıyor; yarıda kalırsa reset tekrar çalıştırılabilir). Birden çok sınav içeren bir onayda her sınav ayrı transaction'dır. Container'da uçtan uca denenmedi.

### CROSS_TEAM_REQUEST → Zeynep (bağlantı)

`app/dependencies.py` Postgres'te bellek adaptörleri yerine repository'leri kullansın; `DATABASE_URL` yokken bellek sürümü kalsın:

```python
if os.environ.get("DATABASE_URL"):
    twins = repos.twins
    oyss = OyssService(twins, repos.directory, repos.exams, repos.outcome_topics)
else:
    directory = MemoryClassDirectory(repos.twins)
    twins = TwinsWithAdded(repos.twins, directory)
    oyss = OyssService(twins, directory, MemoryExamRepository(), MemoryOutcomeTopicMap())
```

Demo verisi için bir kez: `docker compose exec api python -m app.db.seed --sample-class`.

## Plan ve PR noktaları

Her task bitince (kabul kriterleri + testler) `dev` hedefli PR açılır.
Merge sırasında Zeynep'in kontratları veritabanı işinden önce gelir.
PR açıkken sonraki task push edilmez (aynı branch, açık PR'a eklenir).
Task başında ve PR öncesinde `origin/dev` branch'e merge edilir; force push yok.

| Task | İçerik | PR | Durum |
|---|---|---|---|
| GIZEM-DB-01 | Şema ve migration | PR 1 | merge edildi (#2) |
| GIZEM-DB-02 | Repository katmanı | PR 2 | merge edildi (#5) |
| GIZEM-DB-03 | Seed verileri | PR 3 | merge edildi (#5) |
| GIZEM-DB-04 | Evidence transaction ve concurrency | PR 4 | merge edildi (#5) |
| GIZEM-DB-05 | Demo reset ve veri doğrulama | PR 5 | merge edildi (#5) |

## Test sonuçları

2026-11-28 — yerel PostgreSQL kontrolü (elle):

- Komut: `docker compose up -d --wait` (`infra/postgres/`)
- Sonuç: container healthy, PostgreSQL 16.15, `127.0.0.1:5433`
- `vector` 0.8.6 transaction içinde kuruldu ve rollback edildi (kalıcı extension migration'da kurulacak)

2026-11-28 — migration 0001:

- Komut: `alembic -c services/api/app/db/alembic.ini upgrade head` → `check` → `downgrade base` → `upgrade head`
- Sonuç: hepsi başarılı; downgrade sonrası yalnız `alembic_version` kaldı; `check` fark bulmadı (CHECK constraint'leri karşılaştırmaz, testle doğrulanacak)

2026-11-28 — otomatik testler:

- Komut: `python -m pytest -c tests/database/pytest.ini tests/database`
- Sonuç: 32 passed (migration upgrade/downgrade, model–migration farkı, constraint'ler). Geçici test veritabanı koşu sonunda siliniyor.
- Lint ve type-check çalıştırılmadı: repoda henüz bir yapılandırma yok.

## Şema kararları (2026-11-28)

- Konu skorları ayrı `topic_mastery` tablosunda, PK `(student_id, topic)`; yazma `ON CONFLICT DO UPDATE` ile. Kontrat JSON'una dönüşüm Python repository'de.
- `learning_evidences.session_id` ve `transcript_hash` zorunlu; birlikte benzersiz. Oturum ile evidence öğrencisi aynı olmak zorunda.
- İzinli değerler ve nullability, `origin/feat/zeynep-backend` @ 97e8bb8 içindeki `app/models.py` ile hizalandı (henüz `dev`'de değil; merge sonrası tekrar kontrol edilecek).
- `target_misconception` boş olabilir; `resolved_tag` yalnız ve ancak yanılgı çözüldüyse dolu; `teacher_flag` zorunlu.
- `simulation_sessions` `ports.py`'deki `performance_type` ve `transcript` (JSONB) alanlarını taşır. Transcript loglanmaz.
- ID kalıpları ve uzunluk sınırları Pydantic'te doğrulanır; DB'de tekrarlanmadı.
- 2026-11-28: uyarlanan 0001 için upgrade → check → downgrade → upgrade başarılı.

## Entegrasyon notları

- Migration: `.venv` içinden `alembic -c services/api/app/db/alembic.ini upgrade head`. `DATABASE_URL` yoksa `infra/postgres/.env` kullanılır.

- `infra/postgres/.env.example` → `.env` kopyalanıp şifre doldurulur, sonra `docker compose up -d --wait`.
- Zeynep: kök compose'a alınırken servis, healthcheck ve volume `infra/postgres/docker-compose.yml`'den taşınabilir.

## ARCHITECTURE_CHANGE_REQUEST — ses servisi (TTS/STT) (2026-11-29)

- Gerekçe: erişilebilirlik (Kiko'yu dinlemek, sesle cevap vermek). Sahibi: Gizem. Durum: **ekip onayı bekliyor**.
- Yeni teknoloji: EMA Lightning (TTS, Apache-2.0), faster-whisper `large-v3-turbo` (STT, MIT), ayrı FastAPI süreci `services/speech/` (port 8020).
- Etki: API, kontrat, veritabanı ve compose değişmedi. Onaylanırsa Zeynep: compose servisi; Zilan: sohbet ekranında "Dinle" ve mikrofon butonları.
- Test: `python -m pytest tests/speech` → 25 passed (modeller sahte). Gerçek modellerle bu makinede: TTS 0,3 sn; STT işlemcide kayıt başına 6–8 sn.
- STT doğruluğu zayıf: 4 gerçek kayıttan 2'si yaklaşık doğru metin verdi, 2'si reddedildi. Güven eşiği (0.6) bu az veriyle seçildi.
- Mikrofon akışı tarayıcıda uçtan uca denenmedi. Lint/type-check çalıştırılmadı.

### CROSS_TEAM_REQUEST

- Zilan: butonlar `POST /tts` ve `POST /stt` kullanır (`services/speech/README.md`). Duyulan metin otomatik gönderilmesin; `accepted=false` ise `message` gösterilsin.
- Zeynep: mimari onayı; demo makinesinde (Mac ise) ayrıca denenmesi gerekiyor.

## Ses özelliğinin arayüze bağlanması (2026-11-29)

- Kullanıcı mikrofonla deneme sayfasını onayladı. Servise son 64 cümle için bellek içi TTS önbelleği eklendi.
- `apps/web` değişikliği commit edilmedi (sahibi Zilan): `services/speech/web-integration.patch` ve `INTEGRATION.md`.
- Test: `tests/speech` 26 passed; yama uygulanmışken vitest 192 passed, build/tsc/oxlint temiz; Chrome'da Dinle ve sesle yazma uçtan uca çalıştı (sahte mikrofon). Playwright e2e çalıştırılmadı.

## ZILAN-GAM-07 — Excel yükleme ve onay ekranı (K-028, 2026-11-29)

Frontend Zilan'ın alanı; K-028 bu ekranı Zilan'ın onayı ve incelemesi şartıyla Gizem'e öneriyor. **Onay henüz kayıtlı değil.** Dal: `feat/gizem-oyss-ui` (`origin/dev` da0ae8c üzerinden).

- Yeni: `api/oyss.ts`, `features/teacher/examFiles.ts`, `components/teacher/ExcelUpload.tsx`, `ExamUploadPage.tsx`, `.css`, `.test.tsx`.
- Değişen: `TeacherPortal.tsx` ("Sınav Sonuçları" sekmesi), `mocks/handlers.ts` (önizleme/onay mock'u), `api/types.ts`, `types/generated.ts` (kontrat 2.1 kopyası).
- Doğrulama: `npm test` 194 passed, `npm run build` ve `npm run lint` temiz. Bu bilgisayarda Node 22.14 olduğu için testler yalnız geçici bir `zlib` yamasıyla başladı (repoda değil); Node 22.22+ ile yamasız çalıştırılmalı.
- Gerçek API (bellek modu) ile tarayıcıda: Excel dışı dosya mesajı, önizleme, ad eşleşmedi, kayıt, aynı dosyada "daha önce yüklendi"; 375 px'te yatay taşma ve konsol hatası yok.
- Çalıştırılmadı: Playwright e2e, ekran okuyucu denemesi, mock modunda tarayıcı denemesi.
- Sırada: GAM-09 (sınıf sayfasında "Sınav Kazanımları").

## ZILAN-GAM-09 — Sınıf kazanım özeti (K-028, 2026-11-29)

- Yeni: `components/teacher/ClassOutcomesPage.tsx` + test, `features/teacher/newAnalysis.ts`. Değişen: `api/oyss.ts`, `TeacherPortal.tsx` ("Sınıf Kazanımları" sekmesi), `ExamUploadPage.tsx` (özet bağlantısı), `ExamUploadPage.css`, `mocks/handlers.ts`.
- Kapsama satırı, en çok zorlanılan kazanım, eşik seçimi (%40–80, varsayılan sunucudaki gibi %50), zayıftan güçlüye liste, gerekçeli öneri, "Yeni analiz" işareti (localStorage).
- K-021'in sınıf sayfası (L-4) henüz yok; bölüm ayrı sekme olarak açıldı. L-4 gelince oraya taşınmalı.
- Eşik altındaki öğrencilerin adları gösterilmiyor (özet yalnız kimlik döndürüyor). Atama düğmesi demo sonrası.
- Doğrulama: `npm test` 199 passed (Node 22.14 için geçici yamayla), build ve lint temiz. Gerçek API (bellek modu) + 20 sentetik rapor ile tarayıcıda: sıvı basıncı 12/20, ortalama %35; gaz 2/19; 375 px'te yatay taşma yok. Konsolda yalnız yükleme öncesi beklenen 404.
- Çalıştırılmadı: Playwright e2e, mock modunda tarayıcı denemesi.

## K-026 b — oturum türünün kalıcılığı (2026-11-29)

- `SimulationSessionRepository.save` (memory ve Postgres) artık `performance_type` yazıyor; yalnız `independent → assisted`. Yükseltme `conflict`, hiçbir alan yazılmaz.
- Migration gerekmedi (sütun vardı).

### CROSS_TEAM_REQUEST

- Zeynep: backend değişikliği yapılabilir (istemci `assisted` derse oturumu düşürüp `save`).
- Semra (Y11): 24 içeriği Gizem inceleyip onayladı (2026-11-28); `needs_human_review` bayrağının "video izlendi" anlamına gelip gelmediği netleşmeden değiştirilmedi.

## Örnek sınıfın çeşitlendirilmesi (2026-11-29)

- Zeynep'in gözlemi: 23 örnek öğrenci aynı durumda olduğu için herkese aynı 3 içerik çıkıyordu.
- `sample_class.json`'a `profile` eklendi: 7 ipucusuz çözen, 6 destekli, 8 yanılgısı süren, 2 denemeyen (Ece ayrı; sayılar `app/ai/teacher/sample.py` ile aynı).
- Sınır: bu skorların arkasında kanıt kaydı yoktur (`is_sample=true`). Daha önce yüklenmiş örnek öğrenciler güncellenmez; boş veritabanında yüklenmelidir.

## Kapanış ekranı metni — sahiplik dışı küçük düzeltme (2026-11-29)

- Gizem'in isteğiyle `apps/web` (Zilan'ın alanı) içinde: çözülmeyen kanıtta cevap kutusu olmadığı için "başka örnek anlatabilirsin" daveti kaldırıldı, etiket "Kanıt gönderildi" oldu; sonucun `evaluate` cevabından okunduğunu sınayan test eklendi.
- Doğrulama (Node 22.21.1, yerel): vitest 212/212, `tsc -b` + build ve oxlint temiz; Playwright (MSW, kurulu Chrome) 98/101. 320px ve 390px erişilebilirlik testi (renk kontrastı) değişikliksiz `dev`'de de düşüyor; klavye testi tek koşuda düştü, 5 tekrarda geçti. Gerçek backend'e karşı çalıştırılmadı.
- PR #21 ile birlikte deneme birleştirmesi: vitest 217/217, `tsc -b`, oxlint temiz.

### CROSS_TEAM_REQUEST

- Zilan: metin değişikliğini onayla; `quality.spec.ts` 320/390px renk kontrastı hatası `dev`'de duruyor.
- Semra: "Kiko henüz tam ikna olmadı. Öğretmenin kanıtını inceleyecek." ve "Kanıt gönderildi" metin onayı.

## ZILAN-GAM-09 düzeltmesi — sınıfın genel durumu (2026-11-29)

Geri bildirim: sınıf sayfası dosya işleminin tekrarı gibi duruyordu; konu bazında sınıf durumu ve öneri isteniyor.

- `ClassOutcomesPage.tsx`: "Sınıfın Genel Durumu"; eşik altı öğrenci sayısı olan konular önce, her kazanım sayfada bir kez; diğerleri kısa liste.
- `features/teacher/suggestions.ts`: konuya göre sabit öneriler (yeniden anlatım, deney, uygulama). Sayfada "kural tabanlı" yazar; model çıktısı değildir.
- Veri kaynağı değişmedi (onaylanan OYS sonuçları, mevcut özet ucu).
- Doğrulama: `npm test` 218 passed (Node 22.14 için geçici yamayla), build ve lint temiz; gerçek API (bellek modu) ve 20 sentetik sonuçla tarayıcıda görüldü.
- CROSS_TEAM_REQUEST → Zeynep: `POST /api/teacher/assistant/ask` (Semra'nın isteği) açılırsa asistan cevabı bu sayfaya eklenebilir.
- Öneri metinlerini Semra'nın veya bir fen öğretmeninin gözden geçirmesi iyi olur.

## Kiko öneri kutusu (2026-11-29)

- `components/teacher/KikoIdeas.tsx`, `features/teacher/activities.ts`: eşik altı her kazanımda Kiko görselli kutu; konuya göre öneriler, deney/simülasyon/Wordwall bağlantıları, yarışma için hazır sorular, Kahoot ve Wooclap ana sayfaları.
- Bağlantılar `data/seeds/content_twins.json`'daki doğrulanmış kayıtlardan; 2026-11-29'da 200 döndü (YouTube videosu oEmbed ile). İçerik seed'den kopyalandı: seed değişirse bu liste de güncellenmeli.
- Kutu "önceden hazırlanmış öneri, canlı yapay zekâ cevabı değil" notunu taşır.
- Doğrulama: `npm test` 219 passed (Node 22.14 için geçici yamayla), build ve lint temiz; tarayıcıda görüldü.

## Sayfa başlıkları (2026-11-29, kullanıcı geri bildirimi)

- Öğretmen sayfalarında başlık üstündeki küçük etiket (eyebrow) kaldırıldı: başlığı tekrar ediyordu. 8-A bilgisi sınıf sayfasının açıklamasına taşındı.
- `styles/tokens.css`: `--text-page` 36–42 px → 28–32 px. **Öğrenci sayfa başlıklarını da küçültür** (aynı `PageHeader`); öğrenci etiketleri değiştirilmedi.
- CROSS_TEAM_REQUEST → Zilan: ortak tasarım token'ı değişti, görünümü onaylar mısın?
- Doğrulama: `npm test` 219 passed (Node 22.14 için geçici yamayla), build ve lint temiz; 8 öğretmen sayfasında 29 px ve yatay taşma yok. Öğrenci sayfaları tarayıcıda kontrol edilmedi.

## Kiko kutusu kısaltıldı (2026-11-29, kullanıcı geri bildirimi)

- "Yeniden anlatın" maddesi, "hazır öneri / bağlantı kontrolü" notu ve ara başlıklar kaldırıldı; bağlantılar tek satır düzeninde; zemin `--color-shell`.
- Kutuda artık "canlı yapay zekâ değil" notu yok (kullanıcı kararı). Bölüm açıklamasındaki "Öneriler kural tabanlıdır" duruyor. Bağlantıların son kontrol tarihi `features/teacher/activities.ts` yorumunda (2026-11-29).
- Doğrulama: `npm test` 219 passed (Node 22.14 için geçici yamayla), build ve lint temiz; tarayıcıda görüldü.

## Ses arayüzü dala alındı (2026-11-29)

- Kullanıcı Zilan'ın onay verdiğini belirtti; `apps/web` değişikliği commit edildi, yama dosyası kaldırıldı.
- Chrome'da (sahte mikrofon) hoparlör, mikrofon ve yazıya çevirme çalıştı; kullanıcı kendi mikrofonuyla da denedi.
- Compose/8080 kapsam dışı; ses servisi için `ARCHITECTURE_CHANGE_REQUEST` hâlâ Zeynep onayı bekliyor.

- 2026-11-29: Kullanıcı, ekibin (mimari dahil) onay verdiğini belirtti; #37 taslaktan çıkarıldı.

## ZILAN-GAM-08 — Öğrenci sınav analizi (2026-11-29)

- `components/teacher/StudentAnalysis.tsx` + `.css` + test; Sınav Sonuçları sayfasının altında. Öğrenci seçimi, toplam puan, kazanım çubukları (sınıf ortalaması çizgisiyle), düzey yazıyla ("Desteklenmeli" <%50, "Geliştirilebilir" <%70, "İyi").
- Mevcut uçlar: `students/{id}/outcomes`, sınıf özeti, sınıf panosu (ad listesi). Sınıfta kayıtlı sonuç yoksa bölüm görünmez.
- %70 sınırı arayüzde seçildi; ekip veya öğretmen onayı yok. Soru bazlı döküm gösterilmiyor (uç kazanım bazında dönüyor).
- Doğrulama: `npm test` 231 passed (Node 22.14 için geçici yamayla), build ve lint temiz; ayrı bellek-modu sunucusunda 20 sentetik sonuçla tarayıcıda görüldü, yatay taşma yok.

## Analiz akışı ve sınıf çubukları (2026-11-29, kullanıcı geri bildirimi)

- Sabit "Öğrenci analizi" bölümü kaldırıldı. Önizlemede her eşleşen dosyanın grafiği var (tek dosyada açık, çoklu dosyada "Sınav analizi" altında); dosya çıkarılınca gizlenir.
- Kayıttan sonra "Bireysel analizi gör" düğmesi yalnız o yüklemede kaydedilen öğrencileri gösterir. Sayfadan ayrılınca bu liste kaybolur.
- Sınıf sayfası: ortalamalar çubuk ve düzey etiketiyle; 5'ten az sonuçta "diğer raporları da yükleyin" notu. Ortak parçalar: `ResultBar.tsx`, `features/teacher/resultLevel.ts`.
- Doğrulama: `npm test` 243 passed (Node 22.14 için geçici yamayla), build ve lint temiz; bellek modunda 24 öğrenci / 20 sonuçla tarayıcıda görüldü.

## Kayıt akışı ve sınıf sayfası düzeltmeleri (2026-11-29, kullanıcı geri bildirimi)

- Yeni kaydedilecek sonuç yokken kapalı "Onayla (0)" yerine "zaten kayıtlı ve sınıf analizine dahil" mesajı, analiz ve sınıf özeti düğmeleri. Mükerrer kayıt kuralı (sunucu) değişmedi.
- Sınıf sayfasından sınav/kapsam şeridi kaldırıldı (kullanıcı kararı; GAM-09 kapsama satırını istiyordu).
- Eşik "Başarı sınırı" oldu ve açıklaması eklendi; kartlar sınırı yüzdeyle yazıyor. Sınır zaten çalışıyordu (gaz: %50'de 2, %70'te 7–8 öğrenci).
- Doğrulama: `npm test` 244 passed (Node 22.14 için geçici yamayla), build ve lint temiz; tarayıcıda 19 sonuçla görüldü.
