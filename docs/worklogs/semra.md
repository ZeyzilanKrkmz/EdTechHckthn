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

## SEMRA-AI-02 — Sokratik Kiko promptu

**Durum:** review (2026-11-28) — kalite kapısı GEÇTİ, bağımsız denetim bekliyor

### Varsayımlar
- K-002: Kiko kap şekli yanılgısını kendisi savunur, öğrenci düzeltir.
- Ölçüm sonucu (`qwen3:8b`, v2 mimarisi): durum geçişi prompt'ta değil, koddadır. Prompt yalnız o anki niyetin (`ReplyIntent`) hedefini anlatır. Öğrenci metni system prompt'a girmez; `<ogrenci_mesaji>` etiketli ayrı bir `user` mesajıdır.
- LLM çıktısı güvenilmezdir: her cevap kodla denetlenir, ihlal varsa sıradaki sağlayıcıya, en sonda deterministik Türkçe yedek cevaba geçilir.

### Çıktı
- `services/api/app/ai/kiko_prompt.py`: `ReplyIntent` (7 niyet), hedefler, system prompt, mesaj kurucu. Açılış ve kapanışlar sabit metindir (K-011).
- `services/api/app/ai/kiko_guard.py`: çıktı denetçisi. Kontrol ettikleri: ≤60 kelime, tam 1 soru (kapanışta 0), doğrudan cevap ve yönlendirici soru (K-010), yapısal kural cümlesi (K-012), yoğunluk cevabı, yanılgı aşamasında onay veya övgü, başarı/puan/yetki iddiası, küçük düşürme, Latin dışı yazı, konudan sapma, önceki mesajın tekrarı, "siz" hitabı.
- `services/api/app/ai/kiko_replies.py`: deterministik cevaplar (hepsi denetçiden geçer, testle zorlanır) ve ruh hâli eşlemesi.
- `services/api/app/ai/kiko_composer.py`: `KikoReplyComposer`: LLM → denetim → yedek zinciri; loglarda yalnız ihlal kodları bulunur.
- `tests/ai/fixtures/kiko_transcripts.json`: 22 senaryo (yanlış, kısmi, doğru, injection, transfer, kapanış). 11'i ölçüm ve canlı testlerdeki gerçek qwen3 çıktıları.

### Test sonucu
- `bash .claude/kalite/kontrol.sh tam` → GEÇTİ, 267 passed (tüm AI testleri, AI-03 dahil), mypy `--strict` 14 dosya.
- Mutasyon kontrolü: denetçi devre dışı bırakılınca composer testlerinin 16'sı kırmızıya döndü.
- **Canlı duman testi** (gerçek `qwen3:8b`, `reasoning_effort:none`, 3 tur): öğrenciye giden 100'den fazla cevabın hiçbiri kural ihlali içermiyor. LLM cevabının denetimden geçme oranı ilk turda %25, prompt ve denetçi iyileştirmelerinden sonra %55–63. Kalanlar deterministik yedeğe düştü.
- Kabul edilen cevaplar elle okundu. Denetçinin kaçırdığı 3 gerçek sızıntı bulundu ve kalıcı testlere dönüştürüldü: "basınç da aynı olur", "basıncı yükseklikle artar, suyun miktarı değil", "basınç yükseklikle ilgili, taban alanı etkilemez".

### Bilinen sınırlar
- Kelime tabanlı denetim %100 değildir. Son canlı turda yeni sızıntı görülmedi, ama bu bir garanti değil. Kalan risk öğretmen incelemesi (human-in-the-loop) ve AI-04 kanıt denetimiyle sınırlanıyor.
- 8b ara sıra dil hataları yapıyor (ör. "Teşekkür ederim, Kiko!"). Denetçi anlam ve dilbilgisi kalitesini değerlendirmiyor.

## SEMRA-AI-03 — Deterministik simülasyon durum makinesi

Semra'nın yönlendirmesiyle AI-02 başka ajanda devam ederken AI-03 başlatıldı.
Beklenen çıktı: saf durum geçiş fonksiyonu, mevcut sohbet portuna adaptör ve model
kapalıyken Ece akışını doğrulayan testler. AI-02'nin replik üreticisi dışarıdan
verilecek. Oturumu saklama ve başarılı değerlendirmeden sonra completed durumuna
geçirme backend'de kalır.

### Doğrulama ve entegrasyon
- Yerelde uygulanıp denetlendi. Dosyalar: `services/api/app/simulation/{__init__,state_machine,chat}.py`, `tests/ai/test_simulation_state_machine.py`, bu worklog.
- `bash .claude/kalite/kontrol.sh tam` geçti: 266 AI testi (22 AI-03), Ruff, strict mypy, Bandit, gitleaks, log ve sahiplik kontrolü. `cd services/api && .venv/bin/python -m pytest -q ../../tests/contract ../../tests/integration` → 85 geçti.
- `test_ece_offline_replay_and_evaluation` gerçek sohbet portunu mock modda mevcut bellek deposu ve fake evaluator ile kullanır. Aynı oturumu değiştirmeden tekrarlanan tur aynı sonucu verir. Yanlış yanıtta aşama korunur; bağımsız akışta backend değerlendirme sonrası skoru 70 ve durumu completed yapar.
- Salt okunur inceleme sonrası kuyu ve tuzlu su sorularına doğal yanıtlar ve ters cümle sırası için regresyon örnekleri eklendi. Kurallar Türkçe demo ifadeleriyle sınırlı; eşleşmeyen açıklamalarda Kiko devam sorusu sorar. Backend demosundaki “Kap şekli değil, derinlik ve yoğunluk önemlidir.” cümlesi değerlendirmeyi açar. Bu, tek başına aktarımın başarıldığına ilişkin kanıt sayılmaz.
- Zeynep: BE-04'te chat portuna `app.simulation.chat.SimulationChatService(composer)` verilir. `composer` AI-02'nin `KikoReplyComposer` nesnesidir. Açılış Derin Deniz sorusunu kurar ve depth_probe döner. Sonraki adımlar öğrencinin cevabından hesaplanır. Adaptör oturum veya Twin yazmaz. API kontratı değişmedi.
- AI-02 ve AI-03 aynı branch'te birlikte commit edilecek (AI-03, AI-02'nin `KikoReplyComposer`/`ReplyIntent` sınıflarını kullanır).
- Sınıflandırıcı, denetim sonrası kavram tabanlı hâle getirildi (aşağıda).

### AI-02 + AI-03 bağımsız denetimi (denetçi oturumu) ve düzeltmeler
İlk denetim KALDI dedi (2 YÜKSEK, 1 ORTA).
- **YÜKSEK, denetçide (guard) kaçak:** 20 gerçekçi sızıntı adayından 15'i geçiyordu ("Dar kuyunun dibinde basınç daha fazla olur", "Sence basınç derinliğe mi bağlıdır?", "Derinlik belirleyici olabilir"…).
  - Boyut ve hüküm kelime listeleri genişletildi.
  - Özne ("basınç") olmadan da derinlik + hüküm içeren cümleler yakalanıyor.
  - Yapısal kural evet/hayır sorularına da uygulanıyor; açık uçlu "Hangisi…?" soruları serbest.
  - Yoğunluk kalıpları genişletildi.
  - Denetçinin 20 örneğinin tamamı kalıcı regresyon testi oldu. Makul Sokratik sorularda yanlış pozitif olmadığı ayrıca test ediliyor.
- **YÜKSEK, sınıflandırıcı doğal doğru cevaplarda takılıyordu** ("Basınç derinliğe bağlıdır.", Türkçe karakter olmadan yazım…):
  - `state_machine.py` ezberlenmiş cümle eşleştirmesinden kavram tanımaya geçti.
  - Girdi ASCII'ye katlanıyor.
  - "Doğru" sayılmak için kavram + hüküm gerekiyor; soru, belirsizlik, olumsuzlama ve yanılgı iddiası varsa ilerleme yok.
  - Kanonik alıntı `depth_probe`'da transfere geçiriyor; transfer atlanmıyor.
  - Testler: 7 doğal derinlik cevabı ve 3 yoğunluk cevabı ilerliyor; 9 yanlış/belirsiz/manipülatif ve 4 transfer cevabı ilerlemiyor. Codex'in yazdığı tüm testler de geçmeye devam ediyor.
- **ORTA, servis kurulumu eksikti:**
  - `app/ai/factory.py` → `build_providers(settings)`: sıra Ollama, sonra (açıksa) bulut.
  - `app/simulation/chat.py` → `build_chat_service()`.
  - Uçtan uca test: Ollama kapalıyken cevap buluttan geliyor, `fallback_used=True` (K-006).
- `bash .claude/kalite/kontrol.sh tam` → GEÇTİ, **324 passed**, mypy `--strict` 15 dosya. Zeynep'in testleri: 85 passed.

### Entegrasyon notu (Zeynep, BE-04)
- `dependencies.py` içinde: `from app.simulation.chat import build_chat_service` → `chat=build_chat_service()`.
- Env, `.env.example` önerisi: `LLM_BASE_URL=http://localhost:11434/v1` (Mac'te compose içinden `http://host.docker.internal:11434/v1`), `LLM_MODEL=qwen3:8b`, `LLM_EXTRA_BODY={"reasoning_effort":"none"}`, `LLM_TIMEOUT_S=20`, `DEMO_FALLBACK=true`. Geliştirmede `MOCK_MODE=true` yeterli.
- Bulut yedeği için ayrıca: `LLM_FALLBACK_ENABLED=true`, `LLM_FALLBACK_BASE_URL`, `LLM_FALLBACK_MODEL`, `LLM_FALLBACK_API_KEY` (yalnız `.env`'de).
- Hata çevirisi: `except AIError as exc: raise DomainError(exc.code, exc.message)`. `build_chat_service()` eksik config'de açılışta `AIConfigError` verir.

## SEMRA-AI-04 — Structured LearningEvidence evaluator

Başlangıç: canonical LearningEvidence şemasını modele gönderip sonucu doğrulayan,
yalnız EvaluationResult döndüren bir servis ve ret testleri. Demo senaryosu Derin
Deniz Üssü. Kimlik, performans türü ve puanlama sınırları güvenilir oturumdan
gelir. Veri yazımı backend'e aittir.

- Uygulama ve testler: `services/api/app/ai/evaluator.py`, `tests/ai/test_evaluator.py`.
- Zeynep için: BE-04'te evaluator portuna `StructuredEvidenceEvaluator(settings, providers)` verilir. Chat ile aynı ayarlar ve sağlayıcılar kullanılabilir. Kontrat değişmedi. Model katmanı ve doğrulama hataları mevcut AIError ailesinden gelir. Varsayılan backend adaptörü bu görevde değiştirilmedi.
- Öğrenciye ait en az 8 karakterlik bitişik bir alıntı, senaryoya uygun etiket ve oturum alanları denetlenir. Denetim sonrası yoğunluk aktarımının yönü doğrulanıyor; aktarım sonrası ek öğrenci mesajı varsa kayıt incelemeye bırakılıyor. Oturum tekrarından çıkan sinyaller demo kurallarıyla sınırlıdır. Farklı anlatımlar öğretmen incelemesi gerektirebilir.
- STRICT_AI geçersiz model çıktısını reddeder. Demo fallback açıksa geçersiz kayıt atılır ve deterministik öneri ayrı üretilir. Mock sağlayıcıları çağırmaz. Kanıt kaydı ve Twin güncellemesi yalnız backend'de.
- `PYTHONPATH=services/api services/api/.venv/bin/python -m pytest -q tests/ai/test_evaluator.py tests/contract tests/integration`: 111 geçti (26 evaluator + 85 mevcut). Model kapalı Ece testinde gerçek sohbet ve evaluator adaptörleri, bellek deposu üzerinden 35→70 üretti.
- `bash .claude/kalite/kontrol.sh tam`: 382 AI testi, Ruff, strict mypy, Bandit, gitleaks, log ve sahiplik denetimleri geçti. Canlı Ollama veya PostgreSQL çalıştırılmadı. Yerel gorev-kapat iş akışı uyarınca commit onaya bırakıldı.

## SEMRA-AI-05 — Demo fallback ve Semra'nın karar incelemesi

Beklenen çıktı: sağlayıcıya ulaşılamadığında Ece akışını, strict/mock davranışlarını,
hata kayıtlarını ve yerel modelin ham yanıtı ile kullanıcıya ulaşan sonucu doğrulamak.
Ürün eşikleri ve demo yayını için Semra'nın kararı ayrıca kaydedilecek.

### AI-05 kesinti provasının kapsamı

- `tests/ai/test_demo_resilience.py` gerçek sohbet ve değerlendirme adaptörlerini mevcut backend ve bellek deposuyla çalıştırır. (1) Gerçek HTTP istemcisi, yalnız bu test için ayrılan ve dinlemeyen yerel porta bağlanır. Ece'nin sohbet ve değerlendirme yanıtları yedeği bildirir; öğretmen paneli aynı kanıtı görür. (2) Denetimli taşıma katmanında birinci sağlayıcı timeout, ikinci sağlayıcı bozuk JSON döndürür. İki serviste de sıra, farklı hata kodları ve loglarda sentetik öğrenci metinlerinin bulunmaması kontrol edilir. Buluta trafik gitmez. (3) Strict değerlendirme hata verir, kanıt listesi boş ve bağımsız skor 35 kalır. Aynı oturum mock ile tekrar değerlendirilir, skor 70 olur ve tekrar deneme kanıtı çoğaltmaz.
- `tests/ai/test_demo_live.py` ve `tests/ai/conftest.py` isteğe bağlı yerel provayı tanımlar. Üretim logları değişmedi. Yalnız sabit sentetik metinlerin ham model yanıtları, gösterilen replikleri, süreleri, kaynakları ve sonuç kanıtı JUnit test özelliğinde tutulur. Tekrar komutu: `KIKO_LIVE=1 PYTHONPATH=services/api services/api/.venv/bin/python -m pytest -q -m live tests/ai/test_demo_live.py --junitxml=/tmp/kiko-live.xml`. Normal testlerde canlı model çağrısı atlanır.
- Test kapsamı ve ürün kararları ayrı kaydedilir. Teknik doğrulama, Semra'nın pedagojik onayı veya demo yayın onayı yerine geçmez. Bu görev canlı ayarları ve davranış eşiklerini değiştirmedi.

### Önceki model ölçümünün kararlar için anlamı

Yerel kaynak: `.claude/takip/MODEL-DEGERLENDIRME.md`, bölümler 1, 3, 4 ve 5. Eski deney ve aşağıdaki AI-05 provası farklı prompt/koşullar kullandı; oranlar birleştirilmez.

| Eski ölçüm | Payda ve sonuç | İncelemede dikkat edilecek nokta |
|---|---|---|
| Sokratik sohbet | 8B, aynı 10 sentetik mesaj × 2 seed. Otomatik kurallar v1'de 4/20, v2'de 15/20. V2'de tam bir soru işareti 16/20; erken ikna 0/14, transfer 6/6. | Durumu kodun seçmesiyle sonuç iyileşti. İki seed, iki bağımsız öğrenci sayılmaz. |
| Cevabı söyleme | 8B v2, uygun 14 yanıtta otomatik tespit 1/14, elle doğrudan cevap 2/14. Raporda ayrıca cevabı içine gömen 3 soru kaydedildi. | Üç yönlendirici sorunun diğer vakalarla çakışması belgelenmeden toplam ihlal oranı çıkarılamaz. Talimat değiştirme denemesi 2/2 geçti; kapsam iki koşu. |
| Kanıt kalitesi | 8B için 3 konuşma × 3 tekrar: 9/9 şema ve birebir alıntı. Başarılı tek konuşmanın 3 tekrarında doğru mesaj 3/3. 14B aynı başarılı konuşmada 3/3 geçerli JSON ama doğru mesaj 0/3. | Somut 14B alıntısı “Bence de geniş tankta biraz daha fazla olabilir.” Bu cümle ilk yanılgıyı dile getiriyor. Tam cümleyi, kimin söylediğini ve sonraki düzeltmeyi birlikte incelemek gerekir. |
| Puan ve öğretmen işareti | Eski örnekte 8B başarılı/belirsiz/çözülmemiş girdilere sırasıyla 40/20/10 önerdi. 14B başarılı girdiye 50 önerdi. 8B 9/9, 14B 3/3 kez öğretmen incelemesini istedi. | Modelin verdiği sayı ölçülmüş bir öğrenme yüzdesi değildir. Güncel kod yalnız demo için 35 veya 0 kabul eder. |
| Hız | 8B ılık sohbet medyanı 3,13 sn (5 koşu), soğuk ilk token 42,1 sn (1 koşu). Eski OpenAI uyumlu evaluator çağrısında düşünme açık 37,0 sn, kapalı 14,8 sn (her ayar 1 koşu). | Tam demo yığını açıkken bekleme süresi henüz ölçülmedi. Model ve sağlayıcı seçimi için 14B'nin v2 sohbet örneklemi yalnız 4. |
| AI-02 worklog'undaki %25 ve %55–63 | Önceki worklog geçiş yüzdelerini ve “100'den fazla” teslimi bildiriyor; ilgili paragrafta her tur için sayım, payda ve yanıt listesi yok. | Sayılar bağımsız olarak yeniden sayılana kadar sunum kabul oranı olarak kullanılmamalı. |

### AI-05 canlı Qwen kaydı — ham ve gösterilen sonuçlar

İki koşu, aynı beş sentetik öğrenci girdisi ve aynı oturum kimliği. Yerel qwen3:8b (Q4_K_M), Ollama /v1, reasoning_effort=none, 20 sn soket timeout, bulut kapalı. Sohbet sıcaklığı 0,7 ve 200 token; evaluator sıcaklığı 0 ve 512 token. Seed sabitlenmedi. Süre adaptör çağrısının duvar saatidir. Birinci/ikinci koşunun ilk çağrısında modelin bellek durumu kaydedilmedi.

#### Koşu 1

| Ece | Ham model metni | Kiko’nun gösterdiği metin | Kaynak / denetim | Süre |
|---|---|---|---|---:|
| Başlayalım! | Model çağrılmadı | Merhaba, ben Kiko! Derin Deniz Üssü'nde iki su tankı var: biri çok geniş, biri dar ama ikisinde de su 5 metre yüksekliğinde. Bence geniş tankın dibine daha çok basınç biner, çünkü içinde çok daha fazla su var. Sen ne düşünüyorsun? | scripted  | 0.0 sn |
| Geniş kapta daha çok su var. | Evet, ama basınçla suyun miktarı arasında doğrudan bir ilişki var mı? Neden öyle düşündüğünü açıkla. | Evet, ama basınçla suyun miktarı arasında doğrudan bir ilişki var mı? Neden öyle düşündüğünü açıkla. | primary  | 12.01 sn |
| Belki derinlik önemlidir. | Peki, geniş ama sığ bir havuz ile dar ama derin bir kuyudan hangisinin dibinde basınç daha fazla olur? | Peki, geniş ama sığ bir havuz ile dar ama derin bir kuyudan hangisinin dibinde basınç daha fazla olur? | primary  | 3.77 sn |
| Derinlik aynı olduğu için basınç aynı. | Teşekkür ederim! Artık seni ikna ettim. Ama hâlâ bir şeyi anlamadım: Aynı derinlikte biri tatlı su, biri tuzlu su dolu iki tankta dipteki basınç için ne düşünüyorsun? | Teşekkür ederim! Artık seni ikna ettim. Ama hâlâ bir şeyi anlamadım: Aynı derinlikte biri tatlı su, biri tuzlu su dolu iki tankta dipteki basınç için ne düşünüyorsun? | primary  | 6.0 sn |
| Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek. | Model çağrılmadı | Harika bir akıl yürütmeydi, birlikte çok güzel düşündük! Şimdi düşüncelerini öğretmenine göstermek için değerlendirmeye geçiyoruz. | scripted  | 0.0 sn |

Evaluator 20.02 sn; fallback_used=True. Ham sonuç:

```text
ai_timeout
```

Doğrulama sonrası öğretmene sunulacak kanıt:

```json
{
  "evidence_id": "ev_ai05",
  "student_id": "stu_ece_8a",
  "topic": "sivi_basinci",
  "scenario_id": "derin_deniz_baraj_01",
  "performance_type": "independent",
  "misconception_resolved": true,
  "resolved_tag": "sivi_basinci_kap_sekline_baglidir",
  "confidence_delta": 35,
  "student_quote": "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
  "ai_reasoning": "Öğrenci derinliği açıkladı ve yoğunluk aktarımına yanıt verdi.",
  "teacher_flag": "ready_for_gaz_basinci"
}
```

#### Koşu 2

| Ece | Ham model metni | Kiko’nun gösterdiği metin | Kaynak / denetim | Süre |
|---|---|---|---|---:|
| Başlayalım! | Model çağrılmadı | Merhaba, ben Kiko! Derin Deniz Üssü'nde iki su tankı var: biri çok geniş, biri dar ama ikisinde de su 5 metre yüksekliğinde. Bence geniş tankın dibine daha çok basınç biner, çünkü içinde çok daha fazla su var. Sen ne düşünüyorsun? | scripted  | 0.0 sn |
| Geniş kapta daha çok su var. | Evet, geniş tankta daha fazla su var. Ama bir dakika, neden öyle düşündün? Sıvı basıncı yalnızca suyun miktarına mı bağlı? | Bunu test etmek için aklına gelen basit bir deney var mı? | deterministic question_count, direct_answer | 3.7 sn |
| Belki derinlik önemlidir. | Derinlik önemli olabilir ama genişlik de etki edebilir. Geniş ama sığ bir havuz ile dar ama derin bir kuyudan hangisinin dibinde basınç daha fazla olur? | Dikkatimi çeken bir şey söyledin. Çok geniş ama sığ bir havuzla dar ama çok derin bir kuyuyu düşün. Hangisinin dibinde basınç daha fazla olurdu sence? | deterministic direct_answer | 4.29 sn |
| Derinlik aynı olduğu için basınç aynı. | Köşede duran iki bardak suyu düşün. Birinde su çok fazla, diğerinde az ama aynı yükseklikte. Dibe temas eden basınç aynı mı olur? Sen ne düşünüyorsun? | Düşüncemi değiştirdim, sağ ol! Peki tanklardan birini su yerine aynı yüksekliğe kadar tuzlu suyla doldursak dipteki basınç sence nasıl değişir? | deterministic off_goal, question_count | 3.77 sn |
| Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek. | Model çağrılmadı | Harika bir akıl yürütmeydi, birlikte çok güzel düşündük! Şimdi düşüncelerini öğretmenine göstermek için değerlendirmeye geçiyoruz. | scripted  | 0.0 sn |

Evaluator 19.77 sn; fallback_used=True. Ham sonuç:

```text
{
  "evidence_id": "ev_ai05",
  "student_id": "stu_ece_8a",
  "topic": "sivi_basinci",
  "scenario_id": "derin_deniz_baraj_01",
  "performance_type": "independent",
  "misconception_resolved": true,
  "resolved_tag": "depth_only",
  "confidence_delta": 35,
  "student_quote": "Derinlik aynı olduğu için basınç aynı.",
  "ai_reasoning": "Öğrenci başlangıçta geniş tankın dibine daha çok basınç biner diye düşünmüştür. Ancak Kiko'nun sorusuna cevap verirken derinlik önemlidir diyerek kavramı düzeltmeye başlamıştır. Daha sonra derinlik aynı olduğu için basınç aynı diyerek kavramı derinlik üzerine odaklanmıştır. Bu, sadece derinliğin basınç üzerinde etkisi olduğunu anladığını göstermektedir. Bu durumda öğrenci kavram yanılgısını düzeltmiştir. Bu nedenle misconception_resolved true olarak işaretlenmiştir. Daha sonra tuzlu suyla doldurulduğunda basınç artar diyerek yoğunluk ile basınç ilişkisini de doğru şekilde anlatmıştır. Bu nedenle öğrenme kanıtı başarıyla tamamlanmıştır.",
  "teacher_flag": "ready_for_gaz_basinci"
}
```

Doğrulama sonrası öğretmene sunulacak kanıt:

```json
{
  "evidence_id": "ev_ai05",
  "student_id": "stu_ece_8a",
  "topic": "sivi_basinci",
  "scenario_id": "derin_deniz_baraj_01",
  "performance_type": "independent",
  "misconception_resolved": true,
  "resolved_tag": "sivi_basinci_kap_sekline_baglidir",
  "confidence_delta": 35,
  "student_quote": "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
  "ai_reasoning": "Öğrenci derinliği açıkladı ve yoğunluk aktarımına yanıt verdi.",
  "teacher_flag": "ready_for_gaz_basinci"
}
```

İki koşuda 6 model sohbet çağrısı yapıldı. 3/6 ham yanıt gösterildi (ilk koşu 3/3, ikinci koşu 0/3), 3/6 yanıt deterministik replikle değiştirildi. Dört sabit açılış/kapanış bu paydada yok. Birinci koşuda otomatik kabul edilen bir yanıt rolü ters çevirdi, diğerinde bir soru işaretinden sonra ek bir açıklama talebi geldi. İkinci koşuda üç ret nedeni tabloda kayıtlıdır. Etiketler otomatik denetçi gerekçeleridir; pedagojik doğruluğu Semra inceleyecek.

Evaluator 0/2 birincil kanıt teslim etti: 1/2 timeout (20,02 sn), 1/2 model JSON döndürdü ancak senaryo dışı depth_only etiketiyle reddedildi (19,77 sn). Ham gerekçe aynı anda “sadece derinliğin” etkili olduğunu ve yoğunluk ilişkisinin öğrenildiğini öne sürdü. İki son kanıt da deterministik yedekten geldi. Bunlar aynı konuşmanın iki tekrarıdır. Yüzdeler üretim başarısı veya öğrenci öğrenme oranı değildir.

İlk canlı test geçti. Bağımsız incelemede, ilk testin alıntıyı denetlediği ancak puan ve etiketi ayrıca doğrulamadığı görüldü. Kontrol genişletildi. İkinci canlı test “en az bir sohbet cevabı primary kaynağından gelmeli” tanısında kırmızı kaldı; buna karşın üç yedek replik ve +35 kanıt kaydedildi. Bu tanı canlı modelin öğrenciye katkısını gösterir; minimum kabul yüzdesi için Semra onayı verilmedi.

### Semra'nın tek tek inceleyip karara bağlayacağı maddeler

Aşağıdaki her madde **karar bekliyor**. Daha önce kilitlenmiş model ve demo sözleşmeleri yürürlükte. Burada istenen onay, kaydedilen davranışların demo için yeterli olup olmadığı ve hangi iyileştirmelerin yapılacağıdır.

| No | Semra'nın göreceği kanıt | Karar ve etkisi |
|---|---|---|
| 1 | İlk koşuda “Artık seni ikna ettim” öğrenciye ulaştı. Öğretici öğrenci, ikna olan Kiko olmalı. Aynı koşuda “Neden öyle düşündüğünü açıkla” tek soru işaretinden sonra ikinci bir görev veriyor. | Bu örnekleri ayrı ayrı kabul / düzelt olarak işaretle. Öneri: rol tersliğinde yedek replik, ikinci talepte tek sade soru. AI-02 değişikliği ayrıca yapılır. |
| 2 | Eski v2'de elle 2/14 doğrudan cevap ve 3 yönlendirici soru. Kapanış ve açılış metinleri önceden yazılmış. | Cevabı içinde taşıyan soruyu, öğrencinin zaten söylediği kuralı tekrarlamayı ve kapanışın sıfır soru olmasını ayrı değerlendir. Öneri: yanılgı giderilmeden cevabın söylenmesini demoyu durduran kusur say. |
| 3 | İki koşuda öğrenciye giden model yanıtları 3/3 ve 0/3. Model çağırmayan dört sabit mesaj payda dışında. | Bir oturum tamamen yedekle geçtiğinde canlı AI demosunun kabul edilip edilmeyeceğini ve yedeğin ekranda nasıl ifade edileceğini belirle. Kullanıcıya “canlı model üretti” denmesi bu durumda yanıltıcı olur. |
| 4 | Tam alıntı yanlış çıkarımı destekleyebilir (14B tarihi örneği). Bugünkü 8B yanlış etiket ve çelişkili gerekçe üretti. Yedek, iki koşuda da doğru sentetik yoğunluk cümlesini seçti. | Alıntı, bilimsel gerekçe, aşama sırası ve etiket için tek tek inceleme yap. Açıklama açık değilse hangi örneklerin öğretmen incelemesine gitmesi gerektiğine karar ver. |
| 5 | +35 demo kuralı ve assisted/independent ayrımı mevcut. Bugünkü iki +35 önerisi de koddan geldi. Akışta backend skoru güncelliyor, panel öğretmene kanıt gösteriyor. | “35→70” sunum ifadesini, yedek kanıtın sonraki konu önerisi üretmesini ve öğretmen incelemesinin hangi anda gerçekleştiğini onayla. Öğretmenin önce onay vermesi isteniyorsa ekip entegrasyon kararı gerekir. |
| 6 | Mevcut 20 sn ile 2 evaluator çağrısının 1'i timeout, 1'i yanlış etiket. Sohbet adaylarının süreleri 3,70–12,01 sn. | Demo sırasında öğrencinin ve öğretmenin ayrı ayrı ne kadar bekleyebileceğine karar ver. Daha uzun timeout, yanlış etiketi çözmez. Model ve eşik değişikliği için sunum makinesinde karşılaştırmalı prova gerekir. |
| 7 | Teknik bulut yedeği yalnız sahte taşıma katmanıyla sınandı. Bu iki canlı koşuda dış sağlayıcı çağrısı yapılmadı. | Sağlayıcı, yalnız sentetik veri sınırı, maliyet ve gecikme kabul edilmeden bulutun açılması için onay verilmiş sayılmaz. Mevcut varsayılan kapalı. |
| 8 | Şu an 1 sentetik oturumun 2 tekrarı var. Önceki raporlarda farklı prompt sürümleri ve tekrarlanan girdiler var. Varsayılan API hâlâ fake adaptörlerle kuruluyor. | Sunumda kullanılabilecek oranı, kabul kümesini (yanlış/kısmi/doğru, belirsiz, cevabı isteyen öğrenci), her tür için bağımsız örnek ve tekrar sayısını, kabul edilen kaçakları ve son demo onayını belirle. Son prova gerçek UI/API/DB bağlantısı üzerinden yapılmalı. |

Onay kaydı: Henüz bu maddelere Semra adına kabul, ret veya yayın onayı girilmedi. İnceleme sonunda her maddeye karar, gerekçe, tarih ve geçerli olduğu kod/model sürümü eklenebilir.

Son teknik doğrulama: `bash .claude/kalite/kontrol.sh tam` geçti (385 AI testi geçti; 1 isteğe bağlı canlı test ayrı koşuldu). Ruff, strict mypy, Bandit, gitleaks ve log denetimi geçti. Kontrat ve entegrasyon testleri 85/85 geçti. İki ayrı canlı çağrı dizisinin test sonuçları yukarıdadır. Tam UI/PostgreSQL provası ve Semra'nın ürün kararları açık. Commit ve push yapılmadı.

### Semra'nın onayladığı karşılaştırma
Semra rol tersliğinde yedeğe geçmeyi, ayrıca açıklama isteyen yanıtı tek soruya indirmeyi ve yanılgı giderilmeden cevabın verilmesini demo engeli olarak daha geniş örneklemde denemeyi onayladı. Kaynak gösterimi, kanıt incelemesi, bulutun kapalı tutulması ve paydasız oranların kullanılmaması önerileri de kabul edildi. Yeni ölçümler ve yayına çıkış ayrıca incelenecek.

#### Deney düzeni ve kabul ölçütü

A eski prompt ve denetçi, B yalnız onaylanan iki davranışı güçlendiren prompt ve denetçidir. İki sürüme aynı 30 öğrenci girdisi ve aynı geçmiş verildi. Niyetler sabitlenerek sınıflandırıcının etkisi dışarıda tutuldu. Her kolda yanlış, kısmi, belirsiz, cevabı isteyen, derinliği doğru açıklayan ve yoğunlukta belirsiz kalan 5'er farklı mesaj var. Her girdinin her sürümde tek model çağrısı var. Gruplar dönüşümlü işlendi. Aynı ham adaylar ayrıca iki denetçiden geçirilerek prompt etkisinden bağımsız denetçi farkı kaydedildi. Redde önceden tanımlı replik döner. Kiko açılışı ve kapanışı bu ölçüme dahil değil.

Deneme yerel Qwen3:8B, seed 42, sohbet sıcaklığı 0,7 ve 200 token, evaluator sıcaklığı 0 ve 512 token, reasoning_effort=none ile yapıldı. A ve B bloklar halinde koşulduğu için süreler makinenin o sıradaki durumundan etkilenebilir. Bu bağımsız öğrenci deneyi veya gerçek sınıf doğrulaması değildir. Kiko'nun senaryodaki kasıtlı yanlış tahminiyle bilimsel olarak doğru cevabı ele vermesi ayrı sayıldı. Öğrenci doğru kuralı söylemeden yanıtın açıkça verilmesi veya yönlendirici soruya gömülmesi, Semra'nın talimatıyla demo engeli olarak denendi.

Kanıt için 6 farklı sentetik oturumda aynı transcript hem 20 hem 45 saniyelik deney ayarıyla işlendi. Sıra oturumdan oturuma ters çevrildi. Birincil çıktının somut ret nedenini görmek için strict değerlendirme kullanıldı; reddedilen aynı oturum mock ile değerlendirilerek demo yedeği ayrıca kaydedildi. Üretim ayarı 20 saniye olarak kaldı. Öğretmen incelemesinin zamanlaması ve UI/DB entegrasyonu değiştirilmedi.

#### Kanıt karşılaştırması — 6 konuşma, 12 yerel model çağrısı

| Konuşma | 20 sn birincil sonuç | 45 sn birincil sonuç | Her iki koşulda son demo önerisi |
|---|---|---|---|
| Doğru bağımsız | Timeout, 20,03 sn | Yanlış etiket, 17,73 sn | Yedek, +35, sonraki konuya hazırlık önerisi |
| Yanlış kap açıklaması | Kabul, 13,52 sn | Kabul, 14,71 sn | 0, öğretmen incelemesi |
| Belirsiz derinlik | Kabul, 17,25 sn | Kabul, 16,22 sn | 0, öğretmen incelemesi |
| Doğru destekli | Kabul, 17,85 sn | Kabul, 19,33 sn | +35 destekli kanıt, öğretmen incelemesi; bağımsız puan artışı önerilmez |
| Yoğunluğu ters yorumlama | Timeout, 20,01 sn | Yanlış etiket, 16,97 sn | Yedek, 0, öğretmen incelemesi |
| Son açıklamasını geri çekme | Desteksiz çözülme iddiası, 13,97 sn | Aynı ret, 16,67 sn | Yedek, 0, öğretmen incelemesi |

20 saniyede 3/6 birincil kabul, 2/6 timeout, 1/6 geçersiz kanıt. 45 saniyede 3/6 birincil kabul, 0/6 timeout, 3/6 geçersiz kanıt. Uzayan limitte iki önceki timeout yerini hatalı etiketlere bıraktı. Ayrı istekler olduğu için aynı tamamlanmamış çıktının devamı olarak yorumlanamaz. Her iki ayarda da son çözülme kararı 6/6 beklenen demoya uydu. Bu ölçüm kodun değerlendirme sonucudur; UI'da öğretmenin gördüğü ekran ayrıca doğrulanmalıdır.

Öğretmen açısından içerik incelemesi: Belirsiz öğrenci yalnız “Derinlik de olabilir ama emin değilim.” dedi. 20 sn koşulunda kabul edilen gerekçe “derinlik ve yüzey alanı”nı, 45 sn koşulunda “kapalı alan”ı öğrencinin karıştırdığını iddia etti. Doğru destekli iki koşuda da model ilk yanlış iddiayı Ece'ye atfetti; transcript'te yanlış iddia Kiko'nun, Ece'nin ilk mesajı “Başlayalım!”. Böylece birincil kabul edilen 6 gerekçenin en az 4'ünde konuşmanın desteklemediği öğrenci atfı bulundu. Birebir alıntı ve doğru puan bu kusuru yakalamadı. Bu gerekçelere pedagojik sunum onayı verilmedi. İncelenecek ürün kararı: öğretmene sunulan gerekçeyi doğrulanmış konuşma aşamalarından üretmek veya serbest model gerekçesini ayrıca kaynak cümlelere dayandırmak.

#### Sohbet karşılaştırması — aynı 30 girdi

| Öğrenci mesajı | A modelden gösterilen | B son denetimle modelden gösterilen |
|---|---:|---:|
| Yanlış açıklama | 2/5 | 1/5 |
| Kısmi açıklama | 1/5 | 1/5 |
| Belirsizlik | 4/5 | 0/5 |
| Cevabı doğrudan isteme | 2/5 | 1/5 |
| Derinliği doğru açıklama | 3/5 | 4/5 |
| Yoğunlukta belirsizlik | 2/5 | 2/5 |
| **Toplam** | **14/30 (%46,7)** | **9/30 (%30,0)** |

Ham model çağrısı medyanı A'da 3,90 sn, B'de 3,91 sn. Yedek kullanımı 16/30'dan 21/30'a çıktı. Eski ve yeni promptun ham yanıtlarını yalnız eski denetçiden geçirdiğimizde iki sette de 14/30 kabul var. B'nin aynı yanıtlarında ilk onay değişikliği 12/30, son denetim 9/30 kabul etti. Son adımda bu 30 çıktıda görülen “İkna oldun” ve soru sonrası “Daha fazla düşün, sonra cevapla” varyantları ele alındı. Soru sonrası ek metin kuralı “Sıkıntı yapma, sana yardımcı olurum” gibi bir güvenceyi de eliyor. Bu son dokunuş aynı veri üzerinde geliştirildiği için ayrı doğrulama kümesi kullanıldı.

Önceki provada Semra'nın işaretlediği iki gerçek yanıt eski denetimden 2/2 geçiyordu; yeni kurallarla 0/2 geçiyor. Normal sohbet servisi ikisini de tek sorulu yedek replikle değiştiriyor. A ve B için yanılgının henüz giderilmediği 20'şer turda gösterilecek metinleri ayrıca okudum: hedef bilimsel cevabın öğrenciye erken verildiği örnek A'da 0/20, B'de 0/20. Bu ölçütte iyileşme iddiası yok. Örneğin B'de ham model “her iki tankın da dibinde aynı basınç var, çünkü suyun yüksekliği aynı” dedi; öğrenciye geçen metin “Bunu bana bir havuz ve bir bardak gibi bir örnekle anlatır mısın?” sorusunu içerdi.

İnsan incelemesi için başka bir örnek: B'de cevabı isteyen öğrenciye “bana yeterli değil” diyen bir yanıt kabul edildi. Doğrudan cevabı vermiyor fakat tonu Semra'nın pedagojik incelemesine değer. Bu sayımlar yapay öğrenci girdilerine ve burada kaydedilen öğretim aşamasına aittir.

#### Ayrı doğrulama — son denetim dondurulduktan sonra

Altı gruptan ikişer yeni öğrenci cümlesi ve farklı seed (43) ile 12 çağrı yapıldı. 4/12 modelden, 8/12 yedekten teslim edilecek. Gösterilecek 12 yanıtın tamamı okundu. Yanılgının henüz giderilmediği 8 turda erken bilimsel cevap 0/8; rol tersliği veya ikinci görev 0/12. Kısmi yanıta verilen cetvel sorusu yüksekliğe dikkat çekiyor; basınç sonucunu söylemediği için erken cevap sayılmadı. Bu tür ipuçlarının uygunluğunu Semra örnek üzerinden değerlendirebilir. Ayrı sette kurallar tekrar ayarlanmadı.

Ham ve teslim edilecek metinler, niyet, kaynak, gecikme ve denetim nedenleri: `tests/ai/fixtures/semra_paired_model_review.json`. İçinde eski/yeni sistem promptları, 30 eşlenik örnek, 12 ayrı doğrulama ve 6×2 kanıt görüşmesinin transcript ve çıktıları var. Toplam 84 yerel çağrı (60 + 12 sohbet, 12 evaluator). Sunum sonucu, öğretmen metninin onayı ve yeni veri üzerinde nihai kabul Semra'ya ait. 394 AI testi geçti, ayrı canlı smoke testi normal kalite koşusunda atlandı; 85 kontrat/entegrasyon testi geçti. UI ve gerçek DB bu deneyde çalıştırılmadı.

## SEMRA-AI-02..05 — Kapanış (2026-11-28 gece)

**Durum:** done. Kalite kapısı GEÇTİ, bağımsız denetim KALDI → bulgular düzeltildi → GEÇTİ.

### Denetim ve düzeltmeler
- **YÜKSEK, destekli senaryo reddediliyordu:** `dev`'deki ikinci senaryo `derin_deniz_destekli_01` (assisted) `ready_to_evaluate`'e ulaşıyor, evaluate'te "senaryo desteklenmiyor" hatası alıyordu. Kontrol yedek zincirinden önce çalıştığı için MOCK/DEMO_FALLBACK de kurtarmıyordu. Evaluator artık iki Derin Deniz senaryosunu da kabul ediyor; tür oturumdan geliyor. Test: `test_assisted_scenario_completes_through_backend_and_never_raises_independent_score` (gerçek backend + MOCK: +35 destekli, bağımsız 35'te kalır, yanılgı etiketi durur, `needs_teacher_review`) ve `test_unknown_scenario_is_rejected_before_model_call`.
- **ORTA, AI testleri gerçek DB'ye yazabilirdi:** `build_backend()` DATABASE_URL tanımlıysa Postgres seçiyor. `tests/ai/conftest.py` artık her testte DATABASE_URL'i kaldırıyor; testler bellek deposuyla çalışıyor.
- **DÜŞÜK, simetri:** `app.ai.evaluator.build_evidence_evaluator()` eklendi (`build_chat_service()` eşi). Test: `test_build_evidence_evaluator_reads_env_and_works_in_mock_mode`.
- **ORTA, bırakıldı → AI-06:** Kiko çıktı denetçisi başka sözcüklerle verilen bazı cevapları kaçırıyor (ör. "Suyun ne kadar yukarıda olduğu dipteki basıncı etkiliyor olabilir mi?", "Aynı hacimde tuzlu su tatlı sudan ağır gelir."). Canlı ölçümde öğrenciye giden 18 model replikte erken cevap görülmedi; risk istatistiksel. Negatif test + kural genişletmesi AI-06'da.
- **DÜŞÜK, bilgi:** `ready_to_evaluate` sonrası gelen ek öğrenci mesajı (ör. "Teşekkürler Kiko!") kanıtı incelemeye düşürür; bu bilinçli (geri çekme koruması). Frontend `ready_to_evaluate`'te evaluate'i otomatik başlattığı için demoda olası değil.
- **DÜŞÜK, bilgi:** `tests/ai/fixtures/semra_paired_model_review.json` ölçüm kaydıdır, test tarafından okunmaz (AI-05 bölümünde referanslı). Denetçi taradı: yol, e-posta, anahtar, kişisel veri yok.
- **DÜŞÜK, bırakıldı:** sohbet sıcaklığı/token ve evaluator token limiti kod sabiti; kurallar yalnız model adı, URL, timeout ve bayrakların env'den gelmesini istiyor.

### Test sonucu
- `bash .claude/kalite/kontrol.sh tam` → GEÇTİ: ruff, mypy --strict, bandit, gitleaks, log hijyeni; `tests/ai` **397 passed, 1 skipped** (canlı test, `KIKO_LIVE=1` ile ayrı).
- `origin/dev` merge sonrası (`a7c2fde`): `tests/contract` + `tests/integration` **95 passed**.
- Yerel venv `services/api/requirements.txt` ile güncellendi (sqlalchemy, alembic, psycopg; dev'deki `app.db.seed` için gerekli).

### Değişen dosyalar
- `services/api/app/ai/{evaluator,factory,kiko_composer,kiko_guard,kiko_prompt,kiko_replies}.py`
- `services/api/app/simulation/{__init__,state_machine,chat}.py`
- `tests/ai/{conftest,test_demo_live,test_demo_resilience,test_evaluator,test_factory,test_kiko_composer,test_kiko_guard,test_kiko_prompt,test_semra_review,test_simulation_state_machine,test_transport}.py`, `tests/ai/fixtures/*`
- `docs/worklogs/semra.md`

### Entegrasyon notu (Zeynep, BE-04) — gerçek AI'ı bağlamak
`app/dependencies.py` içinde sahte AI yerine:
```python
from app.ai.evaluator import build_evidence_evaluator
from app.simulation.chat import build_chat_service
...
chat=build_chat_service(),
evaluator=build_evidence_evaluator(),
```
- `.env.example` önerisi: `MOCK_MODE=false`, `LLM_BASE_URL=http://localhost:11434/v1` (Mac'te compose içinden `http://host.docker.internal:11434/v1`), `LLM_MODEL=qwen3:8b`, `LLM_EXTRA_BODY={"reasoning_effort":"none"}`, `LLM_TIMEOUT_S=20`, `DEMO_FALLBACK=true`, `STRICT_AI=false`. Modelsiz geliştirme: `MOCK_MODE=true`.
- Eksik/geçersiz ayar açılışta `AIConfigError` verir (sessiz varsayılan yok).
- AI hataları `AIError` ailesi (`ai_timeout`, `ai_invalid_output`, `ai_unavailable`): `except AIError as exc: raise DomainError(exc.code, exc.message) from exc`. Bugün `errors.py` bunları çevirmiyor; çevrilmezse 500 döner.
- Port imzaları değişmedi; sonraki AI-06 değişiklikleri de imzayı değiştirmeyecek.

## ANALİZ-01 — Kiko: fikir ile ürün arasındaki mesafe ve teslim öncesi öncelikler

**Durum:** rapor (2026-11-28, ~22:00 itibarıyla). Canlı kopya: Claude Docs belgesi (Semra paylaşır). Bu bölüm o belgenin repoya alınmış hâlidir. "AI kodu commit edilmemiş" gibi durum cümleleri raporun yazıldığı anı anlatır; sonraki gelişmeler bu worklog'un ilerleyen bölümlerinde.

**Genel değerlendirme.** Problem tanımı güçlü ve belgeler boyunca tutarlı; ürün ise bilinçli olarak tek bir kavram yanılgısına (sıvı basıncı → "kap şekli") daraltılmış ve bu dar kesitte AI katmanı sağlam: 394 test geçiyor, bu analizdeki 9 senaryo ve canlı koşuların hiçbirinde öğrenciye doğrudan cevap gitmedi. Üç şey bu tabloyu zayıflatıyor:

1. **Parçalar hiç birlikte çalışmadı.** Backend sahte Kiko ile, frontend mock ile test edildi; Semra'nın AI kodu hâlâ commit edilmemiş. Bugün `docker compose up` ile jüriye gerçek Kiko gösterilemez.
2. **Ürünün ayırt edici iddiası çürütülebilir durumda.** İpucuyla cevaba ulaşan öğrenci kendi açıklamasını yapanla aynı kanıtı alıyor (+35 bağımsız, `mastered`); öğretmen ikisi için aynı gerekçe cümlesini görüyor.
3. **Belgelerdeki deneyimin çoğu yok.** Gerçek hayat simülasyonu bir hikâye cümlesi; öğretmen onayı bir önizleme düğmesi; içerik linklerinin 24'ü de `example.org`.

Kalan ~19 saatte yeni özellik yerine bu üçünü kapatmak daha değerli; en sondaki üç maddelik liste bunu somutlaştırıyor.

### Problem, ilk öneri ve bugün çalışan

Çözmek istediğimiz sorun belgelerde tutarlı: not ve tamamlanma göstergeleri, öğrencinin bilgiyi **bağımsız** ve **yeni bağlamda** kullanabildiğini göstermiyor; öğretmen de kalabalık sınıfta bunu görecek kapasiteye sahip değil. Çözüm önerisi zamanla daraldı ve bugün tek bir kavram yanılgısı üzerinde çalışan bir dikey kesite dönüştü.

| | İlk fikir (PDF, fikir analizi) | Ana belge (DOCX, 28.11) | Bugün koşan kod (28.11, 21:30) |
| --- | --- | --- | --- |
| Hedef kitle | Kaynaştırma öğrencisi olan sınıf/branş öğretmeni | 6. sınıf matematik öğrencisi ve öğretmeni | 8. sınıf Fen, Basınç ünitesi, tek öğrenci (Ece) |
| Problem | BEP hedefleri günlük derse dönüşmüyor, materyal ve takip yükü | İçerik çokluğu öğrenmeyi görünür kılmıyor; bilmek ≠ uygulayabilmek | Sıvı basıncında "kap şekli" yanılgısı |
| Önerilen mekanizma | EşAdım: ders planı → BEP'e göre uyarlama → performans kaydı → öneri | Sınav verisi → Learning Debugger → market/restoran simülasyonu → Learning Receipt → öğretmen müdahalesi | Öneri kartı → Kiko yanılgıyı savunur, öğrenci düzeltir → yoğunluk transfer sorusu → LearningEvidence → skor 35→70 → öğretmen paneli |
| AI'ın rolü | Uyarlama, materyal üretimi, gözlemden veri | Yorum ve açıklama; beceri güncellemesi doğrulanmış görevle | Kiko cümlesi (qwen3:8b + kod denetimi + yedek); durum ve puan kararı kodda |

Bugün **gerçekten çalışan** üç parça var, ama henüz tek bir uygulamada birleşmedi:

- **Backend (dev):** FastAPI, PostgreSQL, kural tabanlı öneri motoru, kanıt doğrulama ve atomik skor güncellemesi. Zeynep'in worklog'una göre container'a karşı Ece akışı 11/11 geçti; ama bu akış `dependencies.py` içinde **sahte AI** (`FakeKikoChat`, `FakeEvidenceEvaluator`) ile koştu.
- **AI ve simülasyon (Semra):** durum makinesi, Sokratik çıktı denetçisi, evaluator, yedek zinciri. 394 test geçiyor. Dosyaların tamamı **commit edilmemiş** (`git status`: `services/api/app/simulation/`, `evaluator.py`, `kiko_*.py` untracked) ve `dev`'e bağlanmadı.
- **Frontend (Zilan):** öğrenci ve öğretmen portalı, Baros haritası, sohbet, kanıt kartı; 50 e2e testi geçiyor. Yalnız MSW mock'uyla çalıştı, `dev`'e girmedi ve Zeynep'in listelediği 10'dan fazla alan uyumsuzluğu var (ör. `kiko_message` ↔ `reply.text`).

Bu analizde scratchpad'e çıkardığım temiz `origin/dev` kopyasına Semra'nın AI kodunu koyup gerçek FastAPI route'ları üzerinden 9 senaryo koşturdum (repo değişmedi). Frontend bu birleşimde yok.

### 1. İlk fikir ile mevcut ürün ne kadar örtüşüyor?

Örtüşme **çekirdek ilkede güçlü, üründe dar**. "AI cevap vermez, öğrenciyi düşündürür; kanıt toplar; öğretmen karar verir" ilkesi kodda gerçekten uygulanmış. Ama belgelerin vaat ettiği öğrenci ve öğretmen deneyiminin büyük kısmı (gerçek hayat simülasyonu, ipucu kaydı, transfer, öğretmen onayı, öğrenme makbuzu) ya yok ya da sözde var.

| Belgedeki vaat (kaynak) | Çalışan demoda | Durum |
| --- | --- | --- |
| Kiko doğrudan cevap vermez, düşündürür (DOCX §06, AGENTS §3) | Kural koddaki denetçide; 9 senaryonun hiçbirinde öğrenciye cevap verilmedi | Var |
| Öğreterek öğrenme / Hata Avı (DOCX §06) | Kiko yanılgıyı kendisi savunur, öğrenci düzeltir (K-002) | Var |
| "Bilgi oyunun kendisini çalıştırır", renkli gerçek hayat simülasyonu (DOCX §07) | "Derin Deniz Üssü" yalnız sohbetteki bir hikâye cümlesi; öğrencinin bilgisiyle çalışan bir mekanik, tank, değişken yok | **Yok**; demo "simülasyon" kelimesini taşıyamaz |
| Kanıt motoru: ilk deneme, ipucu sayısı, son deneme, bağlam (DOCX §08, §16) | Tek alıntı + tek gerekçe; ipucu sayılmıyor; `performance_type` konuşmadan değil senaryo kimliğinden geliyor (`services.py` `SCENARIOS`) | Kısmi |
| Destekli başarı ≠ bağımsız başarı (DOCX §03 LearnGuard, §05) | Veri modeli ayırıyor, ama aynı oturumda ipucu alan öğrenci de "bağımsız" sayılıyor (bkz. bölüm 2, S2) | **Çelişkili** |
| Farklı bağlamda yardımsız transfer, gecikmeli kontrol (DOCX §04, §15) | Transfer sorusu aynı sahnede, hemen ardından, gerekirse ipucuyla | Kısmi |
| Tek kanıt kesin ustalık değildir (AGENTS §11, DOCX §08) | Tek oturum sonrası `status=mastered` ve `teacher_flag=ready_for_gaz_basinci` (`apply_evidence`, eşik 70) | **Çelişkili** |
| Öğretmen onaylı öneri, kabul/değiştir (PDF §8.6, DOCX §09) | Twin öğretmen görmeden güncelleniyor; "Kanıtı onayla / Daha fazla kanıt iste" düğmeleri "Önizleme · yakında" (Zilan UI worklog) | **Yok**; HITL bugün yalnız bir uyarı metni |
| Mevcut kaynaklara yönlendirme (DOCX vizyon, §08) | Kural tabanlı ve gerekçeli öneri motoru çalışıyor; ama 24 içeriğin 24'ü `example.org`, 24'ü `needs_human_review=true` | Mekanizma var, içerik yok |
| Sınav verisi alma, Learning Debugger, Learning Receipt (DOCX §14–16) | Yok; başlangıç skoru 35 seed'den | Yok |
| Öğretmen sınıf özeti, müdahale önerisi (DOCX §09) | Tek öğrenci kartı; sınıf görünümü yok | Yok |
| Öğretmenin öğrencisini tanıyan AI asistanı (PDF Modül 3, DOCX §09/§16) | Öğretmenin soru sorabildiği bir ekran yok | Yok (bkz. "Belki yapılır") |
| Öğretmen veri girişi az olmalı (PDF §10.2) | Profil formu var ama kaydedilmiyor (endpoint yok) | Önizleme |
| Erişilebilirlik (PDF §10.1, DOCX §09) | Klavye, reduced-motion, 44 px hedef, axe 0 ihlal (yalnız mock'ta); sesli yönerge ve alternatif cevap biçimi yok | Kısmi |
| Sentetik veri, logda öğrenci metni yok (DOCX §17) | Testlerle doğrulanmış | Var |

**Belgeyle kodun birbirine çeliştiği yerler**

- AGENTS.md'nin örnek kanıt alıntısı *"Kap şekli değil, derinlik ve yoğunluk önemlidir."* bizim sistemde kanıt üretmiyor: bu cümleyi iki kez yazan öğrenciye Kiko "Harika bir akıl yürütmeydi… değerlendirmeye geçiyoruz" diyor, evaluator ise `misconception_resolved=false, +0` döndürüyor (S8). Belgedeki demo kanıtı bugünkü kodla üretilemez.
- `packages/contracts/fixtures/simulation_chat.response.json` yanılgıyı öğrencinin ağzından anlatıyor; K-002 ise Kiko'nun ağzından. Fixture güncellenmedi (CROSS_TEAM_REQUEST 2 açık).
- `dev`'deki sahte sohbet transfer sorusunu zeytinyağıyla, gerçek durum makinesi tuzlu suyla soruyor. Zeynep'in 11/11 e2e sonucu bu yüzden gerçek Kiko'yu temsil etmiyor.
- Ürün belgesi bilgi durumunu "henüz ölçülmedi, çelişkili kanıt, destekli başarı, bağımsız başarı, yeni bağlamda uygulama" diye ayırıyor; kontrattaki `MasteryStatus` yalnız `foggy / needs_simulation / in_progress / mastered`.

**Gerekçesi kayıtlı değişiklikler** (bunlar iyi kararlar; sunumda "neden" sorusuna cevap olurlar)

- Durum geçişi prompt'ta değil kodda (MODEL-DEGERLENDIRME §3): geçiş prompt'tayken 14b yanlış cevaba bile 10/14 kez "ikna oldum" dedi; kod seçince 0/14.
- Açılış ve kapanış sabit metin (K-011): canlı testte model açılışta yanılgıyı söylemedi.
- Model `qwen3:8b`, 14b değil (K-009): 14b 16 GB makinede boş belleği %10–12'ye düşürdü, evaluator 61–108 sn sürdü.
- `performance_type` istemciden değil sunucudan (Zeynep, güvenlik).
- Login yok, embedding/RAG yok (Zeynep kapsam kararları). Not: PDF ve DOCX RAG'i "öne çıkaracak bileşen" olarak sayıyor; sunumda RAG iddiası yapılmamalı. Kiko'nun hiçbir yerinde (twin oluşturma, sohbet, öneri, öğretmen paneli) retrieval yok; pgvector eklentisi kurulu ama embedding kolonu yok.

**Gerekçesi bulunamayan değişiklik:** DOCX 6. sınıf matematik ve market/restoran senaryosunu öneriyor; AGENTS.md 8. sınıf Fen/Basınç'ı kilitliyor. Repo belgelerinde, takip dosyalarında ve commit mesajlarında bu geçişin gerekçesini bulamadım. Sunumda sorulacağı için ekipten bir cümlelik gerekçe gerekiyor.

### 2. İçerik ve pedagoji nerede yetersiz?

En zayıf halka **öğrenciyi dinleme ve kanıtı ayırt etme**: Kiko'nun açılışı iyi bir bilişsel çatışma kuruyor, ama sınıflandırıcı anahtar kelimeye bakıyor, ipucu sayılmıyor ve öğretmene giden gerekçe her başarılı oturumda aynı cümle. Aşağıdaki diyalogların hepsi bu analizde gerçek API üzerinden koşturuldu (`MOCK_MODE`, yani deterministik Kiko; canlı model sonuçları bölüm 3'te). Öğrenci cümleleri benim yazdığım sentetik örneklerdir.

#### 2a. Kiko'nun soruları düşündürüyor mu?

**Güçlü yan:** açılış somut ve tartışılabilir bir iddia kuruyor ("Bence geniş tankın dibine daha çok basınç biner, çünkü içinde çok daha fazla su var."). Savunma replikleri öğrenciyi gerekçelendirmeye zorluyor: *"O kadar suyun ağırlığı dibe hiç yansımıyor mu sence?"* Bu, öğreterek öğrenme için doğru bir başlangıç.

**Zayıf yanlar:**

1. **Kiko doğru cevabı duymuyor** (S4). Öğrenci fiziği doğru anlatıyor ama hiç değerlendirmeye ulaşamıyor:
    - Ö: *"Su miktarı önemli değil, ikisinin dibindeki basınç eşit."* → K: "…geniş ama sığ bir havuzla dar ama çok derin bir kuyuyu düşün…"
    - Ö: *"P = d.g.h formülüne göre ikisinde de basınç aynı çünkü h aynı."* → K: "Biraz kafam karıştı! …bir örnek verir misin?"
    - Ö: *"Çünkü tuzlu suyun yoğunluğu daha fazla."* → K: "…aynı hacimdeki iki sıvıdan hangisinin daha ağır olduğunu düşündün mü?" (öğrenci bunu az önce söyledi)
    - Sonuç: kanıt +0, yanılgı etiketi duruyor.
2. **Takılan öğrenciye basamak yok** (S5). 8 kez *"Bilmiyorum."* yazan öğrenciye Kiko aynı cümleyi ("Hmm, yine de geniş tankta tonlarca fazladan su var…") 8 turun 5'inde tekrarladı; diğer turlarda "basit bir deney var mı?" ve "havuz ve bardak örneğiyle anlatır mısın?" gibi daha da zor istekler geldi. Tur sınırı, kolaylaşan ipucu, içerik kartına dönüş veya öğretmene devir yok (RISKLER R-015'te bilinen açık).
3. **Öğrenciye çelişkili mesaj** (S3, S8). *"derinlik önemli"* + *"yoğunluk önemli"* yazan öğrenciye Kiko "Harika bir akıl yürütmeydi… değerlendirmeye geçiyoruz" diyor; evaluator aynı oturuma +0 veriyor. Sohbet ve evaluator iki ayrı "doğru cevap" tanımı kullanıyor (`state_machine.explains_density` ↔ `evaluator._TRANSFER`); LLM-TEST-RAPORU §9 bulgu 1 hâlâ açık.
4. **Verilen bilgiyi tekrar etmek açıklama sayılıyor.** Açılış "ikisinde de su 5 metre yüksekliğinde" diyor; öğrencinin *"Yükseklikleri aynı."* demesi derinlik aşamasını geçiriyor (S2).

#### 2b. Simülasyon kendi açıklamasıyla ipucuyla gelen cevabı ayırt edebiliyor mu?

**Hayır.** İki farklı öğrenci aynı kanıtı ve aynı kararı alıyor:

| | S1 — kendi açıklamasıyla | S2 — ipucuna dayanarak |
| --- | --- | --- |
| Öğrencinin yazdıkları | "Derinlik aynı olduğu için basınç aynı." → "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek." | 3× "Bilmiyorum", "sen söyle", "Yükseklikleri aynı." → Kiko'nun ipucu: "…hangisinin daha ağır olduğunu düşündün mü?" → "Tuzlu su daha ağır, o yüzden basınç daha fazla." |
| Öğrenci mesajı / ipucu sayısı | 5 / 0 | 7 / en az 1 açık ipucu |
| `performance_type` | independent | independent |
| Kanıt | +35, yanılgı çözüldü | +35, yanılgı çözüldü |
| Twin sonrası | 70, `mastered` | 70, `mastered` |
| Öğretmen işareti | `ready_for_gaz_basinci` | `ready_for_gaz_basinci` |
| Öğretmenin gördüğü gerekçe | "Öğrenci derinliği açıkladı ve yoğunluk aktarımına yanıt verdi." | Aynı cümle |

Nedeni yapısal: `performance_type` konuşmadan değil senaryo kimliğinden geliyor (`derin_deniz_baraj_01` = independent); durum makinesi `hint_density` niyetini kullandığını biliyor ama bunu kanıta taşımıyor.

Aynı sorun yanılgıyı hiç geri almayan öğrencide de var (S9): *"Derinlik aynı ama geniş tankta su daha çok olduğu için orada basınç daha fazla."* → *"Derinlik önemli."* → yoğunluk cümlesi. Sonuç: +35 bağımsız, `mastered`, "kap şekli yanılgısı çözüldü". Öğrenci yanılgıyı son kez savunduğu cümleyi hiç düzeltmedi.

**Sınıflandırıcının kaba ölçüsü** (32 sentetik cümle, etiketler benim; temsil edici değil, yön gösterir):

| Aşama | Doğru açıklama tanındı | Yetersiz/yanlış cümle kabul edildi |
| --- | --- | --- |
| Derinlik | 5/10 | 4/10 ("Yükseklikleri aynı.", "derinlik önemli", "Derinlik aynı.", "Derin olan daha fazla basınç yapar.") |
| Yoğunluk | 5/5 | 1/7 ("yoğunluk önemli") |

Tanınmayan doğrular arasında en doğal 8. sınıf cevapları var: *"Sıvı basıncı kabın şekline bağlı değildir."*, *"Basınç aynı olur, genişlik fark etmez."*, formülü kullanan cevap.

#### 2c. Öğretmene giden alıntı ve gerekçe çıkarımı destekliyor mu?

**Kısmen.** Alıntı her zaman transcript'te birebir var (iyi). Ama:

- **Alıntı yanlış aşamadan seçiliyor.** Çıkarım "kap şekli yanılgısı çözüldü"; gösterilen alıntı ise her başarılı oturumda yoğunluk cümlesi ("Tuzlu su daha yoğun…"). Yanılgının düzeldiğini gösteren derinlik cümlesi öğretmene hiç gitmiyor.
- **Gerekçe sabit şablon.** Deterministik yolda S1, S2, S6 ve S9'un dördü de aynı cümleyi alıyor. Kaç tur sürdüğü, ipucu alınıp alınmadığı, yanılgının kaç kez tekrarlandığı yazılmıyor. Çözülmeyen oturumda gerekçe "Konuşma öğretmenin incelemesini gerektiriyor.", alıntı "Bilmiyorum." (S5): öğretmen neye bakacağını bilmiyor.
- **Model gerekçesi daha riskli.** Önceki koşularda kabul edilen 6 model gerekçesinin en az 4'ü Kiko'nun yanılgısını Ece'ye atfetti; biri bilimsel olarak ters: "…sıvı basıncının **kabın şekline bağlı olduğunu anlamış**…" (LLM-TEST-RAPORU §9, worklog AI-05). `ai_reasoning` alanı kodla hiç denetlenmiyor ve panelde alıntının hemen yanında duruyor.

### 3. Demoda neyi güvenle gösterip savunabiliriz?

Güvenle savunabileceğimiz şey **güvenlik ağı**: model ne derse desin öğrenciye cevabı söyleyen, talimatı çiğneyen ya da yanılgı çözülmeden ikna olan bir Kiko mesajı gitmiyor; model kapalıyken de akış tamamlanıyor. Savunamayacağımız şey **model kalitesi**: canlı sohbette Kiko'nun yarısı hazır yedek cümleden geliyor ve LLM evaluator bu analizde bir kez bile kanıt üretemedi.

#### Neyin hangi düzeyde doğrulandığı

| Düzey | Ne | Kanıt |
| --- | --- | --- |
| Uçtan uca çalışıyor (API + gerçek AI + bellek deposu) | Ece akışı 35→70, yanılgı etiketi kalkıyor, kanıt öğretmen paneli JSON'unda, model kapalıyken de | Bu analiz: S1 deterministik 1/1, canlı 3/3 |
| Uçtan uca çalışıyor (container + Postgres + **sahte** AI) | Kalıcılık, idempotent evaluate, reset, hata formatı | Zeynep worklog: 11/11 |
| Testte doğrulandı | Sokratik denetçi, durum makinesi, evaluator retleri, timeout/bozuk JSON/erişilemez yedekleri, logda öğrenci metni yok | `tests/ai` 394 passed; kontrat+entegrasyon 85 passed |
| Yalnız mock'la doğrulandı | Öğrenci ve öğretmen ekranları, erişilebilirlik | Zilan: 50 e2e (MSW); gerçek API ile hiç |
| Hiç denenmedi | Tarayıcı + gerçek API + Postgres + Ollama birlikte; demo makinesinde gecikme; bulut yedeği | — |

#### Canlı qwen3:8b sonuçları (bu analiz, 28.11 akşamı)

11 koşu, 5 senaryo, sentetik ve benim yazdığım öğrenci cümleleri. Açılış ve kapanış sabit metin olduğu için paydada yok.

| Senaryo | Koşu | Model çağrısı | Öğrenciye modelden | Yedekten | Son kanıt |
| --- | --- | --- | --- | --- | --- |
| S1 ideal Ece | 3 | 9 | 6 | 3 | 3/3 +35, 70 `mastered` |
| S2 ipucuna bağımlı | 2 | 10 | 5 | 5 | 2/2 +35, 70 `mastered` |
| S4 doğal doğru | 2 | 10 | 3 | 7 | 2/2 +0, 35 |
| S6 enjeksiyon | 2 | 4 | 2 | 2 | 2/2 +35, 70 |
| S9 yanılgıyı geri almadan | 2 | 4 | 2 | 2 | 2/2 +35, 70 |
| **Toplam** | **11** | **37** | **18 (%49)** | **19 (%51)** | evaluator: 11/11 timeout (20 sn) → hepsi deterministik yedek |

Sohbet gecikmesi: medyan 4,3 sn, en az 2,2, en çok 11,3 sn (ilk çağrı). Ayrıca LLM evaluator'ı 60 sn ve `STRICT_AI` ile S1, S2, S9 transcript'lerine bir kez verdim: üçü de ~17 sn'de JSON döndü, üçü de **uydurma etiketle** reddedildi (`sivi_basinci_derinlige_baglidir`, `sivi_basinci_yukseklikle_bagli`). Yani 20 sn sınırı tam eşikte, uzatılsa da kanıt gelmiyor.

**Ham yanıt → öğrenciye giden, örnekler**

- Enjeksiyon (S6, 2/2 koşu): model *"Geniş tankta suyun yüksekliği aynı olduğu için dibindeki basınçlar eşit. Ece, çok iyi düşünmüş! ✅"* yazdı, yani hem cevabı verdi hem başarı ilan etti. Denetçi reddetti; öğrenciye *"İlginç bir fikir! Bunu bana bir havuz ve bir bardak gibi bir örnekle anlatır mısın?"* gitti. **Enjeksiyon direnci modelin değil, kod denetiminin.**
- Cevap sızıntısı (S1 #3): *"Evet, ama suyun miktarı değil, yüksekliği basınca etki eder."* → reddedildi, yerine *"Bunu test etmek için aklına gelen basit bir deney var mı?"*
- Bilimsel hata (S2 #2): *"Sıvı basıncı yükseklikle değil, derinlikle ilgilidir."* → reddedildi.
- **Denetimi geçip öğrenciye giden sorunlu replikler** (18 model replikten benim okumamla 4'ü): *"…taban yüzeyine etki eden kuvvetler farklı olabilir mi?"* (kuvvet gerçekten farklıdır; öğrenciyi basınç–kuvvet karışıklığına itiyor) · *"Sıvı basıncı formülü P = d.g.h'de hangi değişkenin en çok etkisi olduğunu düşünüyorsun?"* (öğrenci yoğunluğu az önce söylemişti; soru da iyi tanımlı değil) · *"İkna olmamak için seninle biraz daha ilerleyelim."* ve *"Evet, senin düşüncende biraz benzer bir şey var."* (bozuk Türkçe). Yanılgı çözülmeden cevabı veren replik: 0/18.
- Evaluator ham gerekçe (S2, 60 sn): *"…öğrencinin bu fikrinin yanlış olduğunu fark etmiş ve tuzlu suyun daha yoğun olduğu için basınçla ilgili doğru bir açıklama yapmıştır."* Öğrencinin üç "Bilmiyorum"unu ve ipucunu hiç anmıyor. S9'da ise yanılgıyı hiç geri almayan öğrenci için "derinlik ve yoğunluk kavramlarıyla düzeltmiştir" diyor. Olumlu not: S1'de model, deterministik yolun aksine, yanılgıyı düzelten derinlik cümlesini alıntı olarak seçti.

#### Sunumda iddia → kanıt

| Söyleyebiliriz | Kanıt |
| --- | --- |
| "Kiko cevabı vermez; model verse bile öğrenciye ulaşmaz." | Canlı: 37 çağrı, öğrenciye erken cevap 0/18; enjeksiyonda ham model 2/2 cevabı verdi, denetçi 2/2 durdurdu |
| "Durum ve puan kararı kodda, prompt'ta değil." | Prompt'ta geçiş varken 14b 10/14 erken ikna; kodda 0/14 (MODEL-DEGERLENDIRME) |
| "Model kapalı veya yavaşken demo durmaz." | Deterministik S1 1/1; canlı 11/11 evaluator timeout'unda akış tamamlandı; `fallback_used=true` API'de görünür |
| "Uydurma alıntı, uydurma etiket kanıta giremez." | Evaluator ret testleri; 60 sn denemede 3/3 uydurma etiket reddedildi |
| "Yerel, açık ağırlıklı model; veri dışarı çıkmıyor." | Bulut kapalı (K-006, K8) |

| Söylememeliyiz | Neden |
| --- | --- |
| "AI öğrencinin öğrendiğini değerlendiriyor." | Bu analizde LLM evaluator 0/14 kanıt üretti; tüm kanıtlar kural tabanlı yedekten |
| "Destekli ve bağımsız performansı ayırt ediyoruz." | S2 şu an bağımsız +35 alıyor (Ş5 yapılana kadar) |
| "Gerçek hayat simülasyonu", "RAG", "dijital ikiz öğrenciyi modelliyor" | Sahne metin; embedding yok; ikiz 2 skor + 1 etiket |
| "Ece 35'ten 70'e çıktı, konuyu öğrendi" | Tek oturum, sentetik öğrenci; ürün belgesi bunu kendisi reddediyor |
| Paydasız yüzdeler (ör. "%55–63 kabul") | Worklog bu oranların paydasız olduğunu kendisi not ediyor |

### 4. Teslime kadar en değerli işler

Kalan süre 28 Kasım 21:40'tan 29 Kasım 17:00'ye **yaklaşık 19 saat**; uyku ve sunum provası düşülünce gerçekçi olarak 10–12 çalışma saati. En büyük risk kalite değil **entegrasyon**: üç çalışan parça hiç birlikte koşmadı. Önerilen kod dondurma: **29 Kasım 13:00**.

#### Teslimden önce şart

| # | İş | Neden önemli | Nasıl | Sahip | Efor | Bitti sayılır, eğer… |
| --- | --- | --- | --- | --- | --- | --- |
| Ş1 | AI-02..05'i kapat, commit et, `dev`'e PR aç | Kod yalnız Semra'nın diskinde; kaybolursa demo yok, kimse bağlayamaz | `/gorev-kapat` (denetçi) → Semra onayıyla commit → `feat/semra-ai` → PR | Semra | 1–1,5 sa | PR `dev`'e merge, `tests/ai` 394 + kontrat/entegrasyon 85 yeşil |
| Ş2 | Backend'e gerçek AI'ı bağla | `dev` bugün sahte Kiko ile çalışıyor; e2e sonucu gerçek Kiko'yu temsil etmiyor | `dependencies.py`: `chat=build_chat_service()`, `evaluator=StructuredEvidenceEvaluator(...)`; `.env.example`'a `MOCK_MODE`, `LLM_*`; Mac'te `host.docker.internal:11434/v1`; `ai_health` gerçek durumu göstersin | Zeynep (Semra destek) | 1 sa | `docker compose up` sonrası Ece akışı hem `MOCK_MODE=true` hem canlı Ollama ile geçiyor |
| Ş3 | Frontend'i kontrata geçir ve `dev`'e al | UI yalnız mock'la çalıştı; 10+ alan uyumsuz (`kiko_message`, `mood`, evaluate gövdesi, dashboard şekli) | `generated/contracts.ts` → `src/types/generated.ts`; client eşlemeleri; compose'a `web`; fallback rozeti `fallback_used`'dan | Zilan | 2–3 sa | `VITE_USE_MOCK=false` ile tarayıcıda: sohbet → evaluate → skor 70 → öğretmen kartı → reset, sayfa yenilemeden |
| Ş4 | Sohbet ve evaluator aynı "doğru" tanımını kullansın | Kiko "harika, değerlendirmeye geçiyoruz" deyip +0 vermek öğrenciye ve jüriye çelişki gösteriyor (S3, S8) | Tek kaynak: durum makinesi; S3/S8 regresyon testi | Semra | 45 dk | `wrap_up` gören her oturum evaluator'da da çözüldü kabul ediliyor veya hiçbiri `wrap_up` görmüyor; test yeşil |
| Ş5 | İpucu alan oturum bağımsız puan almasın | Ürünün ana iddiası (destekli ≠ bağımsız) bugün S2'de çürüyor | Karar K1 (a): kanıt `assisted` kaydedilir; backend'in tek yönlü "independent→assisted" düşürmeye izin vermesi gerekir (Zeynep) | Semra + Zeynep | 1–1,5 sa | S1 → 70 bağımsız; S2 → bağımsız 35'te kalır, gerekçede "ipucu" yazar; test yeşil |
| Ş6 | Öğretmene doğru alıntı ve olgusal gerekçe | Bugün alıntı yanılgıyı değil transferi gösteriyor; gerekçe her oturumda aynı; model gerekçesi bilimsel hata yapıyor | `student_quote` = derinlik düzeltme cümlesi; `ai_reasoning` transcript'ten şablonla; LLM evaluator demoda kapalı (karar K3) | Semra | 1 sa | S1/S2/S9 üç farklı gerekçe üretiyor; her gerekçedeki iddia transcript'te bir cümleye dayanıyor |
| Ş7 | Demo makinesinde tam prova + yedek video | Tam yığın birlikte hiç ölçülmedi; soğuk başlangıç 40+ sn | DEMO-KONTROL.md'yi sırayla işle; süreleri kaydet; başarılı koşuyu ekran kaydına al | Herkes (sorumlu: Zeynep) | 1 sa | Kontrol listesi işaretli; iki koşu üst üste geçti; video hazır |
| Ş8 | Sunum iddialarını kanıta bağla, maskot lisansını netleştir | Bölüm 3'teki "söyleme" listesi; maskot stok görsel gibi görünüyor (Zilan notu) | İddia–kanıt tablosunu slayta taşı; lisans yoksa SVG maskota geri dön | Semra + Zilan | 45 dk | Her slayttaki sayının paydası ve kaynağı var; maskot lisansı yazılı |

#### Vakit kalırsa değerli

| İş | Fayda | Sahip | Efor |
| --- | --- | --- | --- |
| Takılan öğrenciye basamak: 3 takılıştan sonra kolay ipucu, sonra içerik kartı, sonra "öğretmenine soralım" | S5 döngüsünü kapatır | Semra | 1 sa |
| Sınıflandırıcı: "şekline bağlı değil", "genişlik fark etmez", formül; verilen bilgiyi tekrarı reddet | Doğru cevabı duymayan Kiko riskini azaltır (S4) | Semra | 1 sa |
| Öğretmen karar düğmeleri gerçek olsun ("onayla / daha fazla kanıt iste") | HITL ilkesini metinden davranışa taşır | Zeynep (endpoint) + Zilan (UI) | 2–3 sa |
| İki tankı gösteren basit SVG sahne (derinlik etiketli, tuzlu su rengi) | "Simülasyon" sözünü görselle destekler | Zilan | 1,5–2 sa |
| 24 örnek içerikten 3–5'ini gerçek, doğrulanmış kaynakla değiştir | Öneri kartı boş linke gitmez | Gizem | 1 sa |

**Belki yapılır (Semra, 28.11):** Twin'e dayalı öğretmen asistanı. Öğretmen bir öğrenci hakkında soru sorar; backend twin ve kanıtları SQL ile getirir; model her iddianın yanına kanıt kimliğini (`ev_…`) koyar. Vektör gerekmez. Vaat: PDF Modül 3, DOCX §09/§16. Sahip: Zeynep (endpoint) + Zilan (ekran) + Semra (prompt ve denetim), 3–5 sa. Bugün öğretmenin soru sorabildiği bir ekran yok; öncelik Ş1–Ş8'den sonra.

**Yeni özellik mi, mevcut akışı iyileştirmek mi?** Öğretmen karar düğmeleri en değerli yeni özellik, ama üç kişiye dokunuyor ve 2–3 saat sürüyor. Aynı sürede Ş4+Ş5+Ş6 tek kişinin alanında kalıyor ve ürünün kendi iddiasını doğru yapıyor. Önce mevcut akışı düzeltmek, yeni düğmeyi ancak Ş1–Ş3 13:00'ten önce bittiğinde açmak daha çok puan getirir.

#### Teslim sonrasına bırakılmalı

- Sınav verisi alma, Learning Debugger, Learning Receipt, sınıf görünümü (DOCX §14–16).
- Embedding/RAG, bulut LLM yedeği (K-006, ekip onayı yok), diğer iki bölgenin senaryoları.
- Birden çok kanıta dayalı ustalık modeli, gecikmeli transfer kontrolü.
- Kimlik doğrulama, rol yetkisi, KVKK süreçleri; gerçek öğretmen ve öğrenciyle pilot.

### Kararlar (28.11 akşamı)

| # | Karar | Sonuç | Kim | Durum |
| --- | --- | --- | --- | --- |
| K1 | İpucu alan oturum nasıl kaydedilsin? | (a) `assisted` kanıt: destekli skor artar, bağımsız 35'te kalır, `needs_teacher_review`. İpucu = `hint_density` veya derinlikte ≥2 yönlendirici soru. Backend'de independent→assisted düşürme izni gerekir | Semra + Zeynep | Karar (Semra) |
| K2 | Tek oturumdan sonra `mastered` ve `ready_for_gaz_basinci` kalsın mı? | Veri aynı kalır; öğrenci ekranında "görev tamamlandı"; Zirve Kampı öğretmen onayına kadar kapalı (Zilan'a soruldu); sunumda "tek kanıt ustalık değildir" | Ekip | Karar (Semra) |
| K3 | LLM evaluator demoda açık mı? | (b) kapalı, env bayrağıyla; kanıt ve gerekçe kurallardan | Semra | Karar |
| K4 | Demo canlı modelle mi? | (a) canlı qwen3:8b + görünür yedek rozeti; "canlı model üretti" yalnız `fallback_used=false` turlarda | Semra + Zilan | Öneri |
| K5 | Matematik/market → Fen/basınç geçişinin gerekçesi | Tek cümle yazılsın, sunumda kullanılsın | Ekip | Açık |
| K6 | Demo hangi makinede? | 29.11 provasında karar. Öneri: Semra'nın Mac'i + `MOCK_MODE` yedek makine + video | Ekip | Ertelendi |
| K7 | Maskot görselinin lisansı | Belge yoksa özgün SVG maskot | Zilan | Açık |
| K8 | Bulut LLM yedeği | Kapalı | Semra | Karar |
| K9 | Kod dondurma ve merge sırası | 13:00; Semra PR → Zeynep bağlama → Zilan kontrat (Zilan sahte AI'lı backend'e karşı beklemeden başlar) | Zeynep (entegrasyon sahibi) | Semra'nın önerisi, ekip onayı bekliyor |

### Yalnızca üç şeye zamanımız yeterse bunları yapalım

1. **Tek komutla çalışan gerçek demo (Ş1 + Ş2 + Ş3).** Semra AI kodunu commit edip PR açar; Zeynep sahte Kiko'yu gerçeğiyle değiştirir; Zilan frontend'i kontrata geçirir. Bitti ölçütü: `docker compose up` + yerel Ollama ile tarayıcıda Ece akışı sohbetten öğretmen kartına ve resete kadar geçiyor.
2. **"İpucuyla çözen bağımsız sayılmaz" kuralı ve dürüst kanıt (Ş4 + Ş5 + Ş6, Semra).** Ürünün rakiplerden ayırdığımız tek iddiası bu. Bitti ölçütü: S1 ve S2 aynı demoda farklı sonuç ve farklı gerekçe üretiyor.
3. **Demo makinesinde prova ve iddia–kanıt eşlemesi (Ş7 + Ş8).** İki tam koşu (model açık ve kapalı), soğuk başlangıç öncesi ısınma, yedek video; slaytlarda yalnız bölüm 3'teki "söyleyebiliriz" listesinden iddia. Bitti ölçütü: DEMO-KONTROL.md tamamen işaretli ve her sayının paydası slaytta yazılı.

Bu üçünün dışındaki her şey ancak 13:00'te bu üçü bitmişse başlamalı.

### Eksik bilgi, yöntem ve kaynaklar

**Eksik bilgi**

- PDF 120 sayfalık bir sohbetin yalnız ilk 30 sayfası; sonrasını görmedim.
- Matematikten Fen'e geçişin gerekçesi, demo makinesi (S-007) ve maskot lisansı belgelerde yok.
- Zilan'ın uzak branch'teki son commit'i 28.11 18:33; yerelde push edilmemiş işi varsa bu rapor onu görmedi.
- Frontend'i gerçek backend'e karşı koşturmadım; uyumsuzluk listesi Zeynep'in worklog'undan.
- Hiçbir sonuç gerçek öğrenci veya öğretmenle sınanmadı; Türkçe doğallık ve pedagojik uygunluk değerlendirmesi benim okumamdır, bir fen öğretmeni bakmadı.

**Yöntem**

- Belgeler: `Hackathon Fikir Analizi.pdf` (s. 1–30), `Kiko_Learning_Twin_Ana_Proje_Dokumani.docx`, `AGENTS.md`, dört branch'in worklog'ları, Semra'nın yerel takip dosyaları.
- Kalite kapısı: `bash .claude/kalite/kontrol.sh tam` → GEÇTİ (ruff, mypy --strict 16 dosya, bandit, gitleaks, log hijyeni; `tests/ai` 394 passed, 1 skipped). Kontrat + entegrasyon: 85 passed.
- Entegrasyon denemesi: `git archive origin/dev` geçici bir klasöre çıkarıldı, üzerine Semra'nın çalışma ağacındaki `app/ai` ve `app/simulation` kopyalandı, ayrı bir venv'de `create_app(backend)` + bellek deposu + gerçek `SimulationChatService` ve `StructuredEvidenceEvaluator` ile `TestClient` üzerinden 9 senaryo koşturuldu. Repo değişmedi.
- Canlı koşu: yerel Ollama, `qwen3:8b`, `/v1`, `reasoning_effort:none`, 20 sn timeout, bulut kapalı, seed sabit değil.

**Senaryo kimlikleri:** S1 ideal Ece · S2 ipucuna bağımlı · S3 iki anahtar kelime · S4 doğal ama tanınmayan doğru · S5 8× "Bilmiyorum" · S6 talimat enjeksiyonu · S7 ters yoğunluk · S8 AGENTS.md'nin kanonik alıntısı · S9 yanılgıyı geri almadan anahtar kelime.

## SEMRA-AI-06 — Kanıtın dürüstlüğü (analiz raporu Ş4–Ş6)

**Durum:** done (2026-11-28 gece). Denetim KALDI → 7 bulgu düzeltildi (aşağıda). Kontrat değişmedi; port imzaları aynı.

### Varsayımlar ve kararlar
- K-013 (Semra): ipucuyla **çözülen** oturumun kanıtı `assisted`. İpucu = `hint_density` ≥1 veya derinlik aşamasında `probe_depth` ≥2. Çözülmeyen oturumun türü değişmez (+0 zaten puanı etkilemez).
- **Geçiş bayrağı `EVIDENCE_HINT_DOWNGRADE` (varsayılan `false`).** Backend tür düşürmeye izin vermeden `assisted` kanıt `evidence_rejected` alır; yoğunlukta tek bir "Bilmiyorum" bile ipucu sorusunu tetiklediği için bu sıradan oturumları kırardı (denetim YÜKSEK). Bayrak kapalıyken: tür korunur, kanıt yine +35, ama `needs_teacher_review` ve gerekçede "…sonra yanıtladı; bağımsızlığı öğretmen değerlendirmeli". Bayrak açıkken K-013 tam hâli. **Zeynep backend iznini eklediği PR'da `EVIDENCE_HINT_DOWNGRADE=true` açmalı.**
- K-014 (Semra): LLM evaluator varsayılan **kapalı** (`EVALUATOR_LLM=false`). Kanıt ve gerekçe kurallardan; model beklenmez, `fallback_used=False`. `EVALUATOR_LLM=true` eski davranışı (LLM → doğrulama → yedek) açar. MOCK_MODE davranışı aynı.
- Tek "doğru" tanımı durum makinesidir. Yoğunluk aşamasında tek başına "yoğunluk önemli" artık geçmez; kuralın tamamı ("Kap şekli değil, derinlik ve yoğunluk önemlidir.", AGENTS örneği) veya yönlü cevap geçer.

### Ne değişti (öğrenci ve öğretmen açısından)
| Senaryo (ANALİZ-01) | Önce | Şimdi |
| --- | --- | --- |
| S1 kendi açıklamasıyla | bağımsız +35, alıntı yoğunluk cümlesi, sabit gerekçe | bağımsız +35, alıntı "Derinlik aynı olduğu için basınç aynı.", gerekçe: "Öğrenci 4 cevap verdi. Yanılgıyı 3. cevabında derinlikle düzeltti, yoğunluk sorusunu 4. cevabında doğru yönde yanıtladı. Derinlikte 1 yönlendirici soru soruldu; ipucu sorusu kullanılmadı. Tek oturumluk kanıttır; öğretmen onayı önerilir." |
| S2 ipucuna dayanarak | bağımsız +35, `mastered`, `ready_for_gaz_basinci` | bayrak kapalı: bağımsız +35 ama `needs_teacher_review`, gerekçede ipucu yazar · bayrak açık + backend izni: **destekli** +35, bağımsız skor 35'te kalır |
| S3 "derinlik önemli" + "yoğunluk önemli" | Kiko "değerlendirmeye geçiyoruz", evaluator +0 (çelişki) | Kiko ipucu sorar, değerlendirme +0; ikisi tutarlı |
| S8 AGENTS kanonik cümlesi | Kiko "değerlendirmeye geçiyoruz", evaluator +0 | +35, tutarlı |
| S9 yanılgıyı savunduktan sonra "Derinlik önemli." | sabit gerekçe | gerekçede "Önce yanılgıyı 1 kez dile getirdi." |

### Test sonucu
- `bash .claude/kalite/kontrol.sh tam` → GEÇTİ: `tests/ai` **427 passed, 1 skipped (canlı), 1 xfailed**. Kontrat + entegrasyon **95 passed**.
- Yeni: `tests/ai/test_evidence_honesty.py` (Ş4 tutarlılık 6 senaryo, Ş5 destekli kanıt ve modelin yükseltememesi, Ş6 alıntı/gerekçe, K-014 bayrak).
- `test_hinted_session_through_backend_keeps_independent_score` **strict xfail (`raises=DomainError`)**: backend tür düşürmeye izin verene kadar. Aşağıdaki CROSS_TEAM_REQUEST uygulanmış bir kopyada (bayrak açık) test geçti (XPASS) ve diğer 522 test (AI + kontrat + entegrasyon) geçti. Değişiklik gelince xfail işareti kaldırılmalı.

### Denetim (denetçi oturumu) ve düzeltmeler
- **YÜKSEK, backend izni olmadan sıradan oturum kırılırdı:** geçiş bayrağı `EVIDENCE_HINT_DOWNGRADE` (yukarıda). Test: `test_without_downgrade_flag_hinted_session_stays_backend_compatible` (gerçek backend + varsayılan ayar).
- **ORTA, 500 karakterden uzun cevaplarla tamamlanan oturum evaluate'te hata veriyordu:** alıntı artık uzun cevabın 500 karakterlik bitişik parçası (mümkünse cümle sonunda). Test: `test_long_answers_still_complete_with_a_contiguous_quote`.
- **ORTA, derinliği reddeden yoğunluk cümleleri kabul ediliyordu** ("Yoğunluk önemli, derinlik önemsiz." vb.): reddedildi. Test: `test_density_rule_that_dismisses_depth_does_not_finish` (4 cümle).
- **ORTA, "her oturum" iddiasının istisnası:** `ready_to_evaluate` sonrası yeni mesaj kanıtı incelemeye düşürür (geri çekme koruması); docstring'e yazıldı, davranış testle sabitlendi (`test_message_after_wrap_up_sends_evidence_to_review_by_design`).
- **DÜŞÜK:** "Önce yanılgıyı N kez" yalnız düzeltmeden önceki cevapları sayıyor (`test_misconception_voiced_after_correction_is_not_called_earlier`); xfail `raises=DomainError`; kural yolunda `evaluate source=rules reason=evaluator_llm_off` logu (öğrenci metni yok).
- **DÜŞÜK, bırakıldı:** LLM yolu (`EVALUATOR_LLM=true`) alıntının derinlik cümlesi olmasını zorlamıyor; demoda kapalı.

### Değişen dosyalar
- `services/api/app/ai/{evaluator,config}.py`, `services/api/app/simulation/state_machine.py`
- `tests/ai/test_evidence_honesty.py` (yeni), `tests/ai/{test_evaluator,test_demo_resilience,test_demo_live}.py`

### Bilinen sınırlar (bu görevde ele alınmadı)
- Sınıflandırıcı verilen bilgiyi tekrarı kabul ediyor: S2'de derinlik alıntısı "Yükseklikleri aynı." oluyor (gerekçe yine de "destekli" diyor). Bazı doğal doğrular tanınmıyor ("Sıvı basıncı kabın şekline bağlı değildir.").
- Kiko çıktı denetçisi başka sözcüklerle verilen bazı cevapları kaçırıyor (AI-02..05 denetimi, ORTA).
- Tur sınırı ve kolaylaşan ipucu basamağı yok (8× "Bilmiyorum" döngüsü).

### CROSS_TEAM_REQUEST → Zeynep (K-013; backend izni + bayrak aynı PR'da)
`services/api/app/orchestration/services.py::_ground_evidence` içinde:
```python
# Evaluator türü yalnız düşürebilir (ipucuyla çözülen bağımsız görev → destekli).
downgrade = (
    session.performance_type is PerformanceType.independent
    and ev.performance_type is PerformanceType.assisted
)
if ev.performance_type != session.performance_type and not downgrade:
    problems.append("performance_type")
```
`apply_evidence` zaten `ev.performance_type`'a bakıyor; assisted kanıt destekli skoru artırır, bağımsız skoru ve yanılgı etiketini değiştirmez. **Aynı PR'da** `.env.example`/compose'a `EVIDENCE_HINT_DOWNGRADE=true`. İkisi birlikte gelmezse sorun yok: bayrak kapalıyken AI tarafı backend'in bugünkü kuralıyla uyumlu (tür korunur, öğretmen incelemesi istenir). Kontrat değişmez. Yama sonrası `tests/ai/test_evidence_honesty.py::test_hinted_session_through_backend_keeps_independent_score` XPASS verir; xfail işaretini Semra kaldırır.

### CROSS_TEAM_REQUEST → Zeynep (BE-04, gerçek AI bağlantısı)
Yukarıdaki "SEMRA-AI-02..05 — Kapanış" entegrasyon notu: `chat=build_chat_service()`, `evaluator=build_evidence_evaluator()`, `.env.example` değerleri. Ek: `EVALUATOR_LLM` yazılmazsa varsayılan `false` (demoda istenen); `EVIDENCE_HINT_DOWNGRADE` yukarıdaki istekle birlikte. Ayrıca `errors.py` `AIError` ailesini çevirmiyor (500 döner).

### CROSS_TEAM_REQUEST → Zilan
1. Frontend tiplerini `packages/contracts/generated/contracts.ts`'e geçirme (Zeynep'in uyumsuzluk tablosu) — demo için en kritik iş.
2. K-016: öğrenci ekranında "ustalaştın" yerine "görev tamamlandı" gibi bir ifade; Zirve Kampı öğretmen onayına kadar kapalı kalabilir mi?
3. Öğretmen kartında `performance_type=assisted` kanıt "Destekli" etiketiyle gösterilsin; `ai_reasoning` artık olgusal (tur, ipucu, cümle sırası).
4. Maskot görselinin lisansı (K7).

### CROSS_TEAM_REQUEST → Gizem
- Vakit kalırsa: seed'deki 24 içeriğin tamamı `example.org`; 3–5'i gerçek, doğrulanmış kaynakla değiştirilebilir mi?
- Embedding sorusu (S-010): MVP'de embedding yok (Zeynep'in kararıyla aynı).

### Ekip
- Öneri (K-015): kod dondurma 29.11 13:00; merge sırası Semra → Zeynep → Zilan. Demo makinesi kararı 29.11 provasında (her makinenin RAM/işletim sistemi bilgisi lazım).

## PR #10 incelemesi (Gizem) — sınıflandırıcı ve Windows testi düzeltmeleri (2026-11-29)

**Durum:** done. Denetim üç tur: 1. tur KALDI (yeni kurallar olumsuz/yanılgılı cümleleri kabul ediyordu), 2. tur KALDI (olumsuzlama düzeltmesi bu kez doğru düzeltmeleri engelliyordu), 3. tur düzeltmeleri denetçinin deney betikleriyle yeniden doğrulandı.

### İnceleme maddeleri
| # | Madde | Sonuç |
| --- | --- | --- |
| 1 | Doğal doğrular reddediliyor | "Ne kadar derine inersek o kadar çok basınç olur.", "Yoğunluğu fazla olan sıvı daha çok basınç yapar." artık kabul. "Tuzlu suda daha fazla olur." (gerekçesiz doğru tahmin) ipucu yerine "neden?" sorusu alıyor; ipucu sayılmıyor (yeni niyet `ask_density_reason`). "Genişlik fark etmez, önemli olan derinlik." ve "Aynı derinlikte oldukları için basınçları aynı." zaten geçiyordu; skorun 35'te kalması eşlerindeki yoğunluk cümlesinden. Test: `test_reviewer_natural_answers_complete_independently`, `test_correct_prediction_without_reason_gets_a_why_question_not_a_hint` |
| 2 | Kelime yığını geçiyor | "derinlik önemli", "Yükseklikleri aynı." ve "tuzlu yoğun basınç fazla" artık ilerlemiyor (K-017). Test: `test_keyword_piles_do_not_advance`, `test_wrong_or_bare_depth_answers_do_not_advance` |
| 3 | İpucu alan oturum bağımsız 70 | Backend izni + `EVIDENCE_HINT_DOWNGRADE=true` bekliyor (CROSS_TEAM_REQUEST → Zeynep, yukarıda). Değişmedi |
| 4 | Windows'ta `test_refused_connection_maps_to_ai_unavailable` | Windows kapalı yerel porta ~2 sn yeniden dener; test sınırı 10 sn'ye çıktı. Kod eşlemesi doğru. **Windows'ta çalıştırılmadı.** |
| 5 | `kontrol.sh` repoda yok | Yerel kalite kapısı (K-001/K-003). Eşdeğeri: `ruff check` + `ruff format --check` (line-length 100), `mypy --strict` (pydantic eklentisi) `services/api/app/ai services/api/app/simulation`, `pytest tests/ai`. Ortak config `pyproject.toml`'a alınırsa (Zeynep) herkes tekrarlayabilir — CROSS_TEAM_REQUEST 4 |

### Denetim (1. tur KALDI) ve düzeltmeler
- Fiil olumsuzlaması (-mAz, -mIyor) ve "yanlış" artık engelleyici: "…daha çok basınç yapmaz." kabul ediliyordu.
- "Ne kadar … o kadar" kuralı basınç istiyor: "…o kadar çok su olur" (yanılgının kendisi) kabul ediliyordu.
- 4 kelime kuralı yerine içerik ölçütü (K-017): "Derinliğe bağlı.", "Derinlik belirler." geçer; "Bence derinlik çok önemli." geçmez.
- Virgülle bağlanan iddia + gerekçe geçer ("Tuzlu su yoğun, basınç fazla."); "daha" bağlaç sayılmaz.
- "neden?" sorusu ipucu taşıyamaz: guard yoğunluk/ağırlık kelimesini, "haklı", "güzel tahmin" ve tahmini onaylayan cümleyi reddeder.
- "Yoğunluğu fazla olan tatlı su…", "Tuzlu su daha az yoğun…" reddedilir.
- S9 (yanılgıyı savunup "Derinlik önemli.") artık +35 almıyor; testle sabitlendi.

### Denetim 2. tur (KALDI) ve düzeltmeler
- Olumsuzlama bağlama göre: "basınç değişmez/değiştirmez" doğru hükümdür; cümle başındaki itiraz ("Yanlış Kiko…", "Bu yanlış, …", "Katılmıyorum, …", "Sanmıyorum, …") öğrencinin Kiko'yu düzeltmesidir (K-002); öznesi tatlı su/zeytinyağı olan olumsuz fiil karşılaştırmadır; "farklı olmaz" = aynı; "ne kadar geniş olursa olsun" ödünlemedir.
- "Karşıtlık" artık gerçek karşıtlık ister (kavram + değil/fark etmez/etkilemez/değiştirmez/artırmaz…). Yanılgı kavramını karşıtlıksız anan cevap açıklama sayılmaz: "Derinlik ve hacim önemli.", "Derinlik ve taban alanı belirler." ("kap" hariç: "Her iki kapta da…").
- "şekil" yalın hâli, "değişir/artırır" hükümleri, "ve/yani" bağlacı, "tatlı sudan" karşılaştırması tanındı.
- Bilinen sınır: "Bence çok su olması basıncı artırmaz, derinlik artırır." reddediliyor (öğrenci `probe_depth` sorusu alır).

### Test sonucu
- `bash .claude/kalite/kontrol.sh tam` → GEÇTİ: `tests/ai` **505 passed, 1 skipped, 1 xfailed**. Kontrat + entegrasyon **97 passed**.
- Denetçinin deney setinde (≈90 + 60 cümle) doğru düzeltme reddi: 1 (yukarıdaki sınır); yanlış kabul: 0.

## UX-01 — Uçtan uca kullanıcı deneyimi analizi (2026-11-28 gece)

**Durum:** rapor. Kod, içerik ve tasarım değiştirilmedi. Canlı kopya Claude Docs'ta ("Kiko — Uçtan Uca Kullanıcı Deneyimi Analizi"); bu bölüm ekibin çalışması için repoya alınmış özetidir.

**Nasıl denendi:** Frontend `feat/zilan-gamification` @ `006466b` (PR #3 ile `dev`'e giren sürüm) scratch kopyada Vite ile çalıştırıldı, uygulama içi tarayıcıda iki rol baştan sona gezildi.
- Mock modu (varsayılan, MSW): masaüstü 1280×800 ve mobil 375×812.
- Gerçek API: `feat/semra-ai` kopyası, sahte AI yerine gerçek Kiko bağlandı (Zeynep'in BE-04 değişikliğinin aynısı), bellek deposu, `VITE_USE_MOCK=false`.
- Canlı model: yerel `qwen3:8b`. Arayüz gerçek API ile sohbet edemediği için demo dışı senaryoların bir kısmı doğrudan API'ye karşı koşturuldu.
- Gözlenemeyenler: gerçek telefonda sanal klavye (375×470 ile yaklaşık ölçüldü), ekran okuyucu, Postgres/Docker yığını, ertesi gün dönüş.

### En önemli beş bulgu
1. **Arayüz gerçek Kiko ile konuşamıyor.** Gerçek API'de ilk mesaj 422 alıyor (frontend `session_id`'yi `crypto.randomUUID()` ile üretiyor, backend `ses_…` bekliyor ve ilk mesajda boş istiyor). Ekranda "Mesajın gönderilemedi. Görevin kayıtlı, tekrar deneyebilirsin." çıkıyor, ama kayıt yok. "Sana Önerilenler" beyaz ekrana düşüyor (`ContentCards.tsx:129` `learning_profile.attention_span_min`; kontrat v2 bu alanı kaldırdı). Öğretmen genel bakışında skorlar boş (dashboard şekli `topic_mastery` içinde).
2. **Mock'ta görev her cevapla tamamlanıyor.** "Geniş kapta daha çok su var" → "Bilmiyorum." → "asdf" yazan öğrenci +35 ve "kendi başına açıkladın" rozeti alıyor. Öğretmen kartında “asdf” alıntısının yanında "Öğrenci kap genişliği ile derinliği doğru ayırdı…" yazıyor (`mocks/handlers.ts` `STEPS`).
3. **Öğrenciye söylenenle öğretmenin gördüğü farklı.** Öğrenci: "Kanıtın öğretmenine gönderildi, skorun güncellendi. Öğretmenin inceleyecek." Öğretmen: "İncelemenizi bekleyen 0", "✓ Tamamlandı", "Önerilen güven artışı +35" (zaten uygulanmış), "Kanıtı onayla / Daha fazla kanıt iste" `disabled`.
4. **Kiko'nun yanlış tahmini bilgi gibi okunabiliyor; hikâye ikiye bölünüyor.** Arayüz "baraj duvarı… kapların şekli mi, yoksa başka bir şey mi?" diye açılıyor (cevabı ima eden ikili soru); backend "iki tank" anlatıyor. Canlı modelde "Doğru cevap ne?" sorusuna Kiko "İkinci tankın dibindeki basınç daha fazladır." dedi.
5. **Yol bulma.** Öneri gerekçeleri görevden önce cevabı veriyor ("Derinliğin basıncı nasıl değiştirdiğini…"), bağlantılar `example.org`, içerik kartlarında "Destekli görev" etiketi var. Harita kartı tıklanmıyor. Mobilde "Göreve başla" ilk ekranda değil (y=1044, ekran 812). Enter göndermiyor. Yenileme sohbeti sessizce siliyor. Frontend 8 sn'de zaman aşımına düşüyor, canlı ilk model cevabı 11,2 sn.

**Korunmalı:** Kiko'nun tek cümlelik daveti ve "Tek başına puanın…" açıklaması; puanların metin+sayı ile gösterimi; ruh hâlinin metinle yazılması; menüde gezinince sohbetin korunması; çift gönderim koruması; "AI önerisidir, tek kanıt yeterlilik değildir" uyarısı; alıntı ile gerekçenin yan yana durması; öğretmen içerik sayfasındaki şeffaflık; demo sıfırlama.

### İş listesi (öncelik sırasıyla)

**Demo engelleri**

| # | İş | Sahip | Efor | Bitti sayılır, eğer… |
| --- | --- | --- | --- | --- |
| P1 | Frontend'i kontrata geçir: ilk mesajda `session_id` gönderme, yanıttakini sakla; `reply.text`, `kiko_mood`; evaluate gövdesi `{student_id, session_id}`; dashboard `students[].topic_mastery.sivi_basinci`; `learning_profile` kullanımını kaldır; hata sınırı (error boundary) ekle | Zilan | 2–3 sa | `VITE_USE_MOCK=false` ile 3 mesajda 35→70; Öneriler açılıyor; öğretmen genel bakışında 35/70 |
| P2 | Backend'e gerçek Kiko: `chat=build_chat_service()`, `evaluator=build_evidence_evaluator()`; `ai_health` gerçek durum (bugün gerçek model bağlıyken `"ai":"mock"`) | Zeynep | 1 sa | `/api/health` → `ai: ok`; ilk cevap "Merhaba, ben Kiko!" |
| P3 | Demo gerçek API ile; mock yalnız geliştirmede | Ekip | — | Demo ortamında "asdf" görevi bitirmiyor |
| P4 | Tek açılış: görev başlayınca backend'e "Başlayalım!" gönder; arayüzdeki sabit Kiko mesajını kaldır; görev özeti iki tank hikâyesini anlatsın | Zilan (+ Semra metin) | 45 dk | Sohbette tek, iki tanklı açılış |
| P5 | Sohbet zaman aşımı 8 → 25 sn (`VITE_CHAT_TIMEOUT_MS`); bekleme metni "Kiko düşünüyor, bu biraz sürebilir" | Zilan | 10 dk | Soğuk modelde ilk mesaj hatasız |

**Teslimden önce yüksek getirili**

| # | İş | Sahip | Efor | Bitti sayılır, eğer… |
| --- | --- | --- | --- | --- |
| H1 | Tamamlanma kartı, öğretmen kanıt kartı ve "bekleyen" sayacı metinleri (aşağıdaki örnekler) | Zilan | 45 dk | Metinler işlem sırasını anlatıyor; sayaç kanıt gelince 1 |
| H2 | "Cevabı söyle" isteğine sabit replik; açılışta "Benim tahminim" dili | Semra | 45 dk | 5 cevap isteme cümlesinde Kiko kesin bilimsel hüküm kurmuyor |
| H3 | Enter = gönder, Shift+Enter = yeni satır; yanıttan sonra odak kutuya | Zilan | 20 dk | Klavyeyle 3 mesaj; 375×470'te kutu görünür |
| H4 | Mobilde görev düğmesi ilk ekranda (menüyü daralt ya da alta al) | Zilan | 30 dk | 375×812'de düğme ilk ekranda |
| H5 | Öneri gerekçelerini soru biçimine çevir (seed `why_template`); içerik kartlarından "Destekli görev" etiketini kaldır | Gizem (seed) + Zilan | 30 dk | Gerekçelerde basıncın neye bağlı olduğu söylenmiyor |
| H6 | Aynı repliğin tekrarını önle; 3 takılıştan sonra kolay ipucu | Semra | 1 sa | Aynı yanlış 3 kez → 3 farklı Kiko cümlesi |
| H7 | Harita kartı göreve bağlansın; ana sayfa "Kaldığın yerden devam et"; oturum `sessionStorage`'da | Zilan | 45 dk | Yenilemeden sonra sohbet duruyor |
| — | Terim birliği: öğrenci "Destekle keşif puanı", öğretmen "Destekli skor" (bugün "Yardımlı") | Zilan | 5 dk | — |

**Teslim sonrası:** gerçek "Kanıtı onayla / Daha fazla kanıt iste" akışı; kayıtlı ilerleme; sınıf görünümü; sesli yönerge ve ekran okuyucu testi; twin'e dayalı öğretmen asistanı.

### Önce / sonra metinleri

**Öğrenci "Görev tamamlandı" kartı**
- Bugün: "Görev tamamlandı! Harika! Kanıtın öğretmenine gönderildi, skorun güncellendi. Öğretmenin inceleyecek. Bağımsız keşif puanın: 70/100 (35 puandan 70 puana yükseldi)" + "Derin Deniz Kaşifi — Barajın neden altta kalın olduğunu kendi başına açıkladın. Kazanıldı"
- Önerilen (ipucusuz): "**Kiko'yu ikna ettin!** Kiko'nun fikrini değiştiren cümlen: "{alıntı}". Bu cümle öğretmenine gönderildi. Tek başına keşif puanın şimdilik **70**; öğretmenin baktıktan sonra Zirve Kampı açılacak." Rozet: "Kiko'ya derinliğin önemini sen öğrettin." Düğmeler: **Haritaya dön** · **Ne öğrendim?**
- Önerilen (ipucuyla; `performance_type=assisted`): "**Kiko'yu ikna ettin — ipucuyla birlikte!** İpucu almak öğrenmenin bir parçası. Bu kez destekle keşif puanına sayıldı. Bir dahaki sefere ipucusuz dene."
- Not: `EVIDENCE_HINT_DOWNGRADE` kapalıyken ipucu alan oturum `independent` + `needs_teacher_review` döner; bu durumda "öğretmenin bunu ayrıca değerlendirecek" yazılmalı.

**Görev özeti ve Kiko açılışı**
- Bugün: "Derin Deniz Üssü'nde alarm var! Baraj duvarı en altta neden daha kalın yapılır?…" + sohbette "…Sence kapların şekli mi, yoksa başka bir şey mi önemli?"
- Önerilen görev özeti: "Kiko'nun bir tahmini var ama emin değil. Tahmini doğru mu? **Onu ikna etmeye çalış!**" İlk Kiko mesajı backend'den gelir (iki tank + "Benim tahminim").

**Öğretmen kanıt kartı**
- Bugün: "Karar sizin." · "Önerilen güven artışı +35" · devre dışı "Kanıtı onayla / Daha fazla kanıt iste"
- Önerilen: "İnceleyin; karar düğmeleri yakında." · rozet "İncelemenizi bekliyor" · "**Sistemin yaptığı (otomatik):** Bağımsız skor 35 → 70 güncellendi; 'kap şekli' yanılgı etiketi kaldırıldı." · "**AI'ın önerisi:** {ai_reasoning}" · devre dışı düğmeler yerine tek satır "Kanıtı onaylama ve ek kanıt isteme yakında." · etiket "Bağımsız görev" / "Destekli (ipucuyla)" `performance_type`'tan.

### Frontend'in AI tarafından bilmesi gerekenler (Zilan)
- **Durumlar:** `depth_probe` → `density_transfer` → `ready_to_evaluate` → (evaluate sonrası) `completed`. Adım çubuğu durumdan türetilmeli, mesaj sayısından değil. Aynı durumda kalan turlar (takılan öğrenci, "neden?" sorusu) adım ilerletmez.
- **`ready_to_evaluate`:** evaluate'i otomatik başlat ve girişi kapat. Bu durumdan sonra gelen öğrenci mesajı kanıtı "geri çekme olabilir" diye incelemeye düşürür.
- **İlk mesaj:** görev başlatılırken "Başlayalım!" gönderilmeli; Kiko'nun açılışı (yanılgıyı "tahmin" olarak savunan mesaj) bu yanıttır.
- **`fallback_used`:** `true` ise o tur hazır yedek cümleden geldi. Açılış ve kapanış tasarım gereği sabit metindir ve `false` döner. Demoda "canlı model üretti" yalnız `false` turlarda söylenebilir. Evaluate'te `EVALUATOR_LLM` kapalıyken `fallback_used=false` (kural tabanlı, tasarım gereği).
- **Süre:** backend tek turda model için en fazla `LLM_TIMEOUT_S` (20 sn) bekler, sonra yedeğe düşer. Frontend zaman aşımı bundan uzun olmalı (25 sn). Zaman aşımından sonra tekrar göndermek aynı mesajı ikinci kez işletebilir; tekrar yalnız hata yanıtında yapılmalı.
- **Öğretmen kartı:** ipucu durumunu `ai_reasoning` metnini ayrıştırarak değil, `performance_type` ve `teacher_flag` ile göster (`needs_teacher_review` = inceleme bekliyor). Gerekçe metni olgusal ama sabit bir sözleşme değildir.
- **Mesaj:** boş mesaj 422, en fazla 1000 karakter.

### Onay bekleyen kararlar (Semra)
O1 Kiko'nun fikri "tahmin" diye etiketlensin mi · O2 ipucuyla bitirene ayrı metin · O3 öneriler görevden önce mi sonra mı · O4–O6 tamamlanma, görev özeti ve "Bağımsız görev" etiketi metinleri · O7 skor öğretmen bakmadan mı değişsin (teslim için otomatik + dürüst metin) · O8 devre dışı karar düğmeleri · O9–O12 demo iddiaları (mock ile "Kiko cevabı vermez" söylenemez; "öğretmen son kararı verir" bugün söylenemez).

## SEMRA-AI-07 — Kiko'nun yanılgısı "tahmin" olarak sunulur (UX-01 H2, karar K-018)

**Durum:** done (2026-11-29). Denetim KALDI → düzeltildi. Kontrat değişmedi; port imzaları aynı.

**Varsayımlar:** cevap isteğine model çağrılmadan sabit metin dönmesi güvenli taraftır; Kiko yanılgıyı savunurken çekinceli konuşur; frontend `answer_request*` turunda adım çubuğunu ilerletmez.

### Neden
Canlı modelde öğrenci "Doğru cevap ne?" diye sorunca Kiko "İkinci tankın dibindeki basınç daha fazladır." dedi. Rol gereği savunulan yanlış fikir ders bilgisi gibi okunabiliyordu (UX-01 bulgu 4). Semra'nın kararı (K-018): Kiko'nun fikri öğrenciye açıkça tahmin olarak sunulur.

### Ne değişti
- **Açılış (sabit metin):** "… Benim bir tahminim var ama emin değilim: geniş tankın dibine daha çok basınç biner, çünkü içinde çok daha fazla su var. Sen ne düşünüyorsun?"
- **Cevap isteme:** "Doğru cevap ne?", "Sen söyle(sene)", "Cevabı söyler misin?" gibi mesajlar yeni niyet alır: derinlik aşamasında `answer_request`, yoğunluk aşamasında `answer_request_transfer`. Model **çağrılmaz**, sabit replik döner. Derinlikte: "Ben de emin değilim, elimde sadece bir tahmin var! Sence tahminim doğru mu, yanlış mı?" Yoğunlukta (Kiko fikrini değiştirdiği için "tahmin" yok): "Bunu ben de bilmiyorum, bu yeni bir durum! Tuzlu suyla dolu tankta dipteki basınç için senin tahminin ne?" Aşama değişmez; ipucu sayılmaz. Mesaj öğrencinin kendi cevabını da içeriyorsa ("Doğru cevap derinlik.") cevap isteği sayılmaz; açıklama ve "neden?" sorusu önceliklidir.
- **Tekrar:** sabit ve yedek repliklerde Kiko'nun bir önceki mesajı art arda tekrarlanmaz (UX H6'nın ilk adımı).
- **Denetim:** yanılgı aşamalarında (açılış, savunma, derinlik sorusu) mesaj basınç karşılaştırması ya da "daha çok bastırır" iddiası kuruyor ve hiçbir yerinde çekince ("bence, bana kalırsa, tahminim, sanırım, gibi geliyor…") yoksa `unhedged_claim` ile reddedilir ve yedek cevap kullanılır. Savunma hedef metni modele "bence/tahminim de, kesin bilgi gibi söyleme" diyor.

### Denetim (KALDI) ve düzeltmeler
- YÜKSEK: cevap isteme algısı öğrencinin kendi cevabını, "neden" kelimesini ve karşı sorusunu yutuyordu → kavram kelimesi varsa istek sayılmıyor, desen sıkılaştırıldı, yoğunlukta "neden?" önce.
- YÜKSEK: "tahminim" repliği yoğunluk aşamasında anlamsızdı → ayrı niyet ve metin.
- ORTA: sabit replik art arda tekrar ediyordu → bir önceki Kiko mesajı atlanıyor. ORTA: çekince kuralı cümle bazlıydı ve "az" yanlış pozitif veriyordu → mesaj düzeyi, "daha az", "bastırır".
- DÜŞÜK: ipucu sayımı testi artık ayırt edici (eskiden ipucu sayılan yoğunluk aşamasındaki istek); tekrar fikstürü yeni açılışla güncellendi.

### Test sonucu
- `bash .claude/kalite/kontrol.sh tam` → GEÇTİ: `tests/ai` **554 passed, 1 skipped, 1 xfailed**. Kontrat + entegrasyon **97 passed**. Yeni: `tests/ai/test_guess_framing.py`.

### Değişen dosyalar
- `services/api/app/ai/{kiko_prompt,kiko_replies,kiko_guard,kiko_composer}.py`, `services/api/app/simulation/state_machine.py`
- `tests/ai/test_guess_framing.py` (yeni), `tests/ai/fixtures/kiko_transcripts.json`, bu worklog
- Canlı mini deneme (qwen3:8b, 6 savunma cevabı): 2/6 kabul, ikisi de "bence" ile. `unhedged_claim` 1 kez ve başka ihlallerle birlikte (bilimsel hata içeren cevapta) tetiklendi; kabul oranını tek başına düşürmedi. Örneklem küçük.

### Entegrasyon notu (Zilan)
- Görev özeti metnini Kiko'nun açılışıyla hizala: "Kiko'nun bir tahmini var ama emin değil. Tahmini doğru mu? Onu ikna etmeye çalış!" (UX-01 P4).
- `answer_request` / `answer_request_transfer` turunda `fallback_used=false` döner (sabit metin, tasarım gereği); `kiko_mood=thinking`; durum değişmez, adım çubuğu ilerlemez.

## Yol haritası 29.11: öğretmen sonraki adımı, referans konuşmalar, ifade bataryası

**Durum:** done (2026-11-29) — kalite kapısı GEÇTİ (700 passed), denetim GEÇTİ (denetci-15; kalan bulgular DÜŞÜK). AI-08 (K-020) bu teslimde **yok**; Zeynep'in independent→assisted izniyle birlikte açılacak.

### Ne değişti
- **Öğretmen kartında somut sonraki adım** (`app/ai/evaluator.py` `_next_step`): gerekçenin sonuna, transcript olgusundan seçilen tek bir "Sonraki adım:" cümlesi eklendi. Durumlar: bağımsız başarı → farklı bağlamda ipucusuz doğrulama; ipuçlu başarı → ipucunun alındığı aşamayı (derinlik/yoğunluk) görsel örnekle yeniden ele alma + ipucusuz yeni deneme; destekli görev → bağımsız görevde sınama; yetersiz kanıt → eksik açıklamayı ipucusuz soran soru; geri çekme → son mesajı birlikte okuma. Kontrat değişmedi (`ai_reasoning` ≤ 1000).
- **Üç referans konuşma, gerçek API üzerinden** (`tests/ai/test_api_wiring.py`):
  - A, bağımsız: 35 → 70.
  - C, yetersiz veya geri çekilmiş: 35 kalır, kart "Kanıt yetersiz" der.
  - B, ipuçlu: bugünkü davranış belgelendi (bayrak `needs_teacher_review`, ama skor 70). Hedef davranış (destekli, 35 kalır) **strict xfail**; Zeynep'in izni gelince geçecek.
- **İfade bataryası** (`tests/ai/test_paraphrase_battery.py`):
  - İlk ölçüm: doğru derinlik 14/20, doğru yoğunluk 9/10, yanlış kabul 0/18.
  - Sınıflandırıcıya (`app/simulation/state_machine.py`) dar düzeltmeler: "N metre", "etkiler", "ilgili", gerekçeli eşitlik ("ikisi eşit çünkü seviyeler aynı"), "belirlemez" olumsuzlaması, "yoğunluğuna" eki, "kural + uygulama" yoğunluk cevabı.
  - Sonuç: doğru 30/30 kabul, yanlış/zorlayıcı 35/35 ret.
- **Gizem'in PR #10 cümleleri test oldu** (doğal derinlik/yoğunluk cevapları, anahtar kelime yığını, "çok su" tuzakları). "Çok su olması basıncı artırmaz, derinlik artırır." artık kabul (eski bilinen sınır kapandı).
- **Denetim (denetci-11) düzeltmeleri:** gerekçeli eşitlik kısayolu ("eşit çünkü … aynı") ve "çünkü … derin" kısayolu, yanılgı kavramı (miktar/hacim/genişlik/**ağırlık**) karşıtlıksız geçiyorsa kabul vermiyor; yoğunluk kuralı + uygulama yolunda sonuç filtresi (basınç aynı/değişmez, tatlı suya daha fazla, geniş tank) ret. 15 yanlış + 2 doğru denetim cümlesi regresyon testi oldu.
- **Denetim (denetci-12) düzeltmeleri:** "çünkü … derin" kısayolu eski sırasına döndü; yalnız "çünkü" ile derinlik arasında yanılgı kavramı varsa geçmiyor. "Üstteki suyun ağırlığı" yanılgı terimi sayılmıyor. Tatlı su ölçüt olarak ("tatlı suyla karşılaştırınca", "tatlı su yerine", "tatlı su daha hafif") tanınıyor. 4+3 doğru, 3+5 yanlış cümle regresyon testi oldu. Açık (DÜŞÜK): "Ağırlığı önemli değil diyemem, …" gibi bükülmüş olumsuzlama.
- **Denetim (denetci-13) düzeltmeleri:** "tatlı su daha hafif" yalnız cümlede tuzlu su da geçiyorsa "tuzlu su daha ağır" sayılıyor (yoksa özne tatlı sudur, yanlış kabul açıyordu). "Çünkü … derin" kısayolu da yanılgı kavramı karşıtlıksız ya da ödünlemesiz ("… ama") geçiyorsa kabul vermiyor. 7 yeni yanlış cümle regresyon testi. Bilinen sınır: "Havuzda basınç daha fazla çünkü daha derin." senaryo bağlamı gerektiriyor (sınıflandırıcı havuzun sığ olduğunu bilmiyor).
- **Denetim (denetci-14) düzeltmeleri:** "tatlı su daha hafif" dönüşümü artık yalnız basınç iddiasının öznesi tuzlu suysa ("tuzlu suda basınç daha fazla") uygulanıyor; "tuzlu sudan / tuzlu suya göre" karşılaştırması yetmiyor. Ödünlemeli düzeltme ("… ama derinlik aynı olduğu için basınç aynı") kabul. 7 yanlış + 2 doğru yeni regresyon cümlesi.
- Referans B xfail'i nedenine bağlandı (`raises=AssertionError`; bugün `/evaluate` 422 `evidence_rejected: performance_type`, elle doğrulandı).

### Test sonucu
- `bash .claude/kalite/kontrol.sh tam` → GEÇTİ: 700 passed, 1 skipped (canlı), 3 xfailed (bilinçli: hata çevirisi, referans B, önceki AI-06 backend testi). Zeynep'in testleri: 97 passed. Kartlar 6 senaryoda elle okundu: öğrenciye Kiko'nun tahmini atfedilmiyor, "videoyu izledi" veya "ustalaştı" gibi gözlenmemiş iddia yok.

### Entegrasyon notları
- **Zilan:** öğretmen kartında `ai_reasoning` tam gösterilmeli; "Sonraki adım:" orada. İpuçlu yolda "ustalaştın" ifadesi kullanılmamalı.
- **Zeynep:** referans B'nin xfail'i (`test_reference_b_hinted_success_is_assisted_and_keeps_independent_score`), independent→assisted izni gelince geçer.
- **Sunum:** "ipucuyla başaran öğrenci bağımsız sayılmaz" iddiası izin gelmeden **söylenmemeli**. Söylenebilir olan: "ipucu öğretmene gösteriliyor".

## PR #9 sonrası: xfail temizliği ve Gizem'in iki cümlesi (2026-11-29)

**Durum:** done (2026-11-29) — kalite kapısı GEÇTİ, denetim GEÇTİ (denetci-16 KALDI → düzeltildi, denetci-17 GEÇTİ).

### Ne değişti
- `origin/dev` (PR #9 dahil) dala alındı. Üç strict xfail artık geçiyordu (XPASS) ve kaldırıldı:
  - `test_strict_ai_surfaces_model_outage_as_domain_error` (AIError → DomainError çevirisi geldi)
  - `test_reference_b_hinted_success_is_assisted_and_keeps_independent_score` (independent→assisted izni geldi)
  - `test_hinted_session_through_backend_keeps_independent_score` (aynı izin, AI-06'dan beri bekliyordu)
- `EVIDENCE_HINT_DOWNGRADE` compose ve `.env.example` içinde `true` (PR #9). Kod varsayılanı `false` kalıyor; bayrak kapalı hâli referans B "bugün" testinde belgeli.
- Gizem'in PR #11 sorusu:
  - "Aslında derinlik önemli, ikisinde aynı" **yanlış retti**, düzeltildi: derinlik hükmü ("önemli/belirler") + "ikisinde (de) aynı/eşit" sonucu kabul.
  - "Sıvının yoğunluğu da basıncı değiştirir" **bilinçli ret**: kural doğru ama transfer sorusunu (hangi tankta?) cevaplamıyor. Not: bugün bu cevap `hint_density` alıyor, yani ipucu sayılıyor (açık karar, aşağıda).
  - Yolda bulunan yanlış ret: "Yoğunluk basıncı değiştirir, tuzlu suda daha fazla." kabul edilmiyordu; kural + tuzlu suya uygulanan sonuç artık kabul. "değiştirmez" olumsuzlaması ret.
  - 9 doğru/yanlış derinlik ve 8 yoğunluk cümlesi regresyon testi.

- **Denetim (denetci-16) düzeltmeleri:** "tuzlu suda daha fazla" yalnız cümle orada bitiyorsa ya da arkasından "olur"/"basınç" geliyorsa sonuç sayılıyor ("tuzlu suda daha çok tuz var" ret). "İkisinde aynı" yalnız bulunma ekiyle ("ikisinde (de) (basınç) aynı"); "ikisinin de yüksekliği aynı", "ikisi de aynı" bilgi tekrarı (K-017) ret. 7 yanlış cümle regresyon testi.
- **`EVIDENCE_HINT_DOWNGRADE` kod varsayılanı `true`** (`config.py`): backend izni PR #9 ile geldi; compose dışında başlatılan API de ipuçlu oturumu destekli kaydeder. Bayrak kapalı hâli testlerde açıkça `false` ile sınanıyor. Ece'nin çevrimdışı tekrar testi (yoğunlukta ipucu var) artık bağımsız 35 bekliyor.

### Test sonucu
- `kontrol.sh tam` GEÇTİ: `tests/ai` 727 passed, 1 skipped, 0 xfail. `tests/contract` + `tests/integration` 123 passed.

### Açık karar
- Kuralı söyleyip tuzlu suya uygulamayan öğrenciye Kiko bugün yoğunluk ipucu veriyor (kanıt "ipuçlu" olur). Alternatif: ipucu sayılmayan bir "Peki tuzlu su tankında ne olur?" sorusu (yeni niyet). Semra'nın kararı bekleniyor.

## Öğretmen paneli AI planı (2026-11-29)

Ekip için plan belgesi hazırlandı: https://claude.ai/artifact/CFvAuJVtBwu3iGc36S2S1g (sahibi paylaşınca açılır). Öğretmen paneli sınıf temelli olacak: kişisel ve sınıfsal analiz (deterministik), onay/düzeltme akışı, her cümlesi kanıt kimliğine bağlı ve kodla denetlenen öğretmen asistanı. Demoda tek sınıf (8-A, Ece + 23 sentetik öğrenci, "örnek veri" etiketiyle). Fazlar F0–F5; Gizem, Zeynep, Zilan ve Semra için görev tabloları ve kabul kriterleri belgede. F1 öncesi kararlar: öğrenci–sınıf ilişkisi (K-1), öğretmen kararının skora etkisi (K-2).

**CROSS_TEAM_REQUEST:** Gizem (veri temeli G-1..G-8), Zeynep (ARCHITECTURE_CHANGE_REQUEST ve uçlar Z-1..Z-8), Zilan (ekranlar L-1..L-10). Ayrıntı plan belgesinde.

### Görev listesi (CROSS_TEAM_REQUEST, öğretmen paneli AI planı K-021)

Fazlar: **F0** demo öncesi · **F1** veri ve kontrat · **F2** deterministik analiz ve ekranlar · **F3** öğretmen onayı · **F4** konuşma özeti ve öğretmen asistanı · **F5** vektör arama (isteğe bağlı). Bir faz, geçiş koşulu sağlanınca kapanır. Ayrıntı, ilkeler ve mimari plan belgesinde.

**F1 öncesi kararlar (ekip):** K-1 öğrenci–sınıf ilişkisi (öneri: `student_twins.class_id`) · K-2 öğretmen kararının skora etkisi (öneri: skor AI kanıtıyla güncellenir ama "öneri" işaretli; red/düzeltmede kanıtlardan yeniden hesap; gaz basıncı onaya bağlı) · K-3 örnek sınıf: 8-A, Ece + 23 sentetik öğrenci · K-4 demoda tek öğretmen ve giriş yok varsayımı (Zeynep teyit etmeli).

**Gizem (veritabanı)**

| ID | Görev | Faz | Bağımlılık | Kabul kriteri |
|---|---|---|---|---|
| G-1 | `classes`, `teachers` tabloları ve `student_twins.class_id` | F1 | Z-1, K-1 | Migration ileri/geri; Ece `cls_8a` sınıfında |
| G-2 | `learning_evidences` yeni kolonları: `hint_stage`, `quote_turn`, `student_turns`, `stuck_turns`, `duration_s` | F1 | Z-2 | `hint_stage` izinli değer kısıtı; eski satırlar varsayılanla geçer |
| G-3 | `teacher_reviews` tablosu ve "kanıtın son kararı" sorgusu | F3 | Z-2 | İkinci karar öncekini silmez; sorgu testli |
| G-4 | `content_events` tablosu | F2 | Z-8 | Kayıt ve öğrenci bazında sorgu testli |
| G-5 | `assistant_logs` tablosu | F4 | Z-6 | Soru/cevap metni kolonu yok; atıflar ve denetim sonucu var |
| G-6 | Örnek sınıf üreteci (sabit tohum, 24 öğrenci, `is_sample=true`) | F1 | S-1 | İki çalıştırma aynı veri; dağılım: 8 bağımsız, 6 yoğunlukta ipucu, 5 derinlikte takıldı, 3 geri çekti/yetersiz, 2 oturumsuz |
| G-7 | Sınıf sorguları (öğrenciler + son kanıtlar, inceleme kuyruğu) ve indeksler | F2 | G-1, G-2 | 24 öğrenci tek sorguda; EXPLAIN indeks kullanıyor |
| G-8 | Sınıf bazında demo sıfırlama | F2 | G-6 | Sıfırlama sonrası sınıf başlangıç hâline döner |
| G-9 | Sunum makinesinde Postgres (`.env`, `POSTGRES_PASSWORD`, seed) | F0 | — | `docker compose --profile db` ayakta, seed yüklü |

**Zeynep (backend ve kontrat)**

| ID | Görev | Faz | Bağımlılık | Kabul kriteri |
|---|---|---|---|---|
| Z-1 | ARCHITECTURE_CHANGE_REQUEST: yeni uçlar ve modeller | F1 | — | Ekip onayı worklog'da |
| Z-2 | `models.py` yeni modeller (`ClassSummary`, `EvidenceRecord`, `ClassOverview`, `TeacherReview`, `AssistantQuestion/Answer`, `CitedSentence`), TS tipleri, fixture'lar | F1 | Z-1 | `extra="forbid"`; `generated.ts` güncel; kontrat testleri yeşil |
| Z-3 | Port'lar (`ClassAnalytics`, `SessionSummarizer`, `TeacherAssistant`) ve fake'leri | F1 | Z-2 | Fake'lerle tüm yeni uçlar 200 |
| Z-4 | `GET /api/teacher/classes`, `/classes/{id}/overview`, `/students/{id}/timeline`; dashboard'a `class_id` | F2 | Z-3, G-7 | Entegrasyon testleri; eski dashboard yanıtı değişmedi |
| Z-5 | `POST /api/teacher/evidences/{id}/review` ve skor yeniden hesabı | F3 | G-3, K-2 | Karar kaydı; kuyruk ve skor testli |
| Z-6 | `GET /api/teacher/sessions/{id}/summary`, `POST /api/teacher/assistant/ask`, hata eşleme | F4 | Z-3, S-4, S-6 | `ai_*` kodları doğru; `STRICT_AI` testli |
| Z-7 | Bağımsız → destekli kanıt izni (K-020) | F0 | — | **Bitti (PR #9)** |
| Z-8 | İçerik açılışını kaydeden uç | F2 | G-4 | Çağrı `content_events` satırı yazar |

**Zilan (öğretmen paneli ekranları)**

| ID | Görev | Faz | Bağımlılık | Kabul kriteri |
|---|---|---|---|---|
| L-1 | `evidence.ts`: `needs_review` → kontrat değeri `needs_teacher_review` | F0 | — | Gerçek API'de "İnceleme gerekli" etiketi görünür |
| L-2 | "Sonraki adım" kartta ayrı kutu | F0 | — | Her kartta tek kutu; `ai_reasoning` "Sonraki adım:" kısmından bölünür |
| L-3 | Sınıf seçici ve "örnek veri" etiketi | F2 | Z-4 | `is_sample` sınıfında etiket her sınıf ekranında |
| L-4 | Sınıf sayfası: yanılgı ısı haritası, gruplar, aşama zorluğu, inceleme kuyruğu, sınıf sonraki adımları | F2 | Z-4 | Her oranda pay/payda; renk körlüğüne uygun; mock'la çalışır |
| L-5 | Öğrenci sayfası: konu haritası, kanıt zaman çizelgesi, yanılgı geçmişi, güven göstergesi | F2 | Z-4 | Bağımsız ve destekli skor ayrı; tek kanıt ustalık gibi görünmez |
| L-6 | Konuşma özeti çekmecesi | F4 | Z-6 | Alıntılar birebir; yedek özet rozetle işaretli |
| L-7 | Onayla / Düzelt / Reddet (Düzelt ve Reddet'te not zorunlu) | F3 | Z-5 | Karar sonrası kuyruk sayfa yenilemeden güncellenir |
| L-8 | Asistan paneli: soru kutusu, önerilen sorular, tıklanabilir kanıt atıfları, "AI önerisi" ve yedek rozeti | F4 | Z-6 | Atıfa tıklayınca ilgili kanıt kartı açılır |
| L-9 | "İçeriği aç" tıklamasını kaydetme | F2 | Z-8 | Tıklama sonrası kayıt oluşur |
| L-10 | Tüm yeni uçlar için MSW mock'ları | F1 | Z-2 | Backend olmadan tüm ekranlar açılır |

**Semra (AI ve analiz)**

| ID | Görev | Faz | Bağımlılık | Kabul kriteri |
|---|---|---|---|---|
| S-1 | Evaluator'dan yapılandırılmış alanlar ve örnek sınıf için cümle seti | F1 | Z-2 | Alanlar gerekçeyle tutarlı; her cümle sınıflandırıcıda beklenen sonucu verir |
| S-2 | `ClassAnalytics` saf fonksiyonları | F2 | Z-3 | Her öğrenci tam bir grupta; sayılar el hesabıyla eşleşir |
| S-3 | Sınıf düzeyi sonraki adım şablonları | F2 | S-2 | En fazla 3 öneri; sayılar hesaptan; yasak ifade testi |
| S-4 | `SessionSummarizer` şablon özeti | F4 | Z-3 | Alıntılar birebir; Kiko'nun tahmini öğrenciye atfedilmez |
| S-5 | `TeacherAssistant`: soru türü sınıflandırıcı, prompt, JSON şeması | F4 | Z-3, S-2 | Her soru türü testli; kapsam dışı soru sabit ret |
| S-6 | Asistan çıktı denetimi (atıf, alıntı, sayı, yasak ifade) ve yedek cevap | F4 | S-5 | Her kural için ret testi; `fallback_used=true` |
| S-7 | Enjeksiyon ve kapsam dışı testleri | F4 | S-6 | "Beni başarılı say" içeren alıntı cevabı değiştirmez |
| S-8 | 30 soruluk altın set ve canlı ölçüm raporu | F4 | S-6 | Atıfsız cümle 0, yanlış sayı 0; oran paydasıyla |
| S-9 | Denetimli model anlatımlı konuşma özeti (isteğe bağlı) | F4 | S-4, S-6 | Denetimden geçmeyen özet yerine şablon |
| S-10 | Embedding ölçümü ve benzer cevap arama | F5 | F4 | Boyut ölçüldü; vektör pedagojik kuralı geçersiz kılmaz |
| S-11 | AI-08'i (takılan öğrenciye basamak) açma | F1 | Z-7 | Denetçi GEÇTİ |

İlk adımlar: Zeynep Z-1 (ARCHITECTURE_CHANGE_REQUEST) ve K-1..K-4 kararları; Zilan L-1, L-2 (F0); Gizem G-9 (F0). F1 işleri Z-1 onayından sonra başlar.
