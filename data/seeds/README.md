# İçerik seçimi ve öneri algoritması

Sahibi: Gizem (Database & Data). Durum: **öneri**; ekip onayı bekliyor.

## Bugünkü durum

- 24 içerik gerçek kaynak adresi taşır; Gizem inceleyip onayladı (2026-11-28).
- **`duration_min` değerleri ölçülmedi** (eski yer tutucular); `duration_verified=false`. Gerçek süre gibi gösterilmemeli.
- `cnt_kati_07` ve `cnt_gaz_07` tek bir test değil, Wordwall liste sayfasıdır.
- 24 bir alt sınırdır (GIZEM-DB-03), seçim ölçütü değildir.

## Bir kaynak ne zaman kabul edilir?

Zorunlu (biri sağlanmazsa eklenmez):

1. Bağlantı açılıyor (`python -m app.db.check_links`).
2. Türkçe veya Türkçe arayüzlü.
3. 8. sınıf basınç ünitesinin bir kazanımıyla ilgili.
4. Bilimsel olarak doğru; yanılgıyı pekiştirmiyor.
5. Yaşa uygun; uygunsuz reklam veya üyelik zorunluluğu yok.
6. Bağlantı verme/gömme kullanım koşullarına uygun. İçerik kopyalanmaz.

Tercih (adaylar arasında sıralamak için):

- Belirli bir yanılgıyı hedefliyor.
- Kısa (Ece için ≤ 6 dk).
- Altyazılı veya etkileşimli.

Denge: her konu ve yanılgı için mümkünse farklı türler (video, simülasyon, deney, okuma, quiz).

## Onay akışı

1. Aday `dogrulama_listesi.csv`'ye yazılır.
2. İnsan açıp inceler: `uygun_mu`, `gercek_sure_dk`, `dogrulama_tarihi`.
3. Yalnız onaylananlar seed'e işlenir: `url_verified_on` dolu, `duration_verified=true`, `needs_human_review=false`.
4. Bağlantılar demo öncesi ve düzenli olarak yeniden kontrol edilir. Araç yalnız erişilebilirliği söyler, uygunluğu değil.

Not: `cnt_sivi_04`'ün konu ve yanılgı alanları kontrat fixture'ıyla aynıdır; fixture'ın başlık ve adresi örnektir.

## Süreler

`sure_dk` sentetik yer tutucudur. Gerçek süre için (`services/api` içinden):

```
python -m app.db.fetch_durations ../../data/seeds/dogrulama_listesi.csv
```

- Videolar: YouTube Data API v3. Google Cloud'da API etkinleştirilip anahtar `YOUTUBE_API_KEY` ortam değişkenine konur. Anahtar commit edilmez.
- Okuma yazıları: kelime sayısından tahmin (150 kelime/dk).
- Simülasyon 8, quiz 5, deney 10, okunamayan yazı 6 dk: format varsayılanı (`format_varsayilani`). Ölçüm değil, ekip varsayımıdır; seed'de `duration_verified=false` kalır.
- Diğer sitelerdeki videolar: elle.

Sonuç `otomatik_sure_dk` ve `sure_kaynagi` sütunlarına yazılır; onaylanan değer `gercek_sure_dk`'dır. Boş bırakılırsa seed'e işlerken otomatik değer kullanılır.

## Mevcut öneri algoritması (`services/api/app/recommender.py`)

Yalnız istenen konu aday olur. Puan: taban 10, aktif yanılgı eşleşmesi 45, format tercihi 20, dikkat süresine uyum 15, zorluk uyumu 10, aşan her dakika −1 (en fazla −10). Sıralama: puan, sonra süre (kısa önce), sonra ID. Süreye uyan aday varsa ilk sıraya o gelir.

Güçlü yanı: açıklanabilir ve aynı girdiye aynı sonuç.

## Zayıflıklar ve öneriler (öncelik sırasıyla)

| # | Zayıflık | Öneri | Sahip |
|---|---|---|---|
| 1 | Onaylanmamış içerik de önerilebiliyor | `list_by_topic` yalnız onaylıları döndürsün. **İçerikler onaylanmadan açılırsa demo boş kalır.** | Gizem |
| 2 | Bozuk bağlantı elenmiyor | `last_checked_at` ve bağlantı durumu saklansın, bozuklar elensin | Gizem |
| 3 | Kalite sinyali yok | Öğretmen onayı/puanı alanı ve puana katkısı | Gizem + Zeynep |
| 4 | Aynı içerik tekrar önerilebiliyor | Görülen içerikler kaydedilsin | Gizem + Zeynep |
| 5 | İlk öneriler tek türden olabilir | Tür çeşitliliği kuralı | Zeynep |
| 6 | Alt beceri ayrımı yok ("birleşik kaplarda takıldı") | İçerik parçaları (alt beceri, başlangıç saniyesi, `?t=`) | Sonraya: Gizem, Semra, Zeynep |

1–5 yeni migration (`0002`) ve bazıları kontrat değişikliği gerektirir; `0001` değiştirilmez. 6 bilinçli olarak ertelendi.
