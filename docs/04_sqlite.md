# SQLite ile Yerel Veri Saklama

SQLite, sunucu gerektirmeyen, kendi kendine yeten ve tek bir dosyada çalışan
bir SQL veritabanı motorudur. Dünyada en yaygın kullanılan veritabanı
motorudur; telefonlardan tarayıcılara kadar sayısız uygulamanın içinde
gömülü olarak bulunur.

SQLite'ın yerel uygulamalar için avantajları şunlardır: ayrı bir veritabanı
sunucusu kurmaya ve yönetmeye gerek yoktur, tüm veri tek bir dosyada durur,
tüm işletim sistemlerinde çalışır ve Python'un standart kütüphanesindeki
sqlite3 modülüyle ek kurulum gerektirmeden kullanılabilir.

Bu projede SQLite, doküman parçalarını ve onların embedding vektörlerini
saklamak için kullanılır. Vektörler, JSON metni olarak serileştirilip bir
sütunda tutulur. Sorgu geldiğinde tüm vektörler okunur ve Python tarafında
kosinüs benzerliğiyle karşılaştırılır. Bu yaklaşım küçük bilgi tabanları
için hem basit hem de yeterince hızlıdır.
