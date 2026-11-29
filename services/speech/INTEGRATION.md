# Ses özelliğinin Kiko'ya bağlanması

## Arayüz (`apps/web`, alan Zilan'ın; Zilan'ın onayıyla bu dalda)

- Kiko notlarının altında hoparlör / durdur simgesi; otomatik çalmaz. Yapay zekâ sesi olduğu yalnız simgenin açıklamasında yazar, sunumda ayrıca söylenmeli.
- Cevap kutusundaki mikrofon: duyulan metin kutuya eklenir, **gönderilmez**.
- Ses yalnız `VITE_SPEECH_URL` verilince açılır; verilmezse arayüz eskisi gibidir.

## Backend / dağıtım (Zeynep)

- Servis API'den bağımsızdır (`localhost:8020`). Compose'a ve Docker arayüzüne (8080) **eklenmedi**: Dockerfile, model volume'u ve `VITE_SPEECH_URL` gerekir.
- Farklı adresten sunulacaksa `CORS_ORIGINS` ayarlanmalı. Mikrofon yalnız `localhost` veya HTTPS'te çalışır.

## AI (Semra)

- STT metni yazım hatası içerebilir ("devinliğe"). Sınıflandırıcının davranışı denenmeli.
