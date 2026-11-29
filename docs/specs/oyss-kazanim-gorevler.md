# OYSS kazanım sonucu yükleme: görev kuyrukları

Ürün kuralları: `docs/specs/oyss-kazanim-spec.md`. Bu dosya AGENTS.md §8 biçimindedir; agent'lar AGENTS.md'yi
değiştiremediği için görevleri ekipten biri oraya elle ekler (karar OYSS-K6).

Sahiplik AGENTS.md §5'e göredir; başka alanda hata görülürse worklog'a CROSS_TEAM_REQUEST yazılır.

**Öğretmen paneli AI planına (K-021, `docs/worklogs/semra.md`) bağlıdır.** Sınıf modeli (G-1), örnek sınıf (G-6),
sınıf sayfası (L-4) ve öğretmen onay bileşeni (L-7) oradan gelir; burada tekrar yapılmaz. Kontrat değişikliği
K-021'in ARCHITECTURE_CHANGE_REQUEST'i (Z-1) ile tek istekte sunulur.

## Dilimler (OYSS-K10: demoya yetişecek)

| Dilim | İçerik | Görevler |
|---|---|---|
| **Demo** | Yükleme ve onay, öğrenci kazanım profili, sınıf kazanım özeti (öneri metniyle), "Yeni öğrenci ekle" | ZEYNEP-BE-06, 07, 08, 09, 11 · GIZEM-DB-06, 07 · ZILAN-GAM-07, 08, 09, 11 · ZEYNEP-BE-10 (demo akışı) |
| **Demo sonrası** | Öneriyi atamaya çevirme, öğrencide görünmesi, atamayla Kiko görevi, L-7 onay bileşeni | ZEYNEP-BE-12 · ZILAN-GAM-10 · SEMRA-AI-10 |

Sıra (demo): ZEYNEP-BE-06 (kontrat) ve GIZEM-DB-06'nın sınıf/ad kısmı önce. Sonra Zilan mock'larla, Gizem
tablolarla, Zeynep okuyucuyla birbirini beklemeden ilerler. Demo dilimi K-021'den yalnız G-1 (sınıf + `class_id`)
ve G-6'nın **öğrenci listesi** kısmına bağlıdır; G-6'nın Kiko oturumu dağılımı ve L-4'ün diğer bölümleri beklenmez.

Ortak test verisi: 8-A · Fen Bilimleri · 2026-2027 1. Dönem 1. Ortak Sınav · G-6 örnek sınıfı (24 kişi, Ece dahil),
20 sentetik OYS raporu (4 öğrenci sınava girmedi). Üretim betiği Zeynep'te; GIZEM-DB-07 repoya alır.

## Zeynep — Backend & Integration

### ZEYNEP-BE-06 — Kontrat (OYSS) [Demo]
Amaç: Diğer üç kişinin mock'la başlayabilmesi için modelleri ve endpoint'leri sabitle.

Yapılacaklar:
- `docs/worklogs/zeynep.md`'ye `ARCHITECTURE_CHANGE_REQUEST`: OYSS uçları ve modelleri, K-021 Z-1 ile tek istekte; ekip onayından sonra uygula.
- `app/models.py`: önizleme (dosya satırı, eşleşme, atlanan sorular, uyarılar, sha256), sınav, kazanım sonucu,
  sınıf özeti (`top_struggles` dahil), öneri, öğrenci oluşturma isteği; atama modeli (demo sonrası uç için şimdiden).
  Sınıf kimliği K-021'deki `class_id`. Mevcut alanlar, `StudentTwin.name` dahil, değişmez.
- Endpoint'ler: önizleme (çoklu dosya), onay (dosyalar yeniden gönderilir), öğrenci kazanımları, sınıf özeti
  (`/classes/{id}` altında, Z-4 ile aynı yol ailesi), öğrenci oluşturma.
- `GET /api/teacher/dashboard` davranışı yazılı: `student_id` yoksa tüm öğrenciler; kanıtlar tek sorguda (öğrenci başına sorgu yok).
- OpenAPI, fixture'lar ve generated TypeScript yeniden üretilir; sürüm K-021 kontratıyla birlikte artar.

Kabul kriterleri:
- `extra=forbid` yeni modellerde de aktif; oranlar 0..1, eşik 0..100, puanlar ≥ 0.
- Fixture'lar sentetik test verisinin beklenen sonucunu taşır (sıvı basıncı %35, 20 öğrencinin 12'si eşik altında).
- Mevcut 123 backend testi değişmeden geçiyor.

### ZEYNEP-BE-07 — Excel okuyucu ve önizleme [Demo]
Amaç: MEB OYS raporlarını okuyup hiçbir şey saklamadan önizleme döndür.

Yapılacaklar:
- Etiket arayarak okuma ("Öğrenci Adı", "Ders", "Sınav", "Toplam Puan", "Soru No", "TOPLAM").
- Yalnız `.xlsx`; tür içerikten kontrol, dosya boyutu, sayfa ve satır sınırı.
- Zip bombasına karşı: açmadan önce zip içindeki dosyaların toplam açılmış boyutu ve sıkıştırma oranı sınırı.
- `defusedxml` bağımlılığı (openpyxl kuruluysa XML'i onunla ayrıştırır).
- Boş ya da sayı olmayan puanı atla; TOPLAM satırını soru sayma; satır toplamı ≠ "Toplam Puan" ise uyarı.
- "(Asıl)" ve "(Mazeret)" aynı sınav. Tam adla (`full_name`) eşleştirme; eşleşmeyen dosya "eşleşmedi" olarak döner.
- Her dosyanın sha256'sı önizlemede döner (onayda karşılaştırma için).

Kabul kriterleri:
- 20 sentetik dosyanın önizlemesi doğru: 16 numarada 6. soru atlanmış, 18 numara aynı sınava bağlanmış.
- CSV, PDF ve `.xlsm` dosyaları kendi satırında `unreadable` olarak işaretleniyor, kaydedilmiyor; çoklu yüklemede
  diğer dosyalar etkilenmiyor. MEB raporundaki genel `bin → macroEnabled` tanımı makro sayılmıyor (gerçek dosyada var).
- Açılmış boyutu sınırı aşan sentetik zip ve dış varlık (XXE) içeren XML testle reddediliyor.
- Hiçbir şey kaydedilmiyor; loglarda öğrenci adı yok.

### ZEYNEP-BE-08 — Onay ve öğrenci kazanım hesabı [Demo]
Amaç: Öğretmen onayıyla sonuçları kaydet; istemciye güvenme, aynı sonucu iki kez sayma.

Yapılacaklar:
- Onayda dosyalar yeniden gönderilir; sunucu yeniden okur, sha256'yı önizlemedekiyle karşılaştırır (farklıysa 409).
  İstemciden puan alınmaz.
- Kazanım oranı = aynı kazanımdaki puanlar toplamı / maksimumlar toplamı; soru sayısı saklanır.
- Aynı dosya (sha256) → yeni kayıt yok. Öğrencinin o sınav sonucu zaten varsa (düzeltilmiş dosya, Asıl + Mazeret,
  aynı onayda bile) satır "zaten var" diye reddedilir, eski kayıt değişmez.
- Sınav sonucu `topic_mastery` ve yanılgı etiketlerini değiştirmez.

Kabul kriterleri:
- Ece: mevsimler 25/35 (2 soru), sıvı basıncı 4/15.
- Aynı dosya ikinci kez yüklenince 0 yeni kayıt; aynı öğrencinin ikinci dosyası "zaten var".
- Önizlemeden sonra değiştirilen dosya onayda reddediliyor.
- Onaydan sonra Ece'nin Kiko bağımsız skoru 35'te kalıyor.

### ZEYNEP-BE-09 — Sınıf özeti ve öneri [Demo]
Amaç: Sınıfın zorlandığı kazanımları ve öğretmene öneriyi üret (atama demo sonrası, BE-12).

Yapılacaklar:
- Kazanım başına ortalama, veri olan öğrenci, eşik altı öğrenci; eşik parametresi (varsayılan %50).
- En çok zorlanılan kazanım sıralaması (eşik altı oranı → ortalama → kayıp puan), en az 5 öğrenci şartı.
- Öneri: eşik altı oranı ≥ %40 ise "Sınıfla tekrar", değilse "Bu öğrencilere çalışma"; gerekçe sayılarla.
  Her istekte yeniden hesaplanır, saklanmaz.
- Kazanım → konu: GIZEM-DB-06'nın eşleme tablosundan (öneri yanında konu bilgisi; atama BE-12'de).

Kabul kriterleri:
- Sentetik veride: sıvı basıncı en çok zorlanılan (%35, 12/20 → Sınıfla tekrar); gaz basıncı 2/19 → Bu öğrencilere çalışma.
- Sonucu yüklenmeyen 4 öğrenci hesaba katılmıyor; kapsama "24 öğrencinin 20'si".
- Öneri metinlerinde "yanılgı", "teşhis", "başarısız" geçmediğini kontrol eden test var (metinler backend'de üretilir).

### ZEYNEP-BE-11 — Öğrenci oluşturma [Demo]
Amaç: "Yeni öğrenci ekle" ile sınıfa öğrenci eklenebilsin (OYSS-K11).

Yapılacaklar:
- `POST /api/students`: ad soyad (`full_name`), `class_id`; `student_id` sunucuda üretilir (`stu_` + rastgele).
- Başlangıç durumu OYSS-K8: üç konu `foggy`, skorlar 0, yanılgı etiketi yok; Kiko enerjisi 50, bölge `bataklik_gecidi`,
  ruh hâli `curious`; `name` = ad soyadın son kelimesi hariç kısmı.
- Aynı sınıfta aynı tam adla öğrenci varsa 409.

Kabul kriterleri:
- Oluşturulan öğrenci `GET /api/twin/{id}` ile kontrata uygun dönüyor.
- Ardından yüklenen OYS raporu bu öğrenciyle eşleşiyor.
- Demo reset bu öğrenciyi siliyor.

### ZEYNEP-BE-10 — Uçtan uca OYSS akışı [Demo]
Test senaryosu: örnek sınıf yüklü → sentetik Excel'ler → önizleme → onay → öğrenci profili → sınıf özeti →
aynı dosyalar tekrar yüklenince 0 yeni kayıt → "Yeni öğrenci ekle" + rapor → demo reset → başlangıç hâli.

Kabul kriterleri:
- Tek komutla çalışıyor; bellek ve Postgres deposunda geçiyor.
- `docs/worklogs/zeynep.md` güncel.

### ZEYNEP-BE-12 — Öneriden atama [Demo sonrası]
Yapılacaklar:
- Atama endpoint'i: Kiko görevi yalnız `sivi_basinci`'na eşlenen kazanımda (senaryo `independent`), içerik yalnız
  basınç konularına eşlenen kazanımlarda. Atama Kiko'ya sınav verisi geçirmez.
- Öğretmen onayı K-021'in onay akışını kullanır (aynı bileşen, L-7).

Kabul kriterleri:
- Eşleme tablosunda olmayan kazanım için Kiko görevi ataması 422.
- Atama, öğrencinin görev listesinde dönüyor.

## Gizem — Database & Data

### GIZEM-DB-06 — OYSS tabloları ve repository'ler [Demo]
Amaç: Sınav sonuçlarını kalıcı ve tekrar-güvenli sakla.
Bağımlılık: K-021 G-1 (`classes`, `student_twins.class_id`); ayrı sınıf tablosu açılmaz.

Tablolar ve alanlar:
- `student_twins.full_name` (veritabanı alanı; kontrattaki `StudentTwin.name` değişmez). Ece'nin tam adı G-6 ile belirlenir.
- `exams` (`class_id`'ye bağlı; benzersiz: eğitim yılı, ders, sınav adı, sınıf), `exam_imports` (dosya sha256 benzersiz),
  `exam_question_results` ((öğrenci, sınav, soru no) benzersiz; `max_score > 0`, `0 <= score <= max_score`, NUMERIC).
- `outcome_topic_map` (normalize edilmiş kazanım metni → `Topic`): ilk sürümde 8. sınıf Fen basınç kazanımları seed'den.
- `assignments` tablosu demo sonrası (BE-12 ile).
- Öğrenci oluşturma repository metodu (BE-11).
- Örnek sınıf ayrı komutla yüklenir (ör. `python -m app.db.seed --sample-class`); varsayılan seed ve testleri tek öğrenciyle kalır.

Kabul kriterleri:
- Migration sıfırdan çalışıyor ve geri alınabiliyor; numara K-021 migration'ıyla hangisi önce merge edilirse ona göre.
- Onay transaction'ı yarıda kalırsa hiçbir sonuç kalıcılaşmıyor.
- Memory ve Postgres repository aynı interface'i uyguluyor.
- Demo reset sınıfın tüm OYSS verisini ve "Yeni öğrenci ekle" ile oluşturulan öğrencileri tek transaction'da siliyor
  (K-021 G-8 ile aynı transaction); reset sonrası aynı dosyalar yeniden yüklenebiliyor.

### GIZEM-DB-07 — OYS fixture'ları (G-6 örnek sınıfıyla) [Demo]
Ayrı sentetik sınıf yok: K-021 G-6 örnek sınıfı (8-A, 24 kişi, Ece dahil) kullanılır.

Yapılacaklar:
- 20 sentetik OYS raporunu G-6'daki tam adlarla yeniden üret (Zeynep'in betiği, sabit tohum) ve `tests/` altına fixture olarak al.
- Sıvı basıncı en zayıf kazanım kalsın (beklenen değerler BE-09 kabul kriterlerinde).

Kabul kriterleri:
- Raporlardaki 20 ad G-6 sınıfının `full_name`'leriyle birebir eşleşiyor; 4 öğrencinin dosyası yok.
- Gerçek öğrenci verisi içeren dosya repoda yok.

## Zilan — Gamification & Frontend

### ZILAN-GAM-07 — Excel yükleme ve onay ekranı [Demo]
Amaç: Öğretmen OYS raporlarını yükleyip önizlesin ve onaylasın.

Yapılacaklar:
- Öğretmen menüsüne "Sınav Sonuçları" sekmesi.
- Ortak `ExcelUpload` bileşeni (tek ya da çok dosya); "Yeni öğrenci ekle" formunda da kullanılır (GAM-11).
- Önizleme listesi: eşleşme, atlanan soru, uyarı, "zaten var"; satırı çıkarma; "Onayla ve kaydet" (dosyalar yeniden gönderilir).

Kabul kriterleri:
- Excel dışı dosya seçilince "Yalnızca Excel (.xlsx) yükleyebilirsiniz".
- Aynı dosya tekrar yüklenince "daha önce yüklendi" mesajı.
- Mock ve gerçek API aynı TypeScript tipini kullanıyor.

### ZILAN-GAM-08 — Öğrenci kazanım profili [Demo]
Kabul kriterleri:
- "Sınav Kazanımları" Kiko skorlarından ayrı; her satırda kazanım, puan, oran, soru sayısı.
- "Sınav sonuçları Kiko ustalık skorunu değiştirmez; tek sınav kesin teşhis değildir." notu görünüyor.

### ZILAN-GAM-09 — Sınıf sayfasında OYS bölümü [Demo]
Ayrı ekran değil: K-021'in sınıf sayfasında (L-4) Kiko kanıtlarının yanında "Sınav Kazanımları" bölümü.
L-4 demo için hazır değilse sınıf sayfası bu bölümle açılır; diğer bölümler sonra eklenir (ikinci bir sınıf ekranı yapılmaz).

Kabul kriterleri:
- Kapsama satırı, "En çok zorlanılan kazanım" kartı, eşik ayarı, en zayıftan güçlüye liste.
- Öneri gerekçesiyle birlikte metin olarak görünüyor (atama düğmesi demo sonrası).
- Yeni onaydan sonra "Yeni analiz" rozeti çıkıyor (tarayıcıda tutulur), özet açılınca kalkıyor.
- Uzun kazanım metni kartta kısalıyor, tamamı ayrıntıda.

### ZILAN-GAM-11 — "Yeni öğrenci ekle" formu [Demo]
Yapılacaklar:
- Mevcut "Yeni öğrenci profili" taslağı ([StudentProfilesPage.tsx](../../apps/web/src/components/teacher/StudentProfilesPage.tsx))
  bu forma dönüşür; kontrat v2'de kaldırılan alanlar (dikkat süresi, format tercihi, güçlü/zayıf yön) çıkar.
- Alanlar: ad soyad, sınıf. İsteğe bağlı OYS raporu: alanlar dosyadan dolar; öğrenci oluşturulunca rapor GAM-07'nin onay akışıyla kaydedilir.

Kabul kriterleri:
- Excel olmadan da öğrenci eklenebiliyor.
- Aynı adla öğrenci varsa sunucunun 409 mesajı gösteriliyor.

### ZILAN-GAM-10 — Öğrencide atanan görev [Demo sonrası]
Kabul kriterleri:
- Öğrencinin "Görevlerim" sayfasında "Öğretmenin önerdi" etiketiyle görünüyor.
- Sınav oranı ve sınıf kıyası öğrenciye gösterilmiyor.
- Sınıf özetindeki öneri düğmeleri L-7 onay bileşeniyle atama oluşturuyor.

## Semra — AI & Simulation

### SEMRA-AI-10 — Atamayla başlayan Kiko görevi [Demo sonrası]
Amaç: Öğretmenin atadığı Kiko görevi mevcut Derin Deniz akışını kullansın.
(AI-08 ve AI-09 Semra'nın başka görevlerine ayrıldı.)

Kabul kriterleri:
- Atama Kiko'ya sınav verisi geçirmez (oturuma yalnız senaryo gider); bunu kontrol eden test var.
- Atamayla başlayan görev `independent` (öğretmen yalnız görevi seçer, ipucu vermez).
- Kiko metinlerinde "yanılgı", "teşhis", "başarısız" kontrolü (öneri metinlerinin testi ZEYNEP-BE-09'da).
- `docs/worklogs/semra.md` güncel.
