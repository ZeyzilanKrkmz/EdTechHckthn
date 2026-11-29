# Kiko Evreni: ürün ve tasarım şartnamesi (öğrenci tarafı)

Durum: ilk dilim uygulandı. Sahip: Zilan (frontend). Karar verenler: ürün sahibi + Zilan.

## 1. Fikir
Kiko bir **evrende** geziyor. Her **gezegen** bir ders ünitesi (8. sınıf Fen). Baros = Basınç.
Öğrenci bir gezegenin **kapısını** açarak sıradaki gezegene geçer. Gezegenin içinde, simülasyon sorularına bağlı **hazine sandıkları** vardır.

## 2. Tasarım ilkeleri
1. **Düşündür, cevap verme.** Kiko hiçbir yerde cevabı söylemez; yanlışta ipucu verir, ceza yok.
2. **Yardımlı ile bağımsızı karıştırma.** `AGENTS.md`: yardımlı performans bağımsız skoru artırmaz. Bu yüzden iki anahtar var ve mühür farkı kaydeder.
3. **Gösterilen her şey kanıtlanır.** Kapı, sandık ve rozet StudentTwin'den türetilir; "kazanıldı" diye uydurulmaz. Gelecek özellikler "Önizleme · yakında" etiketiyle ayrılır.
4. **Anlam yalnız renkle verilmez.** Her durumun ikonu ve metni var.
5. **Görevden düşürme.** Hata, zaman aşımı ya da içerik yokluğunda öğrenci simülasyonla devam edebilir.

## 3. Varlıklar
| Varlık | Anlamı | Veri kaynağı (şimdi) |
|---|---|---|
| Gezegen | Bir ünite (Baros = Basınç) | Sabit katalog (`features/universe/planets.ts`), VARSAYIM |
| Kapı | Gezegeni tamamlama eşiği | Anahtarlardan türetilir |
| Rehber anahtarı | İçerik yolu (yardımlı) | İstemci tarafı ilerleme (localStorage), VARSAYIM |
| Kanıt anahtarı | Simülasyon yolu (bağımsız) | `topic_mastery.sivi_basinci.status === "mastered"` |
| Mühür | Kapının nasıl açıldığı | Gümüş = rehberle, Altın = kendi başına |
| Sandık | Bir yanılgıya bağlı simülasyon sorusu | Yanılgı listesi (contracts), VARSAYIM kataloğu |
| Keşif kartı | Sandıktan çıkan kısa bilgi | Sandık tanımı |

## 4. Kurallar
- **Kapı:** iki anahtardan **biri** açar. Açılınca sıradaki gezegenin yolu açılır ("Yolu açıldı · yakında"; içerik yoksa ziyaret edilemez).
- **Mühür:** kanıt anahtarı varsa altın; yalnız rehber varsa gümüş; ikisi birden varsa altın.
- **Bağımsız skor:** yalnızca doğrulanmış simülasyon kanıtından artar. Rehber anahtarı skoru değiştirmez (testle kilitli).
- **Sandık:** yalnız yanılgı çözülmüş **ve** konu ustalaşmış ise açılır. Yanlışta kapalı kalır, Kiko ipucu verir, öğrenci yeniden dener.
- **Rehberli yol (3 adım):** 1) Bak ve incele, 2) Bir fikir yaz (en az 12 karakter, doğru/yanlış yok), 3) Mini soru (doğru gerekir, yanlışta ipucu).
- **İçerik seçimi:** öğrencinin dikkat süresine sığan ve skoru en yüksek, rehber metni olan ilk içerik (en fazla 3 içerik kuralı korunur).
- **Demo sıfırlama:** rehber ilerlemesini de siler.

## 5. Akışlar
1. Evren → Baros (kapı kilitli, Kiko burada)
2. **Yol A (rehber):** Baros → Rehberli yolu başlat → 3 adım → Rehber anahtarı, gümüş mühür → kapı açık → sıradaki gezegenin yolu açılır
3. **Yol B (kanıt):** Baros → Simülasyona git → Derin Deniz Görevi (4 adımlı keşif yolu) → "Sandık açıldı!" → altın mühür + keşif kartı
4. A sonra B: mühür gümüşten altına yükselir
5. Koleksiyonum: mühürler, keşif kartları, rozetler, önizleme rozetleri

## 6. Ekranlar
- **Evren:** koyu gökyüzü paneli (yalnız bu sayfada), 7 gezegen, Kiko işareti, mühür göstergesi, mühür açıklaması
- **Gezegen (Baros):** kapı paneli (iki anahtar, ilerleme), hazine sandıkları (hazır / açıldı / önizleme), gezegenin bölgeleri (katı, sıvı, gaz)
- **Rehberli yol:** adım göstergesi + adım kartı + Kiko konuşması
- **Görevlerim:** sandık görevi çerçevesi, kutlama kartında "Sandık açıldı!", altın mühür, keşif kartı
- **Koleksiyonum:** kapı mühürleri, keşif kartları, bölge rozetleri, önizleme rozetleri

## 7. Dil
Öğrenci: "Rehber anahtarı", "Kanıt anahtarı", "Sandığı açmaya git", "Henüz değil, ama çok yakınsın". Öğretmen terimleri (bağımsız/yardımlı skor) öğrenciye verilmez.

## 8. Kapsam dışı (bu dilim)
Gerçek ikinci gezegen içeriği, diğer yanılgıların simülasyonları (sandıklar önizleme), öğretmen tarafında gümüş mühür görünürlüğü, ses.

## 9. CROSS_TEAM_REQUEST'ler
- Zeynep/Gizem: ünite kataloğu ve sırası, "gezegen tamamlandı" kuralı, hangi konunun kanıt anahtarı olduğu
- Zeynep/Gizem: rehberli içerik ilerlemesi için endpoint (öğretmen gümüş mührü görebilsin); şu an yalnızca tarayıcıda tutuluyor
- Semra: her yanılgı için sandık simülasyon senaryosu; Gizem: rehber metinleri ve mini soruların içerik verisi
- Zeynep: sandık/keşif kartı verisi (şu an sabit katalog)

## 10. Sonraki dilimler
1. Kiko'nun davranış motoru (olay-tepki tablosu, `design/kiko-world.excalidraw` bölüm 2)
2. Landing page (`#/`)
3. Öğretmen tarafı: gezegen/mühür özeti
4. Evren haritasında yol çizgisi ve gezegenler arası yolculuk animasyonu
