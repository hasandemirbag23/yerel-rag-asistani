# RAG (Retrieval-Augmented Generation) Nedir?

RAG, bir büyük dil modelinin (LLM) yanıtlarını kendi dokümanlarınızdaki
bilgilere dayandırmak için kullanılan bir tasarım desenidir. Üç adımdan oluşur:
Getir (Retrieve), Zenginleştir (Augment) ve Üret (Generate).

Getirme adımında, kullanıcının sorusuyla anlamsal olarak en alakalı doküman
parçaları bir bilgi tabanından bulunur. Zenginleştirme adımında bu parçalar
modelin girdisine bağlam olarak eklenir. Üretme adımında ise model, yalnızca
bu bağlamı kullanarak soruyu yanıtlar.

RAG'in en büyük faydası halüsinasyonu azaltmasıdır: model uydurmak yerine
elindeki gerçek metne dayanır. Ayrıca yanıtlara kaynak gösterme imkânı sağlar
ve modelin eğitim verisinde bulunmayan özel veya güncel bilgilerle çalışmayı
mümkün kılar. Modeli yeniden eğitmek (fine-tuning) yerine RAG kullanmak çok
daha ucuz ve esnektir, çünkü bilgi tabanını güncellemek için sadece yeni
dokümanları eklemek yeterlidir.
