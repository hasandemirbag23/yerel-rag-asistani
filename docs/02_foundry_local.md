# Microsoft Foundry Local

Foundry Local, büyük dil modellerini tamamen kullanıcının kendi cihazında
çalıştırmayı sağlayan uçtan uca bir yerel yapay zekâ çözümüdür. Hafif bir
çalışma zamanı (runtime), komut satırı aracı (CLI) ve Python/JavaScript
SDK'ları içerir.

Foundry Local'ın öne çıkan özellikleri şunlardır: bulut hesabı gerektirmez,
internet bağlantısı olmadan çıkarım (inference) yapabilir, optimize edilmiş
bir model kataloğundan modelleri otomatik indirir ve yönetir, cihazdaki
donanıma göre CPU, GPU veya NPU hızlandırmasını kendisi seçer.

Foundry Local, Windows (x64 ve ARM) ile Apple Silicon işlemcili macOS
bilgisayarları destekler. macOS'ta Homebrew ile, Windows'ta winget ile
kurulur. Kurulduktan sonra OpenAI uyumlu bir yerel HTTP uç noktası sunar;
bu sayede standart openai Python paketi, adres olarak yerel servis
gösterilerek doğrudan kullanılabilir. Modeller ilk kullanımda indirilir ve
sonrasında tamamen çevrimdışı çalışır.
