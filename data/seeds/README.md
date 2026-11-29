# İçerik seçimi ve öneri algoritması

Sahibi: Gizem (Database & Data). Durum: **öneri**; ekip onayı bekliyor.

## Bugünkü durum

- 24 içerik gerçek kaynak adresi taşır; Gizem inceleyip onayladı (2026-11-28).
- İçerik süresi tutulmuyor (ölçülmediği için kontrat v2 ile kaldırıldı).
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
- Altyazılı veya etkileşimli.

Denge: her konu ve yanılgı için mümkünse farklı türler (video, simülasyon, deney, okuma, quiz).

## Onay akışı

1. Aday `dogrulama_listesi.csv`'ye yazılır.
2. İnsan açıp inceler: `uygun_mu`, `dogrulama_tarihi`.
3. Yalnız onaylananlar seed'e işlenir: `url_verified_on` dolu, `needs_human_review=false`.
4. Bağlantılar demo öncesi ve düzenli olarak yeniden kontrol edilir. Araç yalnız erişilebilirliği söyler, uygunluğu değil.

Not: kontrat fixture'ları örnek veridir; seed ile birebir aynı olmak zorunda değildir.

## Mevcut öneri algoritması (`services/api/app/recommender.py`)

Yalnız istenen konu aday olur. Puan: taban 10, aktif yanılgı eşleşmesi 50, zorluk uyumu 25, deneyerek öğrenme formatı (simülasyon/deney) 15. Yanılgıyı hedefleyen içerik hedeflemeyenin önüne geçer.

Güçlü yanı: açıklanabilir, aynı girdiye aynı sonuç ve yalnız ölçülmüş veriye dayanır.

## Zayıflıklar ve öneriler (öncelik sırasıyla)

| # | Zayıflık | Öneri | Sahip |
|---|---|---|---|
| 1 | Onaylanmamış içerik de önerilebiliyor | `list_by_topic` yalnız onaylıları döndürsün. **İçerikler onaylanmadan açılırsa demo boş kalır.** | Gizem |
| 2 | Bozuk bağlantı elenmiyor | `last_checked_at` ve bağlantı durumu saklansın, bozuklar elensin | Gizem |
| 3 | Kalite sinyali yok | Öğretmen onayı/puanı alanı ve puana katkısı | Gizem + Zeynep |
| 4 | Aynı içerik tekrar önerilebiliyor | Görülen içerikler kaydedilsin | Gizem + Zeynep |
| 5 | İlk öneriler tek türden olabilir | Tür çeşitliliği kuralı | Zeynep |
| 6 | Alt beceri ayrımı yok ("birleşik kaplarda takıldı") | İçerik parçaları (alt beceri, başlangıç saniyesi, `?t=`) | Sonraya: Gizem, Semra, Zeynep |

1–5 yeni migration (`0003` ve sonrası) ve bazıları kontrat değişikliği gerektirir; `0001` değiştirilmez. 6 bilinçli olarak ertelendi.

## Sınıf ve örnek öğrenciler

- `classes.json`: 8-A ve Ece'nin tam adı. `outcome_topics.json`: kazanım metni → konu. İkisi de varsayılan seed ile yüklenir.
- `sample_class.json`: 23 sentetik sınıf arkadaşı; adlar `tests/integration/oyss_reports.py` ile aynıdır. Yalnız `python -m app.db.seed --sample-class` ile yüklenir ve `is_sample=true` işaretlenir.
- Tüm adlar uydurmadır; gerçek öğrenci verisi eklenmez.
