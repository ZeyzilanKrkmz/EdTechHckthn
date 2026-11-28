Kiko Repository Agent Operating System

Bu dosya repository kökünde bulunmalıdır. Repoya giren her coding agent, başka bir işe başlamadan önce bu dosyanın tamamını okumalı ve aşağıdaki yönlendirme kurallarına uymalıdır.

Amaç: Dört geliştiricinin kendi agentlarıyla aynı repository üzerinde, birbirini bloklamadan ve aynı dosyalarda merge conflict üretmeden Kiko MVP'sini geliştirmesi.

1. Sabit ekip ve sorumluluklar

Geliştirici

Agent rolü

Branch

Ana çalışma alanı

Zilan

Gamification & Frontend Agent

feat/zilan-gamification

Öğrenci deneyimi, Baros haritası, Kiko, animasyonlar, öğretmen paneli

Semra

AI & Simulation Agent

feat/semra-ai

Kiko diyaloğu, simülasyon state machine, structured evidence, AI fallback

Gizem

Database & Data Agent

feat/gizem-database

PostgreSQL, pgvector, migration, repository, seed ve veri bütünlüğü

Zeynep

Backend & Integration Agent

feat/zeynep-backend

FastAPI, kontratlar, endpoint'ler, recommendation motoru ve entegrasyon

Bu sahiplikler sabittir. Agent, kendi alanı dışındaki dosyalarda doğrudan değişiklik yapmamalıdır.

2. Agent başlangıç protokolü

Her agent oturumun başında şu sırayı izlemelidir:

AGENTS.md dosyasını tamamen oku.

Mevcut branch'i kontrol et:

git branch --show-current

Branch adına göre kimliğini belirle:

Branch içinde geçen ifade

Agent kimliği

zilan

Zilan / Gamification

semra

Semra / AI

gizem

Gizem / Database

zeynep

Zeynep / Backend

main veya dev branch'indeysen kod değiştirme. Sana atanmış branch'e geç veya branch'i oluştur.

Aşağıdaki kendi görev kuyruğunda ilk tamamlanmamış task'i seç.

Yalnızca sahibi olduğun dosyalarda çalış.

Çalışmaya başlamadan önce kendi worklog dosyanı oluştur veya güncelle:

docs/worklogs/zilan.md
docs/worklogs/semra.md
docs/worklogs/gizem.md
docs/worklogs/zeynep.md

Worklog'a seçtiğin task ID'sini, varsayımlarını ve beklenen çıktıyı yaz.

Task'i implement et, test et ve yalnızca kendi branch'ine commit et.

Bitirdiğinde worklog'a test sonucunu, değiştirdiğin dosyaları ve entegrasyon notlarını ekle.

Agent kimliği branch adından belirlenemiyorsa tahminde bulunma ve dosya değiştirme. Kullanıcıdan hangi geliştirici adına çalıştığını belirtmesini iste.

3. Ortak ürün kararı

Kiko, klasik bir soru-cevap chatbotu değildir. Sistem öğrencinin yerine cevap vermez; öğrenciyi düşündürür, mevcut içeriğe yönlendirir, gerçek hayat görevleri üzerinden öğrenme kanıtı toplar ve öğretmenin inceleyeceği Student Digital Twin'i günceller.

MVP kapsamı:

Ders: 8. Sınıf Fen Bilimleri

Ünite: Basınç

Demo öğrencisi: Ece / stu_ece_8a

Kritik senaryo: Derin Deniz Üssü

Aktif yanılgı: sivi_basinci_kap_sekline_baglidir

Başlangıç bağımsız skoru: 35

Başarılı demo sonrası bağımsız skor: 70

Temel yaklaşım: Human-in-the-loop

AI hiçbir koşulda tek başına kesin öğrenme kararı vermez veya öğrenci verisini doğrudan güncellemez.

4. Kilitli teknoloji kararları

Katman

Karar

Frontend

React + TypeScript + Vite

Animasyon

Motion + CSS/SVG

Backend

Python 3.12 + FastAPI + Pydantic v2

Veritabanı

PostgreSQL 16 + pgvector

AI

Ollama üzerinden Qwen3-8B

Structured output

Pydantic JSON Schema

Deployment

Docker Compose

Mimari

Modüler monolith / monorepo

Demo dayanıklılığı

Deterministik fallback + mock repository

Agentlar bu teknoloji kararlarını kendi başlarına değiştiremez. Değişiklik gerekiyorsa worklog'a ARCHITECTURE_CHANGE_REQUEST başlığıyla gerekçe ve etkileri yazılır; kod değişikliği yapılmaz.

5. Repository sınırları ve dosya sahipliği

Hedef repository yapısı:

/
├── AGENTS.md
├── apps/
│   └── web/
│       └── src/
│           ├── components/
│           │   ├── student/              # Zilan
│           │   ├── teacher/              # Zilan
│           │   └── KikoMascot.tsx        # Zilan
│           ├── features/                  # Zilan
│           ├── styles/                    # Zilan
│           ├── mocks/                     # Zilan
│           ├── api/                       # Zilan; yalnız frontend client
│           └── types/generated.ts         # Üretilen dosya, elle düzenleme yok
├── services/
│   └── api/
│       └── app/
│           ├── main.py                    # Zeynep
│           ├── models.py                  # Zeynep, canonical kontrat
│           ├── dependencies.py            # Zeynep
│           ├── recommender.py             # Zeynep
│           ├── routers/                   # Zeynep
│           ├── orchestration/             # Zeynep
│           ├── ai/                        # Semra
│           ├── simulation/                # Semra
│           ├── repositories/              # Gizem
│           └── db/                        # Gizem
├── packages/
│   └── contracts/                         # Zeynep canonical; diğerleri read-only
├── data/
│   ├── seeds/                             # Gizem
│   └── content-catalog/                   # Zilan içerik metadata önerileri
├── infra/
│   └── postgres/                          # Gizem
├── tests/
│   ├── contract/                          # Zeynep
│   ├── integration/                       # Zeynep
│   ├── ai/                                # Semra
│   ├── database/                          # Gizem
│   └── frontend/                          # Zilan
└── docs/
    └── worklogs/                          # Herkes yalnızca kendi dosyasını düzenler

Paylaşımlı dosya kuralları

AGENTS.md agentlar tarafından değiştirilmez.

services/api/app/models.py ve packages/contracts/ için tek yazma sahibi Zeynep'tir.

Semra veya Gizem kontrat değişikliği istiyorsa kendi worklog'unda önerir; Zeynep uygular.

docker-compose.yml entegrasyon dosyasıdır. Gizem yalnız Postgres bölümünü, Semra yalnız Ollama bölümünü önerir; son birleştirmeyi Zeynep yapar.

Generated TypeScript ve OpenAPI dosyaları elle düzenlenmez.

Bir agent başka bir sahiplik alanında hata görürse düzeltmez; worklog'a CROSS_TEAM_REQUEST olarak yazar.

6. Kilitli veri kontratları

Canonical runtime kontratı Pydantic modelleridir. Aşağıdaki alan adları MVP boyunca değiştirilemez.

StudentTwin

{
  "student_id": "stu_ece_8a",
  "name": "Ece",
  "grade": 8,
  "learning_profile": {
    "preferred_formats": ["short_video", "interactive_sim"],
    "attention_span_min": 6,
    "strengths": ["gorsel_yorumlama"],
    "challenges": ["degisken_kontrolu"]
  },
  "topic_mastery": {
    "sivi_basinci": {
      "assisted_score": 70,
      "independent_score": 35,
      "status": "needs_simulation",
      "active_misconceptions": ["sivi_basinci_kap_sekline_baglidir"]
    }
  },
  "kiko_state": {
    "energy_level": 62,
    "current_zone": "derin_deniz_ussu",
    "mood": "curious"
  }
}

ContentTwin

{
  "content_id": "cnt_sivi_04",
  "title": "Aynı Yükseklik, Farklı Kap",
  "source_platform": "Fenigma",
  "url": "https://example.org/resource",
  "topic": "sivi_basinci",
  "target_misconception": "sivi_basinci_kap_sekline_baglidir",
  "format": "interactive_sim",
  "duration_min": 4,
  "difficulty": "medium",
  "why_template": "Kap şekli yanılgısını deneyle görünür kılar."
}

LearningEvidence

{
  "evidence_id": "ev_9021",
  "student_id": "stu_ece_8a",
  "topic": "sivi_basinci",
  "scenario_id": "derin_deniz_baraj_01",
  "performance_type": "independent",
  "misconception_resolved": true,
  "resolved_tag": "sivi_basinci_kap_sekline_baglidir",
  "confidence_delta": 35,
  "student_quote": "Kap şekli değil, derinlik ve yoğunluk önemlidir.",
  "ai_reasoning": "Öğrenci kap genişliği ile derinliği doğru ayırdı.",
  "teacher_flag": "ready_for_gaz_basinci"
}

7. Kilitli API sözleşmesi

Metot

Endpoint

Sahibi

GET

/api/health

Zeynep

GET

/api/twin/{studentId}

Zeynep

POST

/api/recommend

Zeynep

POST

/api/simulation/chat

Zeynep route, Semra service

POST

/api/simulation/evaluate

Zeynep route, Semra evaluator, Gizem transaction

GET

/api/teacher/dashboard

Zeynep route, Gizem query

POST

/api/demo/reset

Zeynep route, Gizem reset transaction

Frontend, gerçek endpoint hazır olmasa bile aşağıdaki mock response'larla çalışmaya devam etmelidir. Zilan backend'i beklemez.

8. Görev kuyrukları

Her agent kendi listesinde yukarıdan aşağıya ilerler. Bir task'in kabul kriterleri karşılanmadan sonraki task'e geçilmez.

Zilan — Gamification & Frontend Agent

ZILAN-GAM-01 — Frontend iskeleti ve tasarım tokenları

Amaç: React/Vite uygulama kabuğunu ve ortak görsel sistemi kur.

Yapılacaklar:

Öğrenci/öğretmen görünüm geçişini oluştur.

Renk, spacing, typography, radius ve motion tokenlarını tanımla.

Responsive layout sınırlarını kur.

prefers-reduced-motion desteği ekle.

API client arayüzünü gerçek endpoint yerine mock adapter ile başlat.

Kabul kriterleri:

npm run build başarılı.

360 px, 768 px ve 1440 px genişlikte yatay taşma yok.

Animasyon kapatıldığında tüm görevler kullanılabilir.

Backend olmadan mock verilerle ekran açılıyor.

ZILAN-GAM-02 — Baros Gezegeni haritası

Amaç: Üç bölgeyi StudentTwin durumuna göre göster.

Yapılacaklar:

Bataklık Geçidi: mastered, aydınlık.

Derin Deniz Üssü: needs_simulation, sarı uyarı ve aktif görev.

Zirve Kampı: foggy, sisli ve kilitli.

Bölge durumlarını hard-code etme; StudentTwin'den hesapla.

Kabul kriterleri:

Status değiştiğinde harita yeniden render oluyor.

Başarılı evidence sonrası Derin Deniz sisi kalkıyor.

Sadece renk kullanılmıyor; ikon/metin göstergesi bulunuyor.

ZILAN-GAM-03 — Kiko maskotu ve durum makinesi görünümü

Amaç: Kiko'nun curious, thinking, happy, concerned durumlarını görselleştir.

Kabul kriterleri:

Maskot asset'i özgün SVG/CSS veya proje tarafından sağlanan lisanslı asset.

Dış kaynaktan lisansı belirsiz asset kullanılmıyor.

Mood değeri API kontratından geliyor.

Animasyon performansı mobilde etkileşimi engellemiyor.

ZILAN-GAM-04 — Content-Twin ve simülasyon deneyimi

Amaç: Öneri kartlarını ve Kiko sohbetini tamamla.

Yapılacaklar:

“Neden bu içerik?” açıklamasını görünür yap.

Süre, format, kaynak ve eşleşme sinyallerini göster.

Öğrenci ve Kiko mesajlarını ayır.

Destekli/bağımsız görev etiketini görünür yap.

Loading, error, retry ve fallback durumlarını tasarla.

Kabul kriterleri:

Mock ve gerçek API aynı TypeScript interface'i kullanıyor.

Öğrencinin mesajı gönderildikten sonra çift gönderim engelleniyor.

AI timeout durumunda kullanıcı görevden düşmüyor.

ZILAN-GAM-05 — Öğretmen paneli

Amaç: Human-in-the-loop kanıt görünümünü hazırla.

Yapılacaklar:

Destekli ve bağımsız skorları ayrı göster.

student_quote ve ai_reasoning alanlarını yan yana sun.

AI kararının öneri olduğunu belirten açıklama ekle.

Evidence boş, başarılı ve inceleme gerekli durumlarını tasarla.

Kabul kriterleri:

Öğretmen paneli AI çıkarımını kesin gerçek gibi sunmuyor.

Ece demo sonrası yeni evidence kartı sayfa yenilemeden görünüyor.

ZILAN-GAM-06 — Frontend doğrulama ve teslim

Build, responsive ve accessibility kontrollerini çalıştır.

Browser console'da hata bırakma.

docs/worklogs/zilan.md içine ekranlar ve test sonuçlarını yaz.

Semra — AI & Simulation Agent

SEMRA-AI-01 — AI service interface ve provider sınırı

Amaç: Backend'den bağımsız test edilebilen AI arayüzünü kur.

Yapılacaklar:

KikoChatService interface'i oluştur.

EvidenceEvaluator interface'i oluştur.

Ollama/Qwen adapter'ını bu arayüzlerin arkasına koy.

Timeout değerini environment variable yap.

AI kodunun DB veya HTTP route'a doğrudan erişmesini engelle.

Kabul kriterleri:

Provider mock ile unit test edilebiliyor.

Model adı ve URL kod içine gömülmemiş.

Timeout kontrollü biçimde fallback'e düşüyor.

SEMRA-AI-02 — Sokratik Kiko promptu

Kurallar:

Türkçe konuş.

Öğrencinin yerine cevabı verme.

Bir mesajda yalnızca bir kontrol sorusu sor.

En fazla 60 kelime kullan.

Kap şekli yanılgısı düzeltilince yoğunluk transfer sorusuna geç.

Öğrenciyi küçük düşürme veya kesin yargılama yapma.

Kabul kriterleri:

En az 10 transcript fixture'ında doğrudan cevap verme ihlali yok.

Yanlış, kısmi doğru ve doğru açıklamalar için ayrı davranış testleri var.

SEMRA-AI-03 — Deterministik simülasyon state machine

State'ler:

misconception_present
→ depth_probe
→ density_transfer
→ ready_to_evaluate
→ completed

Kabul kriterleri:

LLM tamamen kapalıyken Ece akışı tamamlanıyor.

Aynı input aynı state transition'ı üretiyor.

State transition kodu prompt içine gömülmemiş.

SEMRA-AI-04 — Structured LearningEvidence evaluator

Yapılacaklar:

Pydantic LearningEvidence şemasını structured output olarak kullan.

temperature=0 ve sınırlı token budget kullan.

student_quote alanının transcript'te birebir bulunduğunu doğrula.

resolved_tag değerinin izinli misconception listesinde olduğunu kontrol et.

Geçersiz model çıktısını DB'ye göndermeden reddet.

Kabul kriterleri:

Bozuk JSON, eksik alan, uydurma alıntı ve yanlış tag testleri geçiyor.

Model hiçbir zaman StudentTwin'i doğrudan güncellemiyor.

SEMRA-AI-05 — Demo fallback ve AI test paketi

Modlar:

MOCK_MODE=true       → model çağrısı yok
DEMO_FALLBACK=true   → model hata/timeout sonrası deterministic evaluator
STRICT_AI=true       → hata görünür, otomatik fallback yok

Kabul kriterleri:

Ollama kapalıyken fallback testi geçiyor.

Timeout ve geçersiz JSON ayrı hata sınıflarıyla loglanıyor.

Öğrenci metninin tamamı production log'una yazılmıyor.

docs/worklogs/semra.md güncel.

Gizem — Database & Data Agent

GIZEM-DB-01 — PostgreSQL ve pgvector şeması

Amaç: Migration tabanlı veri katmanını oluştur.

Tablolar:

student_twins
content_twins
learning_evidences
simulation_sessions

Kabul kriterleri:

Migration sıfırdan çalışıyor.

Migration rollback edilebiliyor.

Primary key, foreign key ve gerekli check constraint'ler mevcut.

learning_evidences.student_id, StudentTwin'e bağlı.

performance_type yalnız assisted|independent kabul ediyor.

GIZEM-DB-02 — Repository katmanı

Repository interface'leri:

StudentTwinRepository
ContentTwinRepository
LearningEvidenceRepository
SimulationSessionRepository

Kabul kriterleri:

Router veya AI kodu raw SQL çalıştırmıyor.

Memory repository ve Postgres repository aynı interface'i uyguluyor.

DB unavailable durumunda uygulama açık bir health status döndürüyor.

GIZEM-DB-03 — Seed verileri

Yapılacaklar:

Ece başlangıç StudentTwin seed'i.

En az 24 ContentTwin kaydı.

Katı, sıvı ve gaz basıncı için dengeli dağılım.

Kaynak URL, doğrulama tarihi ve needs_human_review metadata'sı.

Kabul kriterleri:

Seed işlemi tekrar çalıştırıldığında duplicate üretmiyor.

Ece başlangıç skoru her reset sonrası 35.

ContentTwin ID'leri stabil.

Süresi doğrulanmamış içerikler doğrulanmış gibi işaretlenmiyor.

GIZEM-DB-04 — Evidence transaction ve concurrency

Amaç: Evidence kaydı ile Twin güncellemesini atomik yap.

Kabul kriterleri:

Evidence insert başarısızsa Twin skoru değişmiyor.

Twin update başarısızsa evidence kalıcılaşmıyor.

Aynı session_id + transcript_hash ikinci kez işlendiğinde duplicate evidence oluşmuyor.

Bağımsız skor yalnız performance_type=independent için güncelleniyor.

GIZEM-DB-05 — Demo reset ve veri doğrulama

Yapılacaklar:

Reset transaction'ı.

Evidence temizleme.

Ece ve içerik seed'lerini başlangıç durumuna döndürme.

DB health check.

Kabul kriterleri:

Reset yarıda kalırsa hiçbir değişiklik commit edilmiyor.

Reset sonrasında evidence listesi boş.

docs/worklogs/gizem.md içinde migration ve test sonuçları mevcut.

Zeynep — Backend & Integration Agent

ZEYNEP-BE-01 — Canonical kontratlar ve OpenAPI

Amaç: İlk entegrasyon bağımlılığını ortadan kaldır.

Yapılacaklar:

StudentTwin, ContentTwin, LearningEvidence Pydantic modelleri.

Request/response modelleri.

Enum ve validation sınırları.

OpenAPI export.

Frontend için generated TypeScript kontratları.

Kabul kriterleri:

extra=forbid veya eşdeğer strict validation aktif.

Puanlar 0..100, confidence delta 0..50.

Kontrat fixture'ları Semra, Gizem ve Zilan tarafından doğrudan kullanılabilir.

İlk kontrat commit'i mümkün olan en erken anda dev branch'ine alınır.

ZEYNEP-BE-02 — FastAPI iskeleti ve endpoint stub'ları

Yapılacaklar:

Tüm kilitli endpoint'leri oluştur.

Stub response'ları kontrata uygun döndür.

CORS allow-list kullan.

Merkezi hata formatı ve request ID ekle.

Swagger/OpenAPI erişimini doğrula.

Kabul kriterleri:

Her endpoint'in success, 404 ve 422 testi var.

Route'larda iş kuralı bulunmuyor; service/repository çağrılıyor.

ZEYNEP-BE-03 — Açıklanabilir recommendation motoru

Skor:

10  taban
45  aktif misconception eşleşmesi
20  format tercihi
15  attention span uyumu
10  difficulty uyumu
-10 maksimum süre cezası

Kabul kriterleri:

Sonuç aynı input için deterministik.

Her öneri why ve matched_signals döndürüyor.

Vektör sonucu pedagojik hard filter'ı geçersiz kılamıyor.

Ece için ilk öneri 6 dakikadan uzun değil.

ZEYNEP-BE-04 — AI ve DB entegrasyonu

Yapılacaklar:

/simulation/chat → Semra'nın chat service'i.

/simulation/evaluate → Semra evaluator + Gizem transaction.

/teacher/dashboard → Gizem aggregate query.

/demo/reset → Gizem reset service.

Kabul kriterleri:

Route katmanı model çıktısına güvenmiyor.

Validated evidence olmadan Twin güncellenmiyor.

Provider/DB hataları domain hata koduna çevriliyor.

ZEYNEP-BE-05 — Uçtan uca Ece akışı

Test senaryosu:

Ece Twin'i 35 bağımsız skorla gelir.

Recommendation uygun kısa içeriği seçer.

Kiko kap şekli hatasını yapar.

Öğrenci derinliği açıklar.

Kiko yoğunluk transfer sorusu sorar.

LearningEvidence oluşur.

Ece skoru 70 olur.

Yanılgı etiketi kaldırılır.

Öğretmen panelinde evidence görünür.

Reset sonrası başlangıç durumuna dönülür.

Kabul kriterleri:

E2E test tek komutla çalışıyor.

Model/internet kapalıyken aynı senaryo fallback ile geçiyor.

docs/worklogs/zeynep.md güncel.

9. Blocker yaşamadan paralel çalışma kuralları

Zilan backend'i beklemez. Kilitli JSON kontratlarından frontend mock üretir.

Semra endpoint'i beklemez. AI service'i saf Python interface ve fixture transcript ile geliştirir.

Gizem API'yi beklemez. Repository contract ve migration testleriyle ilerler.

Zeynep AI/DB implementation'ını beklemez. Fake service ve fake repository ile endpoint stub'larını tamamlar.

Shared interface hazır olduğunda fake adapter gerçek implementation ile değiştirilir.

Başka ekip alanında geçici kod yazılmaz; bu, daha sonra merge conflict üretir.

Blocker durumunda task bırakılmaz. Aynı modül içinde mock, fixture, unit test veya dokümantasyonla ilerlenir.

10. Git ve merge kuralları

Branch'ler

main
dev
feat/zilan-gamification
feat/semra-ai
feat/gizem-database
feat/zeynep-backend

Yasaklar

main branch'ine doğrudan push yapılmaz.

Başka geliştiricinin branch'ine push yapılmaz.

git reset --hard, force push ve geçmişi yeniden yazma kullanılmaz.

Başka sahiplik alanındaki değişiklik “küçük düzeltme” gerekçesiyle commit'e eklenmez.

Secret, API key, gerçek öğrenci verisi veya .env commit edilmez.

Commit formatı

feat(gamification): add Baros zone state rendering
feat(ai): add grounded evidence evaluator
feat(database): add idempotent evidence transaction
feat(backend): add recommendation endpoint
test(ai): cover hallucinated student quote
fix(database): rollback twin update on evidence failure

PR açıklaması

Her PR şu bilgileri içermelidir:

## Owner
Zilan | Semra | Gizem | Zeynep

## Task
TASK-ID

## What changed
- ...

## Contract impact
None | Requested in worklog

## Verification
- Command:
- Result:

## Integration notes
- ...

## Risks / fallback
- ...

Önerilen merge sırası

Zeynep: canonical contracts ve endpoint stub'ları.

Gizem: migrations, repositories ve seed.

Semra: AI services, evaluator ve fallback.

Zeynep: gerçek DB/AI entegrasyonu ve E2E.

Zilan: gerçek API adapter'ı ve son UI entegrasyonu.

Bu sıra geliştirme sırası değildir. Dört agent aynı anda çalışır; yalnız integration merge sırasıdır.

11. Ortak güvenlik ve kalite kuralları

Model çıktısı untrusted input kabul edilir.

LLM doğrudan SQL, repository veya StudentTwin update çağrısı yapamaz.

Öğrenci quote'u transcript'te bulunmadan evidence kabul edilmez.

assisted performans bağımsız mastery skorunu artırmaz.

Tek evidence production ortamında kesin mastery anlamına gelmez.

Demo verileri sentetik olmalıdır.

Loglarda tam öğrenci mesajları, kişisel bilgi veya secret bulunmamalıdır.

Her dış kaynak içerik URL'si doğrulama tarihi taşımalıdır.

UI, yalnız renkle anlam aktarmamalıdır.

Fallback modu demo sırasında görünür fakat kullanıcıyı görevden düşürmez.

12. Ortak definition of done

Bir task ancak aşağıdakilerin tamamı sağlandığında tamamlanmıştır:

Kod yalnız doğru sahiplik alanında değişmiştir.

İlgili unit/integration testleri eklenmiş ve çalışmıştır.

Lint/type-check/build sonucu başarılıdır veya çalıştırılamama nedeni worklog'da açıkça yazılmıştır.

Kontrat dışı alan eklenmemiştir.

Secret veya gerçek öğrenci verisi commit edilmemiştir.

Hata, loading ve fallback davranışı düşünülmüştür.

İlgili worklog güncellenmiştir.

Commit mesajı standarda uygundur.

PR entegrasyon notu başka agentın ek açıklama istemeden ilerleyebileceği kadar nettir.

13. Demo kabul kriterleri

Repository demo-ready sayılabilmek için:

docker compose up --build ile ayağa kalkmalı.

Öğrenci ve öğretmen görünümü açılmalı.

Ece StudentTwin başlangıç durumu doğru olmalı.

Recommendation gerekçeli içerik döndürmeli.

Derin Deniz simülasyonu direct-answer vermeden tamamlanmalı.

LearningEvidence doğrulanmalı ve saklanmalı.

Bağımsız skor 35 → 70 olmalı.

Öğretmen panelinde student_quote + ai_reasoning görünmeli.

Ollama kapalıyken fallback akışı çalışmalı.

Demo reset tüm veriyi başlangıç durumuna döndürmeli.

14. Agentların ilk mesajda kullanacağı kimlik komutları

Her geliştirici kendi agentına aşağıdaki tek satırlık başlangıç mesajını verebilir:

Zilan

Sen Zilan'ın Gamification & Frontend agentısın. Repo kökündeki AGENTS.md dosyasını tamamen oku, feat/zilan-gamification branch'inde kimliğini doğrula ve ilk tamamlanmamış ZILAN-GAM task'inden başlayarak ilerle.

Semra

Sen Semra'nın AI & Simulation agentısın. Repo kökündeki AGENTS.md dosyasını tamamen oku, feat/semra-ai branch'inde kimliğini doğrula ve ilk tamamlanmamış SEMRA-AI task'inden başlayarak ilerle.

Gizem

Sen Gizem'in Database & Data agentısın. Repo kökündeki AGENTS.md dosyasını tamamen oku, feat/gizem-database branch'inde kimliğini doğrula ve ilk tamamlanmamış GIZEM-DB task'inden başlayarak ilerle.

Zeynep

Sen Zeynep'in Backend & Integration agentısın. Repo kökündeki AGENTS.md dosyasını tamamen oku, feat/zeynep-backend branch'inde kimliğini doğrula ve ilk tamamlanmamış ZEYNEP-BE task'inden başlayarak ilerle.

15. Son kural

Agentın amacı en fazla kodu yazmak değil, kendi modülünü doğrulanabilir biçimde tamamlayarak diğer üç agentın çalışmasını bozmadan entegrasyona hazır hâle getirmektir. Belirsizlikte kapsam genişletilmez; kilitli kontratlar, sahiplik sınırları ve demo kabul kriterleri esas alınır.