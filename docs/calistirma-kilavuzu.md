# Kiko — çalıştırma kılavuzu (demo)

Sahibi: Zeynep (E4.2, E4.4). Sunum makinesi: Semra'nın Mac'i. Komutlar repo kökünde çalıştırılır.
Windows'ta farklı olan satırlar ayrıca yazılı.

## 1. Kurulum (tek komut)

```bash
cp .env.example .env                       # POSTGRES_PASSWORD'e harf/rakamdan bir şifre yaz
ollama serve & ollama pull qwen3:8b        # canlı model; modelsiz yedek için 3. bölüme bak
ollama pull bge-m3                         # isteğe bağlı: öğretmen asistanının kanıt araması (yoksa kelime eşleşmesi)
lsof -i :8000 -i :8080 -i :5433            # boş olmalı (Windows: netstat -ano | findstr ":8000 :8080 :5433")
docker compose up --build -d --wait        # web + api + postgres; migrate + seed + model ısınması kendiliğinden
```

Tarayıcı: **http://localhost:8080** (web container'ı; `/api` aynı adresten API'ye iletilir, CORS ayarı gerekmez).

### Geliştirme modu (isteğe bağlı, Vite ile)

```bash
cd apps/web && npm ci
VITE_USE_MOCK=false VITE_API_BASE_URL=http://127.0.0.1:8000 VITE_CHAT_TIMEOUT_MS=25000 npm run dev -- --port 5173
```

Windows (PowerShell) son satır:
`$env:VITE_USE_MOCK="false"; $env:VITE_API_BASE_URL="http://127.0.0.1:8000"; $env:VITE_CHAT_TIMEOUT_MS="25000"; npm run dev -- --port 5173`
Bu modda tarayıcı http://localhost:5173 ve API'nin CORS listesi devrede (aşağıda). Node ≥ 22.19 gerekir (birim testleri için).

> **Şifre uyarısı:** compose proje adı sabit (`kiko`), yani bu makinedeki her klon **aynı veritabanı volume'unu** kullanır.
> Volume ilk oluşturulduğundaki `POSTGRES_PASSWORD` kalıcıdır. `.env`'de farklı bir şifre varsa API açılmaz ve
> `docker compose logs api` içinde `password authentication failed` görünür. Çözüm: ilk şifreyi kullan ya da
> eski demo verisi gerekmiyorsa `docker compose down -v && docker compose up --build -d --wait` (veri silinir, seed yeniden yüklenir).
> Temiz klonla denendi (E4.5): bu adım dışında kılavuz olduğu gibi çalıştı.

## 2. Kontrol

```bash
curl -s http://127.0.0.1:8000/api/health
```

Beklenen: `"database":"ok"`. `"ai"`: `ok` (model hazır) · `degraded` (model yok, yedek cevaplar devrede) · `mock` (MOCK_MODE).

- **Port ve CORS (E4.4):** Docker web'i (8080) CORS'a takılmaz. Geliştirme modunda API yalnız `CORS_ORIGINS`'teki adreslere izin verir; varsayılan `http://localhost:5173,http://127.0.0.1:5173`.
  Web başka portta açılırsa (8000 ya da 5173 doluysa) `.env`'de `CORS_ORIGINS`'i o porta göre değiştir ve `docker compose up -d` ile API'yi yeniden başlat.
  8000 doluysa başka bir proje çalışıyordur: onu kapat (API portu compose'ta sabit).
- **Model ısınması:** soğuk açılış 40–99 sn sürebilir. `docker compose logs api | grep warmup` → `warmup ok` görünene kadar ilk Kiko cevabı yedekten gelebilir.
- **Demo reset:** `curl -s -X POST http://127.0.0.1:8000/api/demo/reset -H "Content-Type: application/json" -d "{}"` → Ece 35, kanıt 0, OYSS verisi silinir.

## 3. Plan B: model olmadan

`.env`'de `MOCK_MODE=true`, sonra `docker compose up -d`. Model hiç çağrılmaz; Kiko kurallı cevaplarla konuşur, Ece 35 → 70 olur, kanıt panelde görünür.
`/api/health` → `"ai":"mock"`.

## 4. Bilinmesi gerekenler

- **Kalıcılık:** Ece'nin skoru ve Kiko kanıtları Postgres'te; `docker compose restart api` sonrası durur.
  **OYSS verisi** (yüklenen Excel sonuçları, "Yeni öğrenci ekle" ile eklenenler) şimdilik **bellekte**: API yeniden başlarsa gider.
  Provadan sonra API'yi yeniden başlatma ya da dosyaları yeniden yükle.
- **OYSS sentetik dosyaları:** sınıf `cls_8a`. Örnek raporlar `tests/integration/oyss_reports.py` ile üretilir; isimler uydurmadır.
  Gerçek öğrenci dosyası yüklenmez (giriş yetkisi yok).
- **Aynı görev ikinci kez** çözülürse bağımsız skor artmaz; kanıt "öğretmen incelemesi" olarak düşer (K-027). Yeniden göstermek için demo reset.
- **Veritabanı şifresi:** `.env` repoya girmez. Şifre uyarısı yukarıda (1. bölüm).
- **Temiz imaj (E4.3):** sunumdan önce `git status` temizken `docker compose build --no-cache api`; derlenen commit SHA'sı worklog'a.
