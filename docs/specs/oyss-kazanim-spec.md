# OYSS kazanım sonucu yükleme: ürün şartnamesi (öğretmen tarafı)

Durum: planlandı, uygulama başlamadı (2026-11-29). Sahip: Zeynep (entegrasyon). Karar verenler: ekip.
Görevler kişilere göre `docs/specs/oyss-kazanim-gorevler.md` dosyasında; AGENTS.md'ye oradan eklenir.

## 1. Fikir
Öğretmen, MEB ortak yazılı sınavının (OYS) öğrenci raporlarını Excel olarak yükler. Sistem her öğrencinin
**kazanım** (öğrenme çıktısı) sonuçlarını profiline ekler, sınıfın hangi kazanımlarda zorlandığını gösterir ve
öğretmene "sınıfla tekrar" ya da "bu öğrencilere çalışma" önerir. Karar her zaman öğretmendedir.

## 2. Tasarım ilkeleri
1. **Öğretmen onaylamadan hiçbir şey kaydedilmez.** Önce önizleme, sonra onay (AGENTS.md, human-in-the-loop).
2. **Basit tut.** Öğretmenden ek bilgi istenmez: şube seçimi, sütun eşleme yok. Dosyada ne varsa o kullanılır.
3. **Tek sınav teşhis değildir.** Sınav sonucu kavram yanılgısı etiketi koymaz, Kiko skorlarını (`topic_mastery`) değiştirmez.
4. **Sonucu olmayan başarısız sayılmaz.** Yüklenmeyen öğrenci sınıf hesabına girmez.
5. **Öneri sayıyla gerekçelendirilir.** "20 öğrencinin 12'si %50'nin altında" gibi; yapay zekâ karar vermez.
6. **Anlam yalnız renkle verilmez.** Her durumun metni var.

## 3. Varlıklar
| Varlık | Anlamı | Veri kaynağı |
|---|---|---|
| OYS raporu | Bir öğrencinin bir dersteki sınav sonucu (.xlsx, dosya başına tek öğrenci) | Öğretmenin yüklediği dosya; ham dosya saklanmaz |
| Sınav | Eğitim yılı + ders + sınav adı + sınıf | Dosyanın başlığı ve "Sınav" alanı; "(Asıl)" ve "(Mazeret)" aynı sınav |
| Soru sonucu | Soru no, kazanım, maksimum puan, öğrencinin puanı | "SORU BAZLI PERFORMANS" tablosu |
| Kazanım sonucu | Öğrencinin bir kazanımdaki oranı ve dayandığı soru sayısı | Soru sonuçlarından hesaplanır |
| Sınıf özeti | Kazanım başına ortalama, veri olan öğrenci, eşik altı öğrenci | Kazanım sonuçlarından hesaplanır |
| Atama | Öğretmenin onayladığı çalışma: Kiko görevi, içerik ya da sınıf tekrarı notu | Öğretmen onayı |

## 4. Dosya düzeni (gerçek örnekten çıkarıldı)
MEB "OYS Öğrenci Raporu", tek sayfa (`Öğrenci Raporu`). Okuyucu hücre adresine değil **etiketlere** bakar.

| Alan | Nerede |
|---|---|
| Eğitim yılı + sınav | A1 başlığı: "2026-2027 Eğitim-Öğretim Yılı … 1. Dönem 1. Ortak Yazılı Sınavı (Asıl) Raporu" |
| Öğrenci adı, sınıf, okul, ders, sınav, toplam puan | "Öğrenci Adı", "Sınıf / Şube", "Okul", "Ders", "Sınav", "Toplam Puan" etiketlerinin sağı |
| Soru tablosu | "Soru No" başlık satırı: Soru No, Öğrenme Çıktısı, Maksimum Puan, Öğrencinin Puanı |
| Toplam satırı | Soru tablosunun sonu, A sütununda "TOPLAM" |
| Kazanım tablosu | "ÖĞRENME ÇIKTISI BAZLI PERFORMANS": MEB'in kendi hesabı, çapraz kontrol için |

Öğrenci numarası ve şube harfi yok ("5. Sınıf"). Kazanım metinleri kodsuz ve uzun; örnekte her kazanım tek soruya dayanıyordu.
Gerçek örnek dosya repoya eklenmez; testler sentetik dosyalarla yapılır.

## 5. Kurallar
- **Yalnız Excel:** `.xlsx` kabul edilir; CSV, PDF, `.xlsm` reddedilir. Tür içerikten kontrol edilir, boyut ve satır sınırı vardır.
- **Kazanım oranı:** aynı kazanıma ait sorularda puanlar ve maksimumlar ayrı toplanır, bölünür. 15/15 + 10/20 = 25/35 ≈ %71. Soru sayısı saklanır.
- **Boş ya da sayı olmayan puan:** o soru atlanır (ne paya ne paydaya girer), önizlemede not düşülür. Geçerli sorusu olmayan dosya atlanır.
- **TOPLAM satırı** soru sayılmaz. Satır toplamı "Toplam Puan" ile uyuşmazsa uyarı verilir.
- **Eşleştirme:** yalnız isimle, Türkçe harflere duyarlı normalize edilerek. Eşleşmeyen ya da birden çok öğrenciye uyan dosya "eşleşmedi" diye gösterilir ve atlanır.
- **Aynı dosya iki kez sayılmaz:** dosyanın sha256 özeti saklanır; (öğrenci, sınav, soru no) benzersizdir.
- **Sınıf özeti:** her kazanımda öğrenci oranlarının ortalaması, veri olan öğrenci sayısı, eşik altındaki öğrenci sayısı. Eşik varsayılan %50, öğretmen değiştirebilir.
- **En çok zorlanılan kazanım:** önce eşik altı öğrenci oranı, eşitlikte düşük ortalama, sonra kaybedilen toplam puan. En az 5 öğrencinin verisi gerekir; soru sayısı yalnız bilgi olarak gösterilir.
- **Öneri:** veri olan öğrencilerin en az %40'ı eşik altındaysa "Sınıfla tekrar", daha azıysa "Bu öğrencilere çalışma".
- **Atama:** Kiko görevi yalnız sıvı basıncı kazanımında (Derin Deniz senaryosu), içerik yalnız basınç kazanımlarında; diğer kazanımlarda yalnız "Sınıfla tekrar" notu.

## 6. Akışlar
1. **Toplu yükleme:** Sınav Sonuçları → dosyaları seç → önizleme (eşleşme, atlanan sorular, uyarılar) → "Onayla ve kaydet" → profil ve sınıf özeti güncellenir, "Yeni analiz" rozeti açılır.
2. **Tekrar yükleme:** aynı dosya → "Bu dosya daha önce yüklendi, yeni sonuç eklenmedi."
3. **Yeni öğrenci ekle:** formda isteğe bağlı OYS raporu; ad ve sınıf dosyadan dolar. Excel zorunlu değildir.
4. **Öneriden atamaya:** Sınıf Özeti → öneriyi onayla → atama oluşur → öğrencinin "Görevlerim" sayfasında "Öğretmenin önerdi" diye görünür.

## 7. Ekranlar
- **Excel yükleme ve onay:** dosya listesi; her satırda öğrenci, sınav, soru sayısı, uyarılar. Örnek: "Ece Yıldırım ✓ eşleşti · 6 soru", "6. soru puanı boş, atlandı", "eşleşmedi, atlanacak". İşlem: satırı çıkar, onayla.
- **Öğrenci kazanım profili:** Kiko skorlarından ayrı "Sınav Kazanımları" bölümü. Örnek: "Mevsimlerin oluşumunu … · 25/35 · %71 · 2 soru". Altında: "Sınav sonuçları Kiko ustalık skorunu değiştirmez; tek sınav kesin teşhis değildir." İşlem: soru dökümü, basınç kazanımında "Çalışma ata".
- **Sınıf kazanım özeti:** kapsama ("24 öğrencinin 20'sinin sonucu yüklendi"), "En çok zorlanılan kazanım" kartı, en zayıftan güçlüye liste, eşik ayarı. Örnek kart: "Sıvı basıncını etkileyen değişkenleri deneyerek açıklar · 20 öğrencinin 12'si %50'nin altında (%60) · ortalama %35" → **Sınıfla tekrar öner**. İşlem: öneriyi onayla ya da atla, eşik altındaki öğrencileri gör.

## 8. Dil
Öğretmen: "kazanım", "eşik altı", "Sınıfla tekrar öner", "Bu öğrencilere çalışma öner", "tek sınava dayanır".
Öğrenci yalnız atanan çalışmayı görür ("Öğretmenin önerdi"); sınav oranları ve sınıf kıyası öğrenciye gösterilmez.
"Yanılgı", "teşhis", "başarısız" kelimeleri öneri metinlerinde kullanılmaz.

## 9. Kapsam dışı (ilk sürüm)
`.xls` desteği, şube seçimi, sütun eşleme, birden çok sınavda kazanım eğilimi, kazanım → ünite eşlemesi,
giriş yetkisi ve gerçek öğrenci verisi, e-posta veya mesajla bildirim.

## 10. Açık kararlar
| # | Konu | Öneri |
|---|---|---|
| K2 | Kilitli API ve kontrat | Kontrat v2.1: yalnız ekleme, mevcut alanlar değişmez (Zeynep yazar) |
| K3 | Basınç dışı kazanımlar | Analizde görünür, atama yalnız basınç kazanımlarında |
| K4 | Kiko skorlarına etki | Değiştirmez, ayrı bölüm |
| K5 | Eşikler | %50 eşik, %40 yaygınlık, en az 5 öğrenci |
| K6 | AGENTS.md | Görev kuyruğu bu klasördeki görev dosyasından elle eklenir |

Verilen kararlar: K1 demo sentetik veriyle; K7 bildirim kazanım düzeyinde; K9 sadelik (madde 2).

## 11. CROSS_TEAM_REQUEST'ler
- **Zeynep (kontrat):** önizleme, kazanım sonucu, sınıf özeti (`top_struggles`), öneri ve atama modelleri; yeni endpoint'ler.
- **Gizem (veri):** sınıf listesi, sınavlar, yüklemeler, soru sonuçları, atamalar tabloları; sentetik sınıf ve Excel fixture'ları.
- **Zilan (frontend):** üç ekran, ortak Excel yükleme bileşeni, öğrencinin "Görevlerim"inde atama.
- **Semra (AI):** atamayla başlayan Kiko görevi; öneri metinlerinde teşhis dili olmadığını kontrol eden test.

## 12. Sonraki dilimler
1. `.xls` desteği (MEB dosyayı eski biçimde verirse)
2. Birden çok sınavda kazanım eğilimi ("1. sınavda %35, 2. sınavda %60")
3. Kazanım metninden konuya bağlamayı yapay zekânın önermesi (öğretmen onaylar)
4. Giriş yetkisi ve gerçek veriyle kullanım
