# Semra — AI & Simulation Worklog

## SETUP-00 — Çalışma ortamı ve kalite kapıları

**Durum:** done (2026-11-28)

### Varsayımlar
- Ajan kuralları, takip dosyaları, denetçi ajanı ve hook'lar Semra'nın makinesinde yereldir (`.claude/`, `CLAUDE.local.md`, `.git/info/exclude`). Repoya girmezler, başka bir ekibin alanına dokunmazlar.
- Yerel Python 3.12 venv: `services/api/.venv` (gitignored, Zeynep'in konvansiyonuyla aynı yer).
- Kalite araçları: ruff, mypy `--strict` (pydantic plugin), bandit, pytest + pytest-timeout, gitleaks. Config'ler yerelde (`.claude/kalite/`), `pyproject.toml`'a dokunulmadı.

### Beklenen çıktı
- Sahiplik bekçisi: Semra'nın ajanının dosya araçlarıyla (Edit/Write) AGENTS.md §5 dışına yazmasını engeller. Bash ile yazım sezgisel olarak denetlenir; kesin güvence pre-commit/pre-push kapısındadır.
- Her Python düzenlemesinden sonra ruff ve `tests/ai`. Her commit'ten önce tam kalite kapısı + secret taraması + sahiplik kontrolü. Push yalnız `feat/semra-ai`'ye ve yalnız fast-forward.
- Görev kapanışında bağımsız denetçi (güvenlik, kontrat uyumu, test kalitesi).
- Bu kapılar yalnız Semra'nın makinesinde geçerlidir, takımın genelinde değil.

### Test sonucu
- İlk kurulum, pipe testleri (`echo '{"tool_input":{"file_path":...}}' | python3 .claude/hooks/sahiplik_bekcisi.py`): `models.py`, `AGENTS.md`, `apps/web/...`, `docs/worklogs/zeynep.md`, `ai/../models.py` → engellendi. Kendi alanım → izin verildi.
- Bağımsız denetim (denetçi oturumu) 3 YÜKSEK açık buldu: harf farkıyla yazılmış repo yolu bekçiyi atlatıyordu, staged rename yabancı bir dosyanın silinmesini gizliyordu, bekçi kendi dosyalarının düzenlenmesine izin veriyordu. Ayrıca 7 ORTA bulgu vardı. Hepsi düzeltildi; ayrıntılar ve yeniden test sonuçları aşağıda, "Denetim sonrası" bölümünde.

### Denetim sonrası (2026-11-28)
Denetçinin bulguları için yapılan değişiklikler:
- **YÜKSEK, harf farkıyla yazılan yol:** repo kökü harf duyarsız eşleşiyor (APFS). Korunan dosya kontrolü de harf duyarsız.
- **YÜKSEK, rename silmeyi gizliyordu:** git sorguları artık `--no-renames -z` ile çalışıyor. Rename, ayrı bir silme ve ekleme olarak görünüyor. Boşluklu ve Türkçe karakterli dosya adları da doğru okunuyor.
- **YÜKSEK, bekçinin kendi dosyaları:** bekçi, kalite kapısı, kurallar, ayarlar ve skill dosyaları "korunan" sınıfına alındı. Ajan bunları ancak kullanıcı onayıyla değiştirebilir.
- **ORTA bulgular:**
  - Bekçi beklenmeyen girdide artık yazımı engelliyor (fail-closed).
  - Kaynak varken test yoksa ya da hiç test toplanmazsa kapı KALDI veriyor.
  - Bash bekçisi eklendi. `git -C`/`-c` gibi global seçeneklerle yazılmış biçimler dahil olmak üzere `--no-verify`, `commit -n`, force push, main/dev'e push, `reset --hard`, rebase, amend ve hook yolu değişikliği **kazara kullanıma karşı** engelleniyor. Korunan dosyalara yazma girişiminde kullanıcıya soruluyor. Sezgisel bir kontrol: `python -c` ile yazma veya değişkenle kurulan yollar kapsam dışı.
  - pre-push hook'u eklendi: push yalnız `feat/semra-ai`'ye ve yalnız fast-forward.
  - Merge sırasında, çakışma çözümünde yabancı bir dosyaya elle yapılan müdahale yakalanıyor.
  - `student_quote` kuralı backend ile hizalandı: ham alt dizgi, normalizasyon yok.
- **DÜŞÜK bulgular:**
  - Log hijyeni kontrolü AST tabanlı oldu; çok satırlı çağrıları ve `len()` istisnasını doğru ele alıyor.
  - commit-msg yalnız `ai` ve `simulation` scope'larını kabul ediyor.
  - Ruff bir dosyayı yeniden biçimlendirirse ajana "dosyayı tekrar oku" uyarısı gidiyor.
- **Canlı doğrulama:** korunan `sahiplik.py` düzenlenirken Claude Code kullanıcıya onay penceresi gösterdi (Semra teyit etti). Yabancı dosyaya yazma girişimi de canlı oturumda engellendi.
- **İkinci denetim:** 3 yeni YÜKSEK bulgu daha çıktı ve düzeltildi:
  - Firmlink yolu (`/System/Volumes/Data/...`): yol kararı artık metinle değil, dosya kimliğiyle (`st_dev`, `st_ino`) veriliyor.
  - `~/.claude/settings.json` korumasızdı: artık korunan sınıfta. Ayrıca `disableAllHooks: false` eklendi.
  - `git -C`/`-c` ile kapıları atlatmak mümkündü: regex'ler ve `permissions.deny` bu biçimleri de kapsıyor.
- **Regresyon testi:** 91 senaryo, 91'i geçti (`bash .claude/kalite/bekci_testleri.sh`, yalnız Semra'nın makinesinde). Rename, boşluk, Türkçe karakter ve merge senaryoları geçici bir git reposunda denendi.
- **Tehdit modeli:** bu kapılar ajanın **kazara** kural ihlalini durdurmak için var; kasıtlı atlatmaya karşı tam bir güvenlik sınırı değiller. Ekip genelindeki asıl güvence PR incelemesi.
- **Bilinen sınırlar:**
  - Bash bekçisi sezgisel çalışıyor. Bash ile yabancı dosyaya yazmayı kesin olarak engellemiyor; bunu commit kapısı yakalıyor.
  - Kalite kapısı yalnız staged içeriği değil, çalışma ağacını test ediyor.

### Değişen dosyalar (repo)
- `docs/worklogs/semra.md`

### Kararlar
- **Senaryo (K-002):** Kiko kap şekli yanılgısını kasıtlı olarak kendisi dile getirir, öğrenci düzeltir (öğreterek öğrenme). Evidence öğrencinin düzeltme cümlesinden çıkar. Kontrat alanları değişmez.

### CROSS_TEAM_REQUEST
1. **Zeynep, kontratları dev'e alma:** BE-01 kontratları (`models.py`, `packages/contracts/`) `dev`'e alınırsa SEMRA-AI-01'den itibaren `app.models` import edilebilir. AGENTS §ZEYNEP-BE-01: "İlk kontrat commit'i mümkün olan en erken anda dev branch'ine alınır."
2. **Zeynep, fixture diyaloğu (K-002):** `packages/contracts/fixtures/simulation_chat.response.json` (21f0b3b itibarıyla) Kiko'nun cevabında yanılgıyı öğrenciye mal ediyor ("İlginç bir fikir! ..."). Kararlaştırılan akışta Kiko yanılgıyı kendisi ortaya atar, öğrenci düzeltir. `reply.text` metninin buna uygun olarak güncellenmesini öneriyorum. Örnek metni ben yazabilirim. Alan adları aynı kalır.
   Ek not: `student_quote` doğrulaman ham alt dizgi (`services.py` `ev.student_quote in t`). Evaluator'ı da aynı kurala göre yazacağım (normalizasyon yok).
3. **Zeynep, test yolu:** `services/api/pyproject.toml` → `testpaths` içine `../../tests/ai` eklenmesi (şu an yalnız contract ve integration var).
4. **Zeynep, ekip geneli kalite (öneri):** `requirements-dev.txt`'ye `ruff`, `mypy`, `pytest-timeout`. `pyproject.toml`'a ortak ruff/mypy config. Opsiyonel GitHub Actions: ruff + mypy + pytest + gitleaks. Kullandığım yerel config örnek olarak paylaşılabilir.
5. **Zeynep, entegrasyon yüzeyi (onay):** `orchestration/ports.py` içindeki `KikoChatService` / `EvidenceEvaluator` / `KikoTurn` / `EvaluationResult` Protocol'lerini olduğu gibi implement edeceğim, ayrı interface tanımlamayacağım. `evidence_id` evaluator içinde deterministik üretilecek (modelden alınmaz). Hata sınıflarım `AITimeoutError`, `AIInvalidOutputError`, `AIUnavailableError` olacak; `DomainError`'a çevirmeyi sana bırakıyorum.
6. **Zeynep/Zilan, K-002 açılış akışı:** Kiko ilk konuşmalı, ama `reply()` bir öğrenci mesajıyla tetikleniyor. Önerim: öğrencinin ilk mesajına (ör. "Başlayalım") Kiko yanılgıyı dile getirerek cevap verir. API değişmez.
7. **Ekip (bilgi):** Kilitli model `Qwen3-8B` için Ollama etiketi `qwen3:8b` olarak varsayıldı. Model adı env'den okunacak, koda gömülmeyecek.

### ARCHITECTURE_CHANGE_REQUEST — Bulut LLM yedek provider (AI sorumlusu önerisi, ekip onayına sunuldu)
- **Durum:** Semra (AI sorumlusu) destekliyor. AGENTS §4 gereği ekibin bilgisine ve onayına sunuluyor. Onay gelene kadar bulut adımı kodda **varsayılan olarak kapalı** kalacak. Demo varsayılanı Ollama + deterministik yedek.
- **Değişiklik:** AI katmanına OpenAI uyumlu tek bir provider eklenir. Varsayılan yine **Ollama `qwen3:8b`** (kilitli karar korunuyor). Bulut sağlayıcısı (ör. Groq) yalnız env ile açılan bir **yedek**. Son yedek deterministik akış.
- **Gerekçe:** Demo makinesinde yerel model yavaş veya kapalı kalabilir. 14b, 16 GB'lık bir makineyi kullanılamaz hâle getiriyor.
- **Etki:**
  - Kod: yalnız `services/api/app/ai/`.
  - Kontrat: değişiklik yok.
  - Env (öneri, `.env.example` Zeynep'te): `LLM_BASE_URL`, `LLM_MODEL`, `LLM_TIMEOUT_S`, `LLM_FALLBACK_BASE_URL`, `LLM_FALLBACK_MODEL`, `LLM_FALLBACK_API_KEY`, `MOCK_MODE`, `DEMO_FALLBACK`, `STRICT_AI`.
- **Güvenlik ve gizlilik:** anahtar yalnız `.env`'de durur, commit edilmez. Bulut açıkken öğrenci rolündeki kişinin yazdığı her metin sağlayıcıya gider. Bu yüzden bulut yalnız sentetik demo oturumlarında açılır. Her istekte `fallback_used` ve logdaki sağlayıcı adı bulutun kullanıldığını görünür kılar. Bulut kapalıyken sistem aynen çalışır.

### CROSS_TEAM_REQUEST — docker-compose Ollama bölümü önerisi (Zeynep birleştirir)
- **Mac:** Docker Desktop Apple GPU'yu (Metal) kullanamaz, container içindeki Ollama çok yavaş çalışır. Bu yüzden Mac'te Ollama yerel çalışmalı. Backend servisine `LLM_BASE_URL=http://host.docker.internal:11434/v1` verilmeli.
- **GPU'lu Linux/Windows:** compose'da `ollama` servisi opsiyonel bir profil olarak kalabilir (`profiles: ["ollama"]`).
- **Geliştirme:** Ollama gerekmez, `MOCK_MODE=true` yeterli.

## SEMRA-AI-01 — AI service interface ve provider sınırı

**Durum:** done (2026-11-28) — kalite kapısı GEÇTİ, bağımsız denetim 2. turda GEÇTİ

### Varsayımlar
- Entegrasyon interface'leri (`KikoChatService`, `EvidenceEvaluator`, `KikoTurn`, `EvaluationResult`) Zeynep'in `app/orchestration/ports.py` dosyasında. Yeniden tanımlanmayacak (K-004). Gerçek implementasyonlar AI-02/03 (chat) ve AI-04'te (evaluator) yazılacak. AI-01 bunların altyapısını kuruyor.
- AI katmanı FastAPI'ye, DB'ye, repository'lere ve route'lara bağlı değil. Hatalar kontrattaki `ErrorCode` değerini taşır; `DomainError`'a çeviri backend'de yapılır.
- HTTP için standart kütüphane `urllib` değiştirilebilir bir taşıma katmanının arkasında kullanılıyor (K-008). Runtime'a yeni bağımlılık eklenmiyor (`httpx` yalnız dev bağımlılığı).
- Tek bir OpenAI uyumlu provider var (`/v1/chat/completions`). Ollama da bulut da aynı kodla konuşulur (K-006). Bulut yedeği varsayılan olarak kapalı.
- Model adı ve URL koda gömülü değil; `MOCK_MODE=false` iken env'de yoksa açık bir hata verilir.

### Beklenen çıktı
- `services/api/app/ai/{__init__,errors,config,provider,transport,openai_compat,fallback}.py`
- `tests/ai/` altında config, adapter (sahte taşıma katmanı, ağ yok), fallback modları ve mimari sınır testleri

### Test sonucu
- `bash .claude/kalite/kontrol.sh tam` → GEÇTİ: ruff, mypy `--strict` (7 dosya), bandit, gitleaks, log hijyeni.
- `PYTHONPATH=services/api services/api/.venv/bin/python -m pytest tests/ai -q` → **106 passed** (denetim düzeltmeleri sonrası; transport testleri 5 tekrarda kararlı).
- Mimari test mutasyonla doğrulandı: `app/ai/` altına `from app.repositories ...` ve `from fastapi ...` eklenince test kırmızıya döndü, dosya silindi.

### Değişen dosyalar
- `services/api/app/ai/{__init__,errors,config,provider,transport,openai_compat,fallback}.py`
- `tests/ai/{test_config,test_openai_compat,test_fallback,test_architecture,test_transport}.py`

### Entegrasyon notları (Zeynep)
- **Hata çevirisi:** `except AIError as exc: raise DomainError(exc.code, exc.message) from exc`. Mesajlarda öğrenci metni yok.
- **Ayarlar:** `AISettings.from_env()` env listesi `app/ai/config.py` docstring'inde. `.env.example` önerisi:
  `LLM_BASE_URL=http://localhost:11434/v1`, `LLM_MODEL=qwen3:8b`, `LLM_EXTRA_BODY={"reasoning_effort":"none"}` (Qwen3 düşünmesini kapatır; ölçümde süre 37 sn → 15 sn, `think:false` bu uçta yok sayılıyor), `LLM_TIMEOUT_S=20`, `DEMO_FALLBACK=true`, `MOCK_MODE=false`, `STRICT_AI=false`, `LLM_FALLBACK_ENABLED=false`. Compose içinden Mac'te `LLM_BASE_URL=http://host.docker.internal:11434/v1`.
- **Yedek zinciri:** `run_with_fallback(...)` bir `Outcome(value, source, fallback_used)` döndürür. `fallback_used`, kontrattaki `SimulationChatResponse.fallback_used` alanına doğrudan gider. `MOCK_MODE`'da da `True` olur (model kullanılmadı).
- **Port implementasyonları henüz yok:** `KikoChatService` AI-02/03'te, `EvidenceEvaluator` AI-04'te gelecek. `dependencies.py` o zamana kadar fake'lerle çalışmaya devam eder.
- **CROSS_TEAM_REQUEST (tekrar):** `pyproject.toml` `testpaths` içine `../../tests/ai` eklenmesi. Şimdilik `PYTHONPATH=services/api` ile çalıştırılıyor.

### Bağımsız denetim (denetçi oturumu) ve düzeltmeler
İlk denetim KALDI dedi: 1 YÜKSEK ve 4 ORTA bulgu. Denetçi bulguları gerçek `UrllibTransport` ve yerel sunucularla kanıtladı.
- **YÜKSEK, kapanmamış `<think>` cevabı sızdırıyordu:** token sınırında kesilen düşünce bloğu (doğru cevap dahil) geçerli Kiko metni olarak dönüyordu. Artık `finish_reason=length` ve dengesiz `think` etiketleri `AIInvalidOutputError` veriyor (5 test).
- **ORTA, yönlendirmede anahtar sızıyordu:** `urllib` 302'yi izliyor ve `Authorization` başlığını yeni hosta taşıyordu. Artık yönlendirme izlenmiyor; 3xx yanıt `AIUnavailableError` oluyor. Gerçek iki sunuculu testle kanıtlandı: ikinci sunucuya hiç istek gitmiyor.
- **ORTA, kesik gövde yakalanmadan kaçıyordu:** `HTTPException` ve kalan bayt kontrolü ile artık `AIUnavailableError` oluyor ve yedeğe düşülüyor.
- **ORTA, `UrllibTransport` testsizdi:** `tests/ai/test_transport.py` eklendi. Yalnız 127.0.0.1 üzerinde 9 test: başarı, timeout, bağlantı reddi, kesik gövde, yönlendirme, HTTP hatası, aşırı büyük gövde, şema reddi.
- **ORTA, bulut kodu ekip onayından önce yazıldı:** **AI sorumlusu (Semra) kararıyla kodda tutuluyor.** Varsayılan kapalı (`LLM_FALLBACK_ENABLED=false`), https zorunlu. ACR ekibin bilgisine sunuldu. Ekip itiraz ederse `LLM_FALLBACK_*` okuması tek bir fonksiyondan çıkarılabilir.
- **DÜŞÜK bulgular:**
  - Yanıt gövdesi 2 MB ile sınırlandı.
  - Timeout'un her soket işlemine ayrı uygulandığı docstring'de belgelendi.
  - MOCK_MODE'un STRICT_AI'ı ezdiği belgelendi ve testlendi.
  - Mimari testin yalnız statik import'lara baktığı bilinen bir sınır olarak kaldı.
- **Denetçinin AI-04 notu:** OpenAI strict modu tüm alanların required olmasını ve `additionalProperties:false` ister. `LearningEvidence` şeması buna göre kontrol edilecek.
