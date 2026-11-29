# Ses özelliğini Kiko'ya bağlama

## Arayüz (sahibi: Zilan) — hazır yama

`web-integration.patch`, `apps/web` için hazır değişikliktir:

- Kiko notlarının altında hoparlör / durdur simgesi (otomatik çalmaz). Yapay zekâ sesi olduğu yalnız simgenin açıklamasında yazar; sunumda ayrıca söylenmeli.
- `EvidenceComposer`'daki mikrofon butonu açılır; duyulan metin cevap kutusuna eklenir, **gönderilmez**.
- `VITE_SPEECH_URL` verilmezse arayüz bugünkü gibi davranır (mikrofon kapalı, "Dinle" yok).

Uygulama (repo kökünde):

```powershell
git apply services/speech/web-integration.patch
```

```powershell
$env:VITE_SPEECH_URL="http://localhost:8020"
```

Doğrulama (2026-11-29, yama uygulanmışken): `npm run build`, `tsc -b`, `oxlint` (değişen dosyalar) temiz; `vitest` 192 passed (ses açık ve kapalı). Chrome'da sahte mikrofonla: Dinle → `/tts` 200, kayıt → `/stt` 200 → metin kutuda. Playwright e2e testleri çalıştırılmadı.

Not: bu makinede Node 22.14 test paketleri için eski; testler yalnız geçici bir uyumluluk dosyasıyla çalıştı. Node 22.22.2+ veya 24 gerekir.

## Backend / dağıtım (sahibi: Zeynep)

- Servis API'den bağımsızdır (`localhost:8020`). Compose'a eklenecekse bir `Dockerfile` ve model önbelleği için volume gerekir; henüz yazılmadı.
- Farklı bir adresten sunulacaksa `CORS_ORIGINS` ayarlanmalı. Mikrofon yalnız `localhost` veya HTTPS'te çalışır.

## AI (sahibi: Semra)

- STT metni yazım hatası içerebilir ("devinliğe"). Sınıflandırıcının bu tür metinlere davranışı denenmeli.
