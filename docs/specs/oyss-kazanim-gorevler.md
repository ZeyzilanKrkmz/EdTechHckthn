# OYSS kazanım sonucu yükleme: görev kuyrukları

Ürün kuralları: `docs/specs/oyss-kazanim-spec.md`. Bu dosya AGENTS.md §8 biçimindedir; agent'lar AGENTS.md'yi
değiştiremediği için görevleri ekipten biri oraya elle ekler (karar OYSS-K6).

Sıra: önce ZEYNEP-BE-06 (kontrat). O gelince Gizem, Zilan ve Semra mock'larla birbirini beklemeden ilerler.
Sahiplik AGENTS.md §5'e göredir; başka alanda hata görülürse worklog'a CROSS_TEAM_REQUEST yazılır.

**Öğretmen paneli AI planına (K-021, `docs/worklogs/semra.md`) bağlıdır.** Sınıf modeli (G-1), örnek sınıf (G-6),
sınıf sayfası (L-4) ve öğretmen onay bileşeni (L-7) oradan gelir; burada tekrar yapılmaz. Kontrat değişikliği
K-021'in ARCHITECTURE_CHANGE_REQUEST'i (Z-1) ile tek istekte sunulur.

Ortak test verisi: 8-A · Fen Bilimleri · 2026-2027 1. Dönem 1. Ortak Sınav · G-6 örnek sınıfı (24 kişi, Ece dahil),
20 sentetik OYS raporu (4 öğrenci sınava girmedi). Üretim betiği Zeynep'te; GIZEM-DB-07 repoya alır.

## Zeynep — Backend & Integration

### ZEYNEP-BE-06 — Kontrat v2.1 (OYSS)
Amaç: Diğer üç kişinin mock'la başlayabilmesi için modelleri ve endpoint'leri sabitle.

Yapılacaklar:
- K-021 Z-1 ARCHITECTURE_CHANGE_REQUEST'ine OYSS uçlarını ve modellerini ekle; ekip onayından sonra uygula.
- `app/models.py`: önizleme (dosya satırı, eşleşme, atlanan sorular, uyarılar), sınav, kazanım sonucu,
  sınıf özeti (`top_struggles` dahil), öneri, atama modelleri. Sınıf kimliği K-021'deki `class_id`. Mevcut alanlar değişmez.
- Endpoint'ler: önizleme (çoklu dosya yükleme), onay, öğrenci kazanımları, sınıf özeti (`/classes/{id}` altında,
  Z-4 ile aynı yol ailesi), atama oluşturma ve listeleme.
- OpenAPI, fixture'lar ve generated TypeScript yeniden üretilir; sürüm K-021 kontratıyla birlikte artar.

Kabul kriterleri:
- `extra=forbid` yeni modellerde de aktif; oranlar 0..1, eşik 0..100.
- Fixture'lar sentetik test verisinin beklenen sonucunu taşır (sıvı basıncı %35, 20 öğrencinin 12'si eşik altında).
- Mevcut 123 backend testi değişmeden geçiyor.

### ZEYNEP-BE-07 — Excel okuyucu ve önizleme
Amaç: MEB OYS raporlarını okuyup kaydetmeden önizleme döndür.

Yapılacaklar:
- Etiket arayarak okuma ("Öğrenci Adı", "Ders", "Sınav", "Toplam Puan", "Soru No", "TOPLAM").
- Yalnız `.xlsx`; tür içerikten kontrol, dosya boyutu, sayfa ve satır sınırı.
- Zip bombasına karşı: açmadan önce zip içindeki dosyaların toplam açılmış boyutu ve sıkıştırma oranı sınırı.
- `defusedxml` bağımlılığı (openpyxl kuruluysa XML'i onunla ayrıştırır).
- Boş ya da sayı olmayan puanı atla; TOPLAM satırını soru sayma; satır toplamı ≠ "Toplam Puan" ise uyarı.
- "(Asıl)" ve "(Mazeret)" aynı sınav. İsimle eşleştirme; eşleşmeyen dosya "eşleşmedi" olarak döner.

Kabul kriterleri:
- 20 sentetik dosyanın önizlemesi doğru: 16 numarada 6. soru atlanmış, 18 numara aynı sınava bağlanmış.
- CSV, PDF ve `.xlsm` 422 ile reddediliyor.
- Açılmış boyutu sınırı aşan sentetik zip ve dış varlık (XXE) içeren XML testle reddediliyor.
- Hiçbir şey kaydedilmiyor; loglarda öğrenci adı yok.

### ZEYNEP-BE-08 — Onay ve öğrenci kazanım hesabı
Amaç: Öğretmen onayıyla sonuçları kaydet, aynı dosyayı iki kez sayma.

Yapılacaklar:
- Kazanım oranı = aynı kazanımdaki puanlar toplamı / maksimumlar toplamı; soru sayısı saklanır.
- Dosya sha256 özeti ile tekrar kontrolü; (öğrenci, sınav, soru no) benzersiz.
- Sınav sonucu `topic_mastery` ve yanılgı etiketlerini değiştirmez.

Kabul kriterleri:
- Ece: mevsimler 25/35 (2 soru), sıvı basıncı 4/15.
- Aynı dosya ikinci kez yüklenince 0 yeni kayıt.
- Onaydan sonra Ece'nin Kiko bağımsız skoru 35'te kalıyor.

### ZEYNEP-BE-09 — Sınıf özeti, öneri ve atama
Amaç: Sınıfın zorlandığı kazanımları ve öğretmenin onaylayacağı öneriyi üret.

Yapılacaklar:
- Kazanım başına ortalama, veri olan öğrenci, eşik altı öğrenci; eşik parametresi (varsayılan %50).
- En çok zorlanılan kazanım sıralaması (eşik altı oranı → ortalama → kayıp puan), en az 5 öğrenci şartı.
- Öneri: eşik altı oranı ≥ %40 ise "Sınıfla tekrar", değilse "Bu öğrencilere çalışma"; gerekçe sayılarla.
- Kazanım → konu: GIZEM-DB-06'nın eşleme tablosundan; tabloda olmayan kazanımda yalnız "Sınıfla tekrar".
- Atama endpoint'i: Kiko görevi yalnız `sivi_basinci`'na eşlenen kazanımda (senaryo `independent`), içerik yalnız
  basınç konularına eşlenen kazanımlarda. Atama Kiko'ya sınav verisi geçirmez.
- Öğretmen onayı K-021'in onay akışını kullanır (aynı bileşen, L-7).

Kabul kriterleri:
- Sentetik veride: sıvı basıncı en çok zorlanılan (%35, 12/20 → Sınıfla tekrar); gaz basıncı 2/19 → Bu öğrencilere çalışma.
- Sonucu yüklenmeyen 4 öğrenci hesaba katılmıyor; kapsama "24 öğrencinin 20'si".
- Öneri metinlerinde "yanılgı", "teşhis", "başarısız" geçmediğini kontrol eden test var (metinler backend'de üretilir).
- Eşleme tablosunda olmayan kazanım için Kiko görevi ataması 422.

### ZEYNEP-BE-10 — Uçtan uca OYSS akışı
Test senaryosu: sentetik Excel'ler → önizleme → onay → öğrenci profili → sınıf özeti → öneri onayı → atama
öğrencinin görevlerinde → aynı dosyalar tekrar yüklenince 0 yeni kayıt → demo reset.

Kabul kriterleri:
- Tek komutla çalışıyor; bellek ve Postgres deposunda geçiyor.
- `docs/worklogs/zeynep.md` güncel.

## Gizem — Database & Data

### GIZEM-DB-06 — OYSS tabloları ve repository'ler
Amaç: Sınav sonuçlarını ve atamaları kalıcı ve tekrar-güvenli sakla.
Bağımlılık: K-021 G-1 (`classes`, `student_twins.class_id`); ayrı sınıf tablosu açılmaz.

Tablolar:
- `exams` (`class_id`'ye bağlı), `exam_imports` (dosya sha256 benzersiz),
  `exam_question_results` ((öğrenci, sınav, soru no) benzersiz), `assignments`.
- `outcome_topic_map` (normalize edilmiş kazanım metni → `Topic`): ilk sürümde 8. sınıf Fen basınç kazanımları seed'den.

Kabul kriterleri:
- Migration 0003 sıfırdan çalışıyor ve geri alınabiliyor.
- Onay transaction'ı yarıda kalırsa hiçbir sonuç kalıcılaşmıyor.
- Memory ve Postgres repository aynı interface'i uyguluyor.
- Demo reset OYSS verisini de temizliyor (K-021 G-8 sınıf sıfırlamasıyla aynı transaction).

### GIZEM-DB-07 — OYS fixture'ları (G-6 örnek sınıfıyla)
Ayrı sentetik sınıf yok: K-021 G-6 örnek sınıfı (8-A, 24 kişi, Ece dahil) kullanılır.

Yapılacaklar:
- 20 sentetik OYS raporunu G-6'daki isimlerle yeniden üret (Zeynep'in betiği, sabit tohum) ve `tests/` altına fixture olarak al.
- Sıvı basıncı en zayıf kazanım kalsın (beklenen değerler BE-09 kabul kriterlerinde).

Kabul kriterleri:
- Raporlardaki 20 isim G-6 sınıfında birebir eşleşiyor; 4 öğrencinin dosyası yok.
- Gerçek öğrenci verisi içeren dosya repoda yok.

## Zilan — Gamification & Frontend

### ZILAN-GAM-07 — Excel yükleme ve onay ekranı
Amaç: Öğretmen OYS raporlarını yükleyip önizlesin ve onaylasın.

Yapılacaklar:
- Öğretmen menüsüne "Sınav Sonuçları" sekmesi.
- Ortak `ExcelUpload` bileşeni (tek ya da çok dosya); "Yeni öğrenci ekle" formunda isteğe bağlı kullanılır.
- Önizleme listesi: eşleşme, atlanan soru, uyarı; satırı çıkarma; "Onayla ve kaydet".

Kabul kriterleri:
- Excel dışı dosya seçilince "Yalnızca Excel (.xlsx) yükleyebilirsiniz".
- Aynı dosya tekrar yüklenince "daha önce yüklendi" mesajı.
- Mock ve gerçek API aynı TypeScript tipini kullanıyor.

### ZILAN-GAM-08 — Öğrenci kazanım profili
Kabul kriterleri:
- "Sınav Kazanımları" Kiko skorlarından ayrı; her satırda kazanım, puan, oran, soru sayısı.
- "Sınav sonuçları Kiko ustalık skorunu değiştirmez; tek sınav kesin teşhis değildir." notu görünüyor.

### ZILAN-GAM-09 — Sınıf sayfasında OYS bölümü
Ayrı ekran değil: K-021'in sınıf sayfasında (L-4) Kiko kanıtlarının yanında "Sınav Kazanımları" bölümü.

Kabul kriterleri:
- Kapsama satırı, "En çok zorlanılan kazanım" kartı, eşik ayarı, en zayıftan güçlüye liste.
- Öneri düğmeleri gerekçesiyle birlikte; onay K-021'in onay bileşeniyle (L-7) yapılıyor ve atama oluşuyor.
- Yeni onaydan sonra "Yeni analiz" rozeti çıkıyor, özet açılınca kalkıyor.
- Uzun kazanım metni kartta kısalıyor, tamamı ayrıntıda.

### ZILAN-GAM-10 — Öğrencide atanan görev
Kabul kriterleri:
- Öğrencinin "Görevlerim" sayfasında "Öğretmenin önerdi" etiketiyle görünüyor.
- Sınav oranı ve sınıf kıyası öğrenciye gösterilmiyor.

## Semra — AI & Simulation

### SEMRA-AI-10 — Atamayla başlayan Kiko görevi
Amaç: Öğretmenin atadığı Kiko görevi mevcut Derin Deniz akışını kullansın.
(AI-08 ve AI-09 Semra'nın başka görevlerine ayrıldı.)

Kabul kriterleri:
- Atama Kiko'ya sınav verisi geçirmez (oturuma yalnız senaryo gider); bunu kontrol eden test var.
- Atamayla başlayan görev `independent` (öğretmen yalnız görevi seçer, ipucu vermez).
- Kiko metinlerinde "yanılgı", "teşhis", "başarısız" kontrolü (öneri metinlerinin testi ZEYNEP-BE-09'da).
- `docs/worklogs/semra.md` güncel.
