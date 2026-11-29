"""Öğretmen paneli AI servisleri (K-021).

Sınıf analizi ve konuşma özeti deterministiktir (model yok). Öğretmen asistanı her cümlesini
bir kanıta ya da hesaplanmış bir olguya bağlar; çıktısı kodla denetlenir, geçmezse şablon
cevap döner. Bu paket veritabanına, repository'ye ya da HTTP route'a erişmez: veriyi backend
getirir ve `ClassContext` olarak verir (AGENTS §11).
"""
