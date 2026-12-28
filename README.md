# Başmaq 30 • Render üçün 3D versiya

Layihə 30 mini-oyunu saxlayır. Arenada perspektiv kamera, həcmli modellər və yer səthindən ayrılan tullanma var. Refleks və məntiq oyunları həcmli lövhə və düymələrdən, simvol və yazılardan istifadə edir. Rəsm üçün Canvas 2D üzərində işləyən 3D proyeksiya tətbiq olunur. Əlavə qrafika kitabxanası və ya CDN tələb edilmir.

## GitHub və Render

1. ZIP-i aç. Repoda Basmaq30.html və Basmaq30.py fayllarını yeni versiyalarla əvəz et. Eyni qovluğa engine.js və requirements.txt əlavə et. GitHub-da dəyişiklikləri commit et. Başqa README və ya render.yaml artıq varsa, onları kor-koranə dəyişmə.
2. Render Dashboard → New → Web Service. GitHub reponu və dəyişiklikləri etdiyin branch-i seç. Static Site seçmə. Fayllar reponun kökündədirsə Root Directory boş qalsın. Alt qovluqdadırsa onun adını yaz.
3. Language: Python 3. Build Command: `pip install -r requirements.txt`. Start Command: `python Basmaq30.py`. Health Check Path: `/healthz`. Bir instansiya saxla. PORT dəyərini əl ilə təyin etmə.
4. Deploy et. Render-in verdiyi HTTPS linkinə /healthz əlavə etdikdə ok cavabı gəlməlidir. Saytın əsas səhifəsində Otaq yarat seç. Dostun ya dəvət linkini açsın, ya da həmin saytda Kodla qoşul bölməsinə 5 simvolluq kodu yazsın. 2–6 nəfər oynaya bilər. Botlar solo rejimdədir.
5. Alternativ olaraq, bütün fayllar kök qovluqdadırsa render.yaml faylını da repoya yüklə və Render New → Blueprint seç. Eyni xidməti iki dəfə yaratmaq lazım deyil.

## İş prinsipi

- Python serveri yalnız oyun səhifəsini, engine.js, /healthz və /ws marşrutlarını açır. HTML artıq Python daxilində təkrarlanmır.
- engine.js brauzerdə solo oyunu, serverdə isə bütün onlayn raundları hesablayır. Render-in Python mühitində Node.js də olur. Npm paketi lazım deyil.
- Server sahibi, iştirakçılar, xallar və taymer operativ yaddaşdadır. Server yenidən başlayanda və ya otaq sahibi çıxanda otaq bağlanır. Səhifəni yeniləmək bağlantını kəsir. Raund davam edərkən yeni qoşulma yoxdur. Dəvət kodunu yalnız oynayacağın insanlara göndər.
- Render-də WebSocket üçün RENDER_EXTERNAL_URL avtomatik istifadə edilir. Öz domenin olduqda PUBLIC_ORIGIN dəyərinə tam HTTPS ünvanını yaz (məsələn https://oyun.example.com). Domeni dəyişdikdə bütün oyunçular eyni ünvandan daxil olmalıdır. Bu ayar avtomatik ünvanı əvəz edir.
- Free plan hərəkətsizlikdən sonra yuxuya gedə bilər. İlk sorğu vaxt ala bilər. Bu paket dostlarla oyun üçündür, hesab, yenidən qoşulma və daimi reytinq saxlamır.

## İdarəetmə

- Brauzerdə WASD və ya oxlar, Space ilə sürətlənmə, E ilə tullanma. Telefonda joystik, Tullan və Sürət düymələrindən istifadə et. Kamera düyməsi üç bucaq arasında keçir.
- Başmaq düşəndə havada olmaq zərbədən qoruya bilər. Tullanarkən toyuq və qutuları götürmək üçün yerə yaxınlaşmağı gözlə.
- Refleks və məntiq oyunlarında obyektlərə toxun. Ritm oyununda 1, 2, 3 düymələri də işləyir.

## Lokal sınaq

Python 3.12+ və Node.js 22+ quraşdırılan kompüterdə hər iki əmri layihə qovluğunda işə sal. Sonra http://127.0.0.1:8080 aç. Render-də işləyən oyuna daxil olan telefonlarda Python və Node.js tələb olunmur.

- https://render.com/docs/web-services
- https://render.com/docs/native-runtimes
- https://render.com/docs/websocket
- https://render.com/docs/free
