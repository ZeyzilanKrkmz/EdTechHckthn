# Kiko ses servisi (deneysel)

Durum: **mimari onayı bekliyor** (`docs/worklogs/gizem.md`). API, veritabanı ve compose'a bağlı değildir.

Hepsini birlikte başlatmak için: `powershell -ExecutionPolicy Bypass -File services\speech\start-demo.ps1 -EnvFile <kök .env>` (arayüz: http://localhost:5173).

## Kurulum (Python 3.12)

```powershell
python -m venv .venv-speech
.venv-speech\Scripts\pip install torch --index-url https://download.pytorch.org/whl/cpu
.venv-speech\Scripts\pip install -r services\speech\requirements.txt
```

## Çalıştırma

```powershell
.venv-speech\Scripts\python -m uvicorn app:build_app --factory --app-dir services\speech --port 8020
```

Deneme sayfası: http://localhost:8020 (mikrofon için `localhost` gerekir). İlk çalıştırmada modeller indirilir (TTS yaklaşık 34 MB, STT yaklaşık 1,6 GB).

| Uç | İstek | Cevap |
|---|---|---|
| `POST /tts` | `{"text": "..."}` (1–500 karakter) | `audio/wav` |
| `POST /stt` | `audio` dosyası (en çok 5 MB, 30 sn) | `{accepted, text, confidence, message}` |

Ayarlar: `STT_MODEL` (varsayılan `turbo`), `STT_MIN_CONFIDENCE` (0.6), `CORS_ORIGINS`.

## Kurallar ve sınırlar

- Metin ve kayıtlar saklanmaz, loglanmaz. Üretilen son 64 cümlenin sesi yalnız bellekte önbelleğe alınır.
- Duyulan metin **otomatik gönderilmez**; öğrenci kontrol eder.
- Güven düşükse veya bilinen uydurma kalıbı çıkarsa metin döndürülmez. Bu her yanlışı yakalamaz.
- STT işlemcide birkaç saniye sürer. Güven eşiği az sayıda kayıtla seçildi; ölçülmüş bir doğruluk değeri yoktur.
- Kimlik doğrulama yoktur; yalnız `127.0.0.1` üzerinde çalıştırın.
- Dinleyene sesin yapay zekâ ile üretildiği söylenmelidir.

Modeller: [EMA Lightning](https://huggingface.co/canberkkkkkk/ema-lightning) (Apache-2.0), faster-whisper `large-v3-turbo` (MIT).

## Test

```powershell
.venv-speech\Scripts\python -m pytest tests\speech
```
