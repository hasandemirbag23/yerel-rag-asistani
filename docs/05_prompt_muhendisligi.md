# Soru-Cevap için Prompt Mühendisliği

Prompt mühendisliği, bir dil modelinden istenen davranışı elde etmek için
girdiyi (promptu) bilinçli şekilde tasarlama pratiğidir. Sohbet API'lerinde
iki temel rol vardır: sistem mesajı (system prompt) modelin genel davranış
kurallarını belirler; kullanıcı mesajı (user prompt) ise asıl soruyu içerir.

RAG tabanlı bir soru-cevap asistanında sistem mesajına şu kurallar yazılır:
model yalnızca kendisine verilen bağlamdaki bilgileri kullanmalıdır; bağlamda
cevap yoksa uydurmak yerine "bu bilgiye sahip değilim" demelidir; yanıtlar
kısa ve net olmalı, mümkünse hangi kaynaktan alındığı belirtilmelidir.

Bağlam, kullanıcı mesajının içine genellikle şu kalıpla yerleştirilir: önce
"Aşağıdaki bağlamı kullanarak soruyu yanıtla" talimatı, ardından getirilen
doküman parçaları, en sonda da kullanıcının sorusu. Bu düzen, modelin
soruyu bağlamla ilişkilendirmesini kolaylaştırır ve uydurma yanıt riskini
belirgin şekilde azaltır.
