# Simülasyon sekmesi: ürün kararları (2026-11-29)

Bu belge, simülasyon sekmesi için ekipçe verilen kararları ve bunların nerede uygulandığını kaydeder.
Backend/kontrat gerektiren maddeler en altta `CROSS_TEAM_REQUEST` olarak ayrılmıştır.

## Amaç
Öğretmenin onayladığı bir ders başlığını, Kiko'nun öğrenciye **günlük hayat problemleriyle** sorarak
öğrencinin o başlığı ne kadar öğrendiğini **tasdiklemesi** (kanıt toplaması). Karar yine öğretmendedir:
AI yalnızca öneri üretir (AGENTS.md, Human-in-the-loop).

## Kararlar
| # | Karar | Uygulama |
|---|---|---|
| 1 | Her gezegenin kendi simülasyonu vardır | `features/simulation/scenarios.ts`: gezegen başına senaryo (konu, problem, adımlar, `available`). Bugün yalnızca Baros gerçek; Mekano önizleme. |
| 2 | Odak karakterde (Kiko) | Görev sayfasında Kiko ve cevap kutusu sol/üst sütunda, sahne ikincil. Telefonda sıra: Kiko + cevap, sonra sahne. Son Kiko mesajı sayfadaki en büyük metin. |
| 3 | Kısa ve onaylı ifadeler | `features/kiko/phrases.ts`: sabit, gözden geçirilmiş cümleler. Doğru/yanlış demez, cevabı vermez, ipucu vermez. Yazarken (hearing) Kiko susar. |
| 4 | Önce yazılı, sonra TTS/STT | `features/voice/voiceChannel.ts`: kanal soyutlaması. Mikrofon düğmesi görünür ama kapalı ("yakında"). |
| 5 | Akış adımlarla zenginleşebilir | `SimulationScenario.steps` senaryoya aittir. Bugün 4 backend durumuna eşlenir (kontrat sınırı). |
| 6 | Kiko canlı davranır | `features/kiko/presence.ts` (saf durum makinesi) ve `usePresence.ts`: dinleme, yazarken dinleme, düşünme, konuşma, memnuniyet, teselli, kutlama. İstemci yalnızca etkileşim sinyaline tepki verir, metni yorumlamaz. |

## Kiko'nun cümle kuralları (yeni ifade eklerken kontrol et)
1. Tek kısa cümle, sıcak, Türkçe, em dash yok.
2. Öğrencinin cevabının doğru/yanlış olduğunu söylemez.
3. Cevabı veya cevaba dair ipucunu vermez.
4. Utandırmaz, kıyaslamaz.

## CROSS_TEAM_REQUEST (frontend uygulayamaz)
- **Zeynep (kontrat):** `scenario_id` listesi ve gezegen eşlemesi; öğretmen onaylı konu bayrağı
  (`approved_topics` benzeri alan); değişken adım sayısı (bugünkü `SimState` sabit 4 değer + `completed`).
- **Semra (AI):** Her gezegen için günlük hayat problemi ve soru akışı; adım geçiş kuralları; Kiko'nun
  cevaplarının bu belgedeki cümle kurallarına uyması.
- **Gizem (veri):** Senaryo ve onay durumunun saklanması; kanıtın senaryoya bağlanması.
- **Ses (TTS/STT):** Sağlayıcı seçimi ve KVKK değerlendirmesi (öğrenci sesi kişisel veridir); yerelde mi
  sunucuda mı çalışacağı. Karar gelene kadar kanal yalnızca yazılıdır.
