# OYSS kazanım sonucu yükleme: ürün şartnamesi (öğretmen tarafı)

Durum: planlandı, uygulama başlamadı (2026-11-29). Sahip: Zeynep (entegrasyon). Karar verenler: ekip.
Görevler kişilere göre `docs/specs/oyss-kazanim-gorevler.md` dosyasında; AGENTS.md'ye oradan eklenir.

**Demoya yetişecek (OYSS-K10).** Demo dilimi: yükleme ve onay, öğrenci kazanım profili, sınıf kazanım özeti
(öneri metniyle) ve "Yeni öğrenci ekle". Öneriyi atamaya çevirme (atama, öğrencide görünmesi, Kiko görevi)
demodan sonraki dilimdir. Hangi görevin hangi dilimde olduğu görev dosyasında.

**Öğretmen paneli AI planına (K-021, Semra) bağlıdır.** Sınıf modeli, örnek sınıf, sınıf sayfası ve öğretmen onay
bileşeni o plandan gelir (G-1, G-6, L-4, L-7); bu özellik ayrı bir sınıf tablosu, sentetik sınıf ya da sınıf
ekranı açmaz. OYS sonuçları sınıf sayfasında Kiko kanıtlarının yanında ayrı bir bölümdür.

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
| Sınıf | Öğrencinin sınıfı (8-A) | K-021 planı: `classes` + `student_twins.class_id` (G-1); ayrı tablo yok |
| Öğrencinin tam adı | MEB dosyasındaki ad soyad ("Ece Yıldırım") | `student_twins.full_name` (veritabanı alanı, kontrattaki `StudentTwin.name` değişmez) |
| Kazanım–konu eşlemesi | Bilinen kazanım metni → `Topic` (yalnız basınç kazanımları) | Sabit seed tablosu (Gizem); eşleşmeyen kazanımın konusu yok |
| Sınıf özeti | Kazanım başına ortalama, veri olan öğrenci, eşik altı öğrenci | Kazanım sonuçlarından hesaplanır |
| Atama | Öğretmenin onayladığı çalışma: Kiko görevi, içerik ya da sınıf tekrarı notu | Öğretmen onayı (L-7 bileşeni) |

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
- **Yalnız Excel:** `.xlsx` kabul edilir; CSV, PDF, `.xlsm` reddedilir. Tür içerikten kontrol edilir; dosya boyutu, satır sayısı
  ve **zip içindeki toplam açılmış boyut** sınırlıdır (zip bombası). XML `defusedxml` ile ayrıştırılır.
- **Kazanım oranı:** aynı kazanıma ait sorularda puanlar ve maksimumlar ayrı toplanır, bölünür. 15/15 + 10/20 = 25/35 ≈ %71. Soru sayısı saklanır.
- **Boş ya da sayı olmayan puan:** o soru atlanır (ne paya ne paydaya girer), önizlemede not düşülür. Geçerli sorusu olmayan dosya atlanır.
- **TOPLAM satırı** soru sayılmaz. Satır toplamı "Toplam Puan" ile uyuşmazsa uyarı verilir.
- **Eşleştirme:** yalnız **tam adla** (`full_name`), Türkçe harflere duyarlı normalize edilerek. Seed'deki kısa ad (`Ece`) kullanılmaz.
  Eşleşmeyen ya da birden çok öğrenciye uyan dosya "eşleşmedi" diye gösterilir ve atlanır.
- **Önizleme hiçbir şey saklamaz.** Onayda dosyalar yeniden gönderilir; sunucu onları yeniden okur ve sha256'yı önizlemedekiyle
  karşılaştırır. İstemciden gelen puanlara güvenilmez.
- **Aynı dosya iki kez sayılmaz:** dosyanın sha256 özeti saklanır; tekrar yüklenirse yeni kayıt oluşmaz.
- **Öğrencinin o sınav sonucu zaten varsa** (düzeltilmiş dosya ya da hem Asıl hem Mazeret, aynı onayda bile) satır
  "bu öğrencinin bu sınav sonucu zaten var" diye reddedilir; eski kayıt değişmez.
- **Puanlar:** `0 ≤ puan ≤ maksimum`, `maksimum > 0`; küsuratlı olabilir (NUMERIC). Sınav benzersizliği: (eğitim yılı, ders, sınav adı, sınıf).
- **Sınıf özeti:** her kazanımda öğrenci oranlarının ortalaması, veri olan öğrenci sayısı, eşik altındaki öğrenci sayısı. Eşik varsayılan %50, öğretmen değiştirebilir.
- **En çok zorlanılan kazanım:** önce eşik altı öğrenci oranı, eşitlikte düşük ortalama, sonra kaybedilen toplam puan. En az 5 öğrencinin verisi gerekir; soru sayısı yalnız bilgi olarak gösterilir.
- **Öneri:** veri olan öğrencilerin en az %40'ı eşik altındaysa "Sınıfla tekrar", daha azıysa "Bu öğrencilere çalışma".
  Öneriler her seferinde yeniden hesaplanır; atlanan öneri saklanmaz. "Yeni analiz" rozeti tarayıcıda tutulur (yeni tablo yok).
- **Yeni öğrenci:** ad soyad ve sınıf ile oluşturulur (elle ya da OYS raporundan). Başlangıç durumu OYSS-K8'e göre.
- **Demo reset:** sınıfın tüm OYSS verisini (sınavlar, yüklemeler, soru sonuçları, atamalar) ve "Yeni öğrenci ekle" ile
  oluşturulan öğrencileri tek transaction'da siler; örnek sınıf başlangıç hâline döner.
- **Kazanım → konu:** kazanım metinleri kodsuz olduğu için konu, sabit eşleme tablosundan (normalize edilmiş metin → `Topic`)
  bulunur. Tabloda olmayan kazanımın konusu yoktur; analizde görünür, yalnız "Sınıfla tekrar" önerilir.
- **Atama:** Kiko görevi yalnız `sivi_basinci` konusuna eşlenen kazanımda (Derin Deniz senaryosu, **independent**: öğretmen
  yalnız görevi seçer, ipucu vermez), içerik yalnız basınç konularına eşlenen kazanımlarda; diğerlerinde yalnız "Sınıfla tekrar" notu.
  Atama Kiko'ya sınav verisi geçirmez.

## 6. Akışlar
1. **Toplu yükleme:** Sınav Sonuçları → dosyaları seç → önizleme (eşleşme, atlanan sorular, uyarılar) → "Onayla ve kaydet"
   (dosyalar yeniden gönderilir) → profil ve sınıf özeti güncellenir, "Yeni analiz" rozeti açılır.
2. **Tekrar yükleme:** aynı dosya → "Bu dosya daha önce yüklendi, yeni sonuç eklenmedi."
3. **Yeni öğrenci ekle:** formda ad soyad ve sınıf; isteğe bağlı OYS raporu yüklenirse alanlar dosyadan dolar ve öğrenci
   oluşturulduktan sonra rapor aynı onay akışıyla kaydedilir. Excel zorunlu değildir.
4. **Öneriden atamaya (demo sonrası):** Sınıf Özeti → öneriyi onayla → atama oluşur → öğrencinin "Görevlerim" sayfasında "Öğretmenin önerdi" diye görünür.

## 7. Ekranlar
- **Yeni öğrenci ekle:** ad soyad ve sınıf; isteğe bağlı OYS raporu alanları doldurur. Örnek: rapor seçilince "Ad soyad: Defne Arslan · 8. Sınıf" dolar, öğretmen "Ekle" der.
- **Excel yükleme ve onay:** dosya listesi; her satırda öğrenci, sınav, soru sayısı, uyarılar. Örnek: "Ece Yıldırım ✓ eşleşti · 6 soru", "6. soru puanı boş, atlandı", "eşleşmedi, atlanacak". İşlem: satırı çıkar, onayla.
- **Öğrenci kazanım profili:** Kiko skorlarından ayrı "Sınav Kazanımları" bölümü. Örnek: "Mevsimlerin oluşumunu … · 25/35 · %71 · 2 soru". Altında: "Sınav sonuçları Kiko ustalık skorunu değiştirmez; tek sınav kesin teşhis değildir." İşlem: soru dökümü; basınç kazanımında "Çalışma ata" (demo sonrası).
- **Sınıf kazanım özeti** (K-021 sınıf sayfasında, L-4, Kiko kanıtlarının yanında ayrı bölüm): kapsama ("24 öğrencinin 20'sinin sonucu yüklendi"), "En çok zorlanılan kazanım" kartı, en zayıftan güçlüye liste, eşik ayarı. Örnek kart: "Sıvı basıncını etkileyen değişkenleri deneyerek açıklar · 20 öğrencinin 12'si %50'nin altında (%60) · ortalama %35" → **Sınıfla tekrar öner**. İşlem: eşik altındaki öğrencileri gör; demo sonrası öneriyi onayla ya da atla (K-021'deki öğretmen onay bileşeni, L-7).

## 8. Dil
Öğretmen: "kazanım", "eşik altı", "Sınıfla tekrar öner", "Bu öğrencilere çalışma öner", "tek sınava dayanır".
Öğrenci yalnız atanan çalışmayı görür ("Öğretmenin önerdi"); sınav oranları ve sınıf kıyası öğrenciye gösterilmez.
"Yanılgı", "teşhis", "başarısız" kelimeleri öneri metinlerinde kullanılmaz.

## 9. Kapsam dışı (ilk sürüm)
`.xls` desteği, şube seçimi, sütun eşleme, düzeltilmiş dosyayla eski sonucu güncelleme, birden çok sınavda kazanım eğilimi, kazanım → ünite gruplaması,
giriş yetkisi ve gerçek öğrenci verisi, e-posta veya mesajla bildirim.

**Gerçek veri notu:** MEB dosyaları gerçek öğrenci adı içerir. Gerçek kullanımdan önce giriş yetkisi, KVKK
aydınlatma metni ve saklama süresi belirlenmelidir; demo yalnız sentetik dosyalarla yapılır.

## 10. Açık kararlar
Karar numaraları K-021 planının K-1..K-4'üyle karışmasın diye `OYSS-` önekini taşır.

| # | Konu | Öneri |
|---|---|---|
| OYSS-K2 | Kilitli API ve kontrat | Yalnız ekleme, mevcut alanlar değişmez; K-021'in ARCHITECTURE_CHANGE_REQUEST'i (Z-1) ile tek istekte |
| OYSS-K3 | Basınç dışı kazanımlar | Analizde görünür, atama yalnız basınç konusuna eşlenen kazanımlarda |
| OYSS-K4 | Kiko skorlarına etki | Değiştirmez, ayrı bölüm |
| OYSS-K5 | Eşikler | %50 eşik, %40 yaygınlık, en az 5 öğrenci |
| OYSS-K6 | AGENTS.md | Görev kuyruğu bu klasördeki görev dosyasından elle eklenir |
| OYSS-K8 | Yeni öğrencinin başlangıç durumu | Üç konu `foggy`, skorlar 0, yanılgı etiketi yok; Kiko enerjisi 50, bölge `bataklik_gecidi`, ruh hâli `curious`; kontrattaki `name` = ad soyadın son kelimesi hariç kısmı |

Verilen kararlar: OYSS-K1 demo sentetik veriyle; OYSS-K7 bildirim kazanım düzeyinde; OYSS-K9 sadelik (madde 2);
OYSS-K10 demoya yetişecek, atama demodan sonra; OYSS-K11 "Yeni öğrenci ekle" ilk sürümde.
Sınıf modeli için K-021'in K-1 (öğrenci–sınıf ilişkisi) ve K-3 (örnek sınıf 8-A) kararları geçerlidir.

## 11. CROSS_TEAM_REQUEST'ler
- **Zeynep (kontrat):** önizleme, kazanım sonucu, sınıf özeti (`top_struggles`), öneri, atama ve öğrenci oluşturma modelleri;
  yeni endpoint'ler (`ARCHITECTURE_CHANGE_REQUEST` worklog'da, K-021 Z-1 ile birlikte).
  Öneri metinlerinde yasak ifade testi backend'de (metinleri backend üretir).
- **Gizem (veri):** sınavlar, yüklemeler, soru sonuçları, atamalar ve kazanım–konu eşleme tabloları; `student_twins.full_name`;
  öğrenci oluşturma; sınıf tablosu K-021'in G-1'i. Örnek sınıf ayrı komutla yüklenir. Sentetik OYS Excel'leri G-6 isimleriyle üretilir.
- **Zilan (frontend):** yükleme/onay ekranı, öğrenci kazanım profili, sınıf sayfasında (L-4) OYS bölümü, "Yeni öğrenci ekle"
  formu ve ortak Excel yükleme bileşeni; demodan sonra öğrencinin "Görevlerim"inde atama ve L-7 onay bileşeni.
- **Semra (AI):** atamayla başlayan Kiko görevi (independent); Kiko metinlerinde aynı yasak ifade kontrolü.

## 12. Sonraki dilimler
1. `.xls` desteği (MEB dosyayı eski biçimde verirse)
2. Birden çok sınavda kazanım eğilimi ("1. sınavda %35, 2. sınavda %60")
3. Kazanım metninden konuya bağlamayı yapay zekânın önermesi (öğretmen onaylar)
4. Giriş yetkisi ve gerçek veriyle kullanım
5. Kiko kanıtı ile sınav sonucu uyuşmazsa uyarı (ör. Kiko "çözüldü" derken sınav aynı kazanımda %35)
