# Embedding ve Vektör Araması

Embedding, bir metnin anlamını sayısal bir vektörle (örneğin 1024 boyutlu bir
sayı dizisiyle) temsil etme yöntemidir. Anlamca benzer metinler, vektör
uzayında birbirine yakın noktalara düşer. Örneğin "kedi" ve "köpek"
vektörleri, "kedi" ve "otomobil" vektörlerinden birbirine daha yakındır.

İki vektörün benzerliği genellikle kosinüs benzerliği (cosine similarity) ile
ölçülür: iki vektörün iç çarpımı, uzunluklarının çarpımına bölünür. Sonuç
1'e ne kadar yakınsa metinler anlamca o kadar benzerdir.

RAG sistemlerinde vektör araması şöyle işler: önce bilgi tabanındaki her
doküman parçası bir embedding modeliyle vektöre çevrilip saklanır. Kullanıcı
soru sorduğunda, soru da aynı modelle vektöre çevrilir ve saklanan tüm
vektörlerle karşılaştırılır. En yüksek benzerlik puanını alan parçalar
"en alakalı" kabul edilip modele bağlam olarak verilir. Küçük veri setlerinde
tüm vektörleri tek tek karşılaştırmak (kaba kuvvet) yeterlidir; milyonlarca
kayıt söz konusu olduğunda ise özel vektör veritabanları veya sqlite-vec gibi
eklentiler kullanılır.
