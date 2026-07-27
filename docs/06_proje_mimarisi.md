# Yerel RAG Asistanının Mimarisi

Bu projedeki soru-cevap asistanı, tüm bileşenleri tek bir bilgisayarda çalışan
dört katmandan oluşur.

İstemci katmanı, kullanıcının soru yazdığı arayüzdür; bu projede basit bir
komut satırı (CLI) arayüzü kullanılır. Uygulama katmanı, kullanıcının
sorusunu alır, getirme ve üretme adımlarını yönetir. Veri katmanı, doküman
parçalarını ve embedding vektörlerini saklayan SQLite veritabanıdır.
Yapay zekâ katmanı ise Foundry Local üzerinden cihazda çalışan dil modelidir.

Bir sorunun yanıtlanma akışı şöyledir: kullanıcı soruyu yazar; uygulama
soruyu embedding modeliyle vektöre çevirir; SQLite'taki vektörlerle kosinüs
benzerliği hesaplanarak en alakalı parçalar bulunur; bu parçalar sistem
talimatıyla birlikte yerel dil modeline gönderilir; modelin ürettiği yanıt
kaynak adlarıyla birlikte kullanıcıya gösterilir. Bu akışın hiçbir adımında
internet bağlantısı kullanılmaz.
