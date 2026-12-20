# Asah 2026 

# *Use Case UMKM Bojabhumi*

 

# 

# 

# **A. Informasi Umum**

**Nama UMKM:**  
Boja Group (secara spesifik Boja Factory)

**Bidang usaha:**   
Produksi jamu sachet dan pasokan untuk kafe serta mitra kafe; juga mengelola kafe jamu modern.

**Nama narasumber:**  
Ismail Nuralamsyah

**Peran narasumber:**  
Pemilik Usaha

**PIC UMKM:**  
Ismail Nuralamsyah

**Kontak PIC:**  
082316426172

**Tanggal interview:**  
Kamis, 22 Oktober 2026 (20.00 WIB, online via Google Meet)

**Nama tim:**  
A26-CS232

**Anggota tim:**

* Fariq Bin Sutikno (AE893B6Y0572)  
* Michiana Defi Gunawan (AE284B6X0985)  
* Muhammad Shiddiqi Adam (FS004B6Y1267)  
* Bethan Galang Ephraim (FS004B6Y0337)  
* Melvin Jovanny Simon (DS296B6Y0977)  
* Aulia Ulina Simamora (DS296B6X0286)

**Status validasi use case:**  
Sudah dikonfirmasi oleh UMKM dan dinyatakan sesuai.

# **B. Penentuan Use Case**

**Masalah yang Ditemukan dari Hasil Interview**

Berdasarkan hasil wawancara dengan pihak Boja Group, khususnya Boja Factory sebagai produsen jamu sachet, ditemukan beberapa permasalahan yang berkaitan dengan perencanaan persediaan, proses produksi, dan pengiriman produk kepada mitra usaha.

**1\. Penentuan jumlah stok sachet siap jual belum optimal**

Boja Factory menghadapi kendala dalam menentukan jumlah stok ideal untuk setiap produk jamu sachet. Saat ini, pesanan dari mitra diterima melalui WhatsApp, sedangkan riwayat pesanan telah tersedia dalam bentuk invoice dan spreadsheet. Namun, data tersebut belum dimanfaatkan secara optimal untuk menganalisis pola permintaan dan menentukan kebutuhan stok secara berkala.

Kebutuhan setiap cabang mitra juga tidak selalu sama. Perbedaan pola pemesanan tersebut membuat penentuan stok menjadi lebih sulit apabila hanya mengandalkan perkiraan atau riwayat pesanan yang belum dianalisis secara sistematis. Akibatnya, jumlah stok yang disiapkan berisiko tidak sesuai dengan kebutuhan aktual.

**2\. Risiko keterlambatan pemenuhan pesanan akibat waktu produksi dan pengiriman**

Perencanaan stok juga berkaitan erat dengan waktu yang dibutuhkan untuk memproduksi dan mengirimkan produk. Berdasarkan wawancara, kapasitas produksi Boja Factory berkisar antara 2.000–3.000 sachet per hari, sedangkan produksi 10.000 sachet dapat membutuhkan waktu sekitar satu minggu. Untuk pengiriman kepada mitra di Sumatera, waktu yang dibutuhkan dapat mencapai sekitar dua minggu.

Kondisi tersebut membuat kekurangan stok tidak selalu dapat diatasi dengan cepat. Ketika stok mulai menipis dan kebutuhan mitra belum diantisipasi, Boja Factory perlu melakukan produksi tambahan sebelum pesanan dapat dikirimkan. Proses ini berpotensi menimbulkan keterlambatan pemenuhan pesanan dan meningkatkan risiko kekosongan produk pada pihak mitra. Dalam wawancara, keterlambatan pengiriman juga disebut sebagai keluhan yang lebih sering muncul dibandingkan pemborosan produk.

**3\. Risiko produk terbuang akibat jumlah stok berlebih**

Di sisi lain, menyiapkan stok dalam jumlah besar juga memiliki risiko. Produk jamu sachet yang telah diproduksi memiliki masa simpan praktis sekitar satu bulan, dengan batas maksimal sekitar satu hingga dua bulan berdasarkan informasi wawancara. Apabila stok melebihi kebutuhan dan tidak segera terjual atau dikirimkan, produk berisiko mengalami penurunan kualitas, berbau apek, atau melewati masa simpannya.

Risiko ini dapat menimbulkan kerugian finansial bagi usaha. Berdasarkan wawancara, kegagalan dalam satu batch produksi dapat menyebabkan kerugian sekitar Rp 10–20 juta. Dengan demikian, penentuan stok perlu mempertimbangkan dua kondisi sekaligus: kekurangan stok yang dapat menghambat pemenuhan pesanan dan kelebihan stok yang meningkatkan risiko produk terbuang.

**4\. Evaluasi efektivitas pemasaran kafe belum menjadi fokus utama**

Boja Group juga memiliki kebutuhan untuk mengevaluasi efektivitas pemasaran kafe. Namun, permasalahan tersebut berkaitan dengan aspek pemasaran dan memiliki kebutuhan analisis yang berbeda dari persoalan perencanaan persediaan serta pemenuhan pesanan. Oleh karena itu, masalah ini tidak dipilih sebagai fokus utama use case capstone agar pengembangan solusi tetap terarah dan dapat diselesaikan dalam waktu yang tersedia.

**Masalah yang Dipilih sebagai Use Case**

Masalah yang dipilih adalah **belum optimalnya perencanaan jumlah stok jamu sachet siap jual berdasarkan pola permintaan**.

Boja Factory telah memiliki riwayat pesanan yang dapat menjadi sumber informasi untuk memahami kebutuhan produk. Namun, data tersebut belum dimanfaatkan secara sistematis untuk memperkirakan permintaan periode berikutnya dan menentukan jumlah stok yang perlu disiapkan untuk setiap produk.

Permasalahan ini menjadi semakin penting karena Boja Factory harus menyeimbangkan kebutuhan ketersediaan produk dengan keterbatasan waktu produksi, waktu pengiriman, dan masa simpan produk. Stok yang terlalu sedikit berpotensi menyebabkan keterlambatan pemenuhan pesanan, sedangkan stok yang terlalu banyak dapat meningkatkan risiko produk tidak terpakai sebelum masa simpannya berakhir.

Oleh karena itu, use case diarahkan pada pengembangan prototipe sistem prediksi permintaan bulanan per produk yang dapat membantu admin memperkirakan kebutuhan stok berdasarkan data pesanan historis. Hasil prediksi selanjutnya dapat digunakan sebagai rekomendasi jumlah stok yang perlu disiapkan. Sistem ini berfungsi sebagai alat bantu pengambilan keputusan, bukan sebagai pengganti keputusan operasional oleh pihak Boja Factory.

**Alasan menjadi Prioritas bagi UMKM**

Perencanaan stok menjadi prioritas karena berpengaruh langsung terhadap kelancaran operasional dan efisiensi biaya Boja Factory. Waktu produksi dan pengiriman yang relatif panjang membuat usaha perlu mengantisipasi kebutuhan mitra sebelum stok benar-benar habis. Tanpa perencanaan yang memadai, tambahan pesanan dapat memicu kebutuhan produksi mendadak dan meningkatkan risiko keterlambatan pengiriman.

Sebaliknya, menambah stok secara berlebihan juga bukan solusi yang ideal. Produk memiliki masa simpan terbatas sehingga stok yang tidak sesuai dengan kebutuhan berisiko menjadi kerugian. Dengan demikian, Boja Factory membutuhkan pendekatan yang dapat membantu menentukan jumlah stok secara lebih terukur, bukan sekadar memperbanyak persediaan untuk mengantisipasi semua kemungkinan.

Pengembangan sistem prediksi permintaan diprioritaskan karena memanfaatkan data pesanan yang telah tersedia dan berpotensi mendukung proses perencanaan yang lebih sistematis. Apabila data historis yang tersedia memadai, sistem dapat membantu admin mengenali pola permintaan dan memperkirakan kebutuhan setiap produk pada periode berikutnya. Kelayakan prediksi tetap perlu diuji berdasarkan kualitas, kelengkapan, dan panjang riwayat data yang dimiliki.

**Skill yang Dibutuhkan**

Pengembangan use case ini membutuhkan beberapa keterampilan utama, yaitu:

1. Pengolahan dan analisis data, untuk memeriksa riwayat pesanan, menangani data yang tidak lengkap, serta mengidentifikasi pola permintaan setiap produk.  
2. Machine learning atau forecasting, untuk membangun, membandingkan, dan mengevaluasi model prediksi permintaan berdasarkan data historis yang tersedia.  
3. Backend development dan pengelolaan basis data, untuk mengolah data, menyediakan REST API bagi model prediksi, serta mendukung pertukaran data antara backend dan frontend.  
4. Frontend development dan visualisasi data, untuk menyajikan hasil prediksi dan rekomendasi stok melalui antarmuka web yang mudah dipahami admin.  
5. Integrasi Generative AI, untuk memanfaatkan API Gen AI dalam menjelaskan hasil prediksi dan rekomendasi berdasarkan keluaran sistem.  
6. Analisis kebutuhan pengguna dan pengujian, untuk memastikan sistem sesuai dengan kebutuhan operasional, menangani input yang tidak valid, serta mengevaluasi hasil prediksi menggunakan data pengujian.

**Skill yang Dimiliki Anggota Tim**

Berdasarkan hasil survei kemampuan anggota, tim memiliki beberapa keterampilan awal yang relevan dengan pengembangan use case ini, yaitu:

1. **Pengolahan dan analisis data:** Dua anggota jalur Data Science telah memiliki pengalaman dasar dalam menggunakan Python, Pandas, dan NumPy, melakukan data cleaning, serta exploratory data analysis (EDA). Keduanya juga telah mempelajari dasar machine learning dan forecasting.  
2. **Frontend development:** Anggota jalur Full-stack telah mempelajari React, pengelolaan komponen dan state, serta pembuatan antarmuka responsif. Anggota tersebut juga telah mencoba penggunaan Axios, validasi, dan integrasi API.  
3. **Integrasi Gen AI:** Anggota jalur Gen AI telah memiliki pengalaman awal menggunakan API OpenAI atau Gemini, menyusun prompt terstruktur, serta memahami dasar pengelolaan API key dan environment variable. Anggota lain pada jalur yang sama juga telah mencoba penggunaan API model AI dan pembuatan prototipe chatbot.  
4. **Koordinasi proyek dan analisis kebutuhan:** Koordinator tim memiliki pengalaman dalam proyek tim serta kemampuan yang relevan dalam manajemen proyek, design thinking, dan pengembangan full-stack. Kemampuan tersebut dapat mendukung penentuan kebutuhan pengguna, pembagian tugas, pengelolaan scope, dan integrasi antarkomponen.  
5. **Kolaborasi dan pembelajaran mandiri:** Seluruh anggota menyatakan bersedia mempelajari keterampilan baru dengan pendampingan. Sebagian besar anggota telah mencoba menggunakan Git/GitHub dan terbiasa memanfaatkan dokumentasi atau contoh sebagai referensi belajar.

**Skill yang Belum Dimiliki Tim**

Berdasarkan penilaian mandiri anggota, terdapat beberapa keterampilan yang belum dikuasai atau masih perlu dikembangkan, yaitu:

1. **Penyajian model melalui REST API:** Anggota belum memiliki pengalaman menggunakan FastAPI atau Flask untuk menyediakan model prediksi secara daring.  
2. **Evaluasi forecasting secara sistematis:** Tim masih perlu memperdalam pemilihan metode forecasting, pembagian data latih dan uji yang tepat, pencegahan data leakage, pemilihan metrik evaluasi, serta perbandingan model.  
3. **Integrasi backend dan frontend secara menyeluruh:** Tim perlu memperkuat pemahaman tentang kontrak API, pertukaran data antarkomponen, penanganan kegagalan integrasi, dan deployment aplikasi.  
4. **Pengujian fitur Gen AI:** Pengujian konsistensi keluaran, penanganan respons yang tidak sesuai konteks, serta penanganan kegagalan API masih perlu dipelajari.  
5. **Pengembangan Gen AI tingkat lanjut:** RAG, embedding, vector database, dan penggunaan local LLM belum dikuasai secara memadai oleh anggota yang mengisi survei terkait Gen AI.  
6. **Pengembangan full-stack tingkat lanjut:** Deployment aplikasi dan pemisahan frontend-backend secara menyeluruh masih menjadi area pengembangan bagi anggota jalur Full-stack.

Keterampilan tersebut merupakan gap berdasarkan hasil survei mandiri, bukan hasil pengujian teknis langsung. Oleh karena itu, tingkat penguasaan aktual setiap anggota perlu dikonfirmasi selama pengerjaan proyek.

**Cara Mengatasi Kekurangan Skill**

Untuk mengatasi kekurangan tersebut, tim akan menerapkan beberapa langkah berikut:

1. **Pembagian tugas berdasarkan kemampuan awal:** Anggota Data Science berfokus pada pengolahan data, analisis, dan evaluasi model. Anggota Full-stack berfokus pada antarmuka web dan integrasi API. Anggota Gen AI berfokus pada pemanfaatan API Gen AI, penyusunan prompt, dan pengujian keluaran. Koordinator tim mengelola kebutuhan pengguna, scope, koordinasi teknis, dan integrasi keseluruhan.  
2. **Belajar melalui implementasi langsung:** Anggota mempelajari teknologi yang belum dikuasai dengan menerapkannya pada kebutuhan proyek, menggunakan dokumentasi resmi, contoh implementasi sederhana, dan pendampingan dari anggota lain.  
3. **Membangun integrasi sejak awal:** Tim menyepakati format data dan kontrak API sejak minggu pertama. REST API untuk model prediksi dikembangkan secara bertahap agar proses integrasi tidak baru dimulai setelah seluruh komponen selesai.  
4. **Menyederhanakan scope pengembangan:** Fokus awal dibatasi pada unggah dan validasi data, forecasting permintaan, rekomendasi stok, penyajian hasil melalui dashboard, serta satu fitur Gen AI untuk membantu menjelaskan hasil analisis. Fitur lanjutan seperti RAG, vector database, dan integrasi WhatsApp tidak menjadi prioritas.  
5. **Melakukan pengujian bertahap:** Tim menguji setiap komponen menggunakan data contoh sebelum mengintegrasikannya dengan data historis UMKM. Model dievaluasi menggunakan data uji dan metrik yang sesuai, sedangkan fitur aplikasi diuji menggunakan input valid, input tidak valid, dan skenario kegagalan layanan.  
6. **Menyesuaikan target dengan waktu yang tersedia:** Mengingat beberapa anggota hanya memiliki alokasi sekitar 3–5 jam per minggu, tugas dibagi menjadi bagian kecil dengan hasil yang jelas. Prioritas diberikan pada alur utama aplikasi yang dapat berjalan dari input data hingga penyajian rekomendasi, sebelum mengerjakan fitur tambahan.

**Pemeriksaan Kelayakan Timeline Capstone (4 Minggu)**

- [x] ~~Alur utama dapat dikembangkan dalam empat minggu.~~  
- [x] ~~Data atau data dummy dapat disiapkan.~~  
- [x] ~~Solusi dapat diuji tanpa integrasi ke sistem produksi UMKM.~~  
- [x] ~~Tim memiliki skill utama yang diperlukan.~~  
- [x] ~~Ketergantungan kepada pihak lain dapat dihindari atau dikelola.~~  
- [x] ~~UMKM bersedia menerima demonstrasi dan memberikan feedback.~~  
- [x] ~~Tim memiliki waktu untuk pengujian dan perbaikan.~~

**Kesimpulan pemilihan use case**

Use case ini dipilih karena perencanaan stok merupakan kebutuhan operasional yang berkaitan langsung dengan risiko keterlambatan pengiriman dan pemborosan produk di Boja Factory. Use case ini sesuai untuk dikembangkan menjadi prototipe yang memanfaatkan riwayat pesanan guna menghasilkan prediksi permintaan bulanan per produk dan rekomendasi stok. Pengembangan dibatasi pada alur utama tersebut agar realistis diselesaikan dalam empat minggu, dengan kelayakan prediksi dan ketersediaan data sebagai hal yang perlu diverifikasi sejak awal.

# **C. Judul Use Case**

**Prediksi Permintaan dan Rekomendasi Stok Sachet Jamu untuk Mengurangi Risiko Kekurangan dan Kelebihan Persediaan**

# **D. Ringkasan Use Case**

Admin Boja Factory mengalami kesulitan menentukan jumlah stok sachet jamu yang ideal ketika menjalankan proses perencanaan persediaan untuk memenuhi permintaan periode berikutnya. Masalah tersebut berpotensi menyebabkan kekurangan stok yang menghambat pemenuhan pesanan atau kelebihan stok yang meningkatkan risiko produk terbuang akibat masa simpan yang terbatas. Boja Factory mengharapkan sistem prediksi permintaan bulanan per produk yang dapat memberikan rekomendasi jumlah stok untuk membantu perencanaan produksi, dengan keberhasilan yang dapat dilihat melalui tingkat kesalahan prediksi pada data uji serta kesesuaian rekomendasi stok dengan kebutuhan operasional.

# **E. Latar Belakang**

**Produk atau Layanan Utama**

Boja Factory merupakan unit usaha Boja Group yang memproduksi jamu dalam kemasan sachet. Produk terdiri atas beberapa varian racikan, dengan sekitar 10 racikan utama yang diproduksi untuk memenuhi kebutuhan usaha sendiri dan mitra bisnis.

**Target Customer**

Pelanggan yang relevan dengan use case ini adalah unit usaha Boja Group yang menggunakan produk untuk operasional kafe serta mitra bisnis yang memesan produk untuk kebutuhan cabang-cabangnya. Salah satu mitra memiliki lima cabang di wilayah Sumatera.

**Kanal Penjualan atau Pelayanan**

Pemesanan produk dari mitra dilakukan melalui WhatsApp. Informasi pesanan selanjutnya digunakan dalam proses administrasi dan pemenuhan pesanan.

**Tools yang Digunakan Saat Ini**

Boja Factory telah menggunakan invoice dan spreadsheet untuk mendukung administrasi serta pencatatan riwayat pesanan. Analisis data masih dilakukan secara manual dan terkadang dibantu menggunakan ChatGPT.

**Gambaran Bisnis**

Boja Factory merupakan UMKM di Salatiga yang memproduksi jamu dalam bentuk sachet dengan berat sekitar 5 gram per sachet dan memiliki sekitar 10 varian racikan. Produk dipasarkan melalui kafe milik sendiri, Bojabhumi, serta jaringan kafe mitra yang memiliki lima cabang di Sumatera. Berdasarkan hasil wawancara, total pengiriman produk mencapai sekitar 25.000–30.000 sachet per bulan, dengan sebagian besar permintaan berasal dari jaringan kafe mitra.

Dalam operasionalnya, Boja Factory menerima pesanan melalui WhatsApp dan menggunakan sistem invoice serta spreadsheet untuk mencatat riwayat pesanan. Produksi dilakukan berdasarkan kebutuhan persediaan dan pesanan yang masuk, dengan kapasitas sekitar 2.000–3.000 sachet per hari. Sementara itu, pengiriman ke Sumatera dapat memerlukan waktu sekitar dua minggu. Produk jadi juga memiliki masa simpan yang relatif terbatas, sehingga perencanaan persediaan perlu mempertimbangkan keseimbangan antara ketersediaan produk dan risiko penumpukan stok.

# **F. Masalah Prioritas**

**Proses Bisnis Saat Ini**

Boja Factory menerima pesanan dari kafe milik sendiri dan jaringan kafe mitra melalui WhatsApp. Riwayat pesanan dicatat menggunakan invoice dan spreadsheet, kemudian digunakan sebagai salah satu acuan dalam menentukan kebutuhan produksi. Proses produksi meliputi persiapan bahan, pengolahan, dan pengemasan jamu ke dalam sachet. Produk yang telah selesai diproduksi selanjutnya dikirim kepada pihak pemesan. Karena pola pemesanan setiap cabang berbeda dan pesanan dapat masuk secara bersamaan, penentuan jumlah stok yang perlu disiapkan masih memerlukan analisis oleh admin.

**Masalah Utama**

Boja Factory belum memiliki dasar analisis yang memadai untuk menentukan jumlah stok sachet siap jual yang ideal untuk setiap produk berdasarkan perkiraan permintaan periode berikutnya. Persediaan yang terlalu sedikit berisiko menyebabkan kekurangan produk ketika pesanan meningkat, sedangkan persediaan yang terlalu banyak meningkatkan risiko produk tidak terjual atau terbuang akibat masa simpan yang terbatas.

**Contoh Kejadian**

Berdasarkan hasil wawancara, terdapat kejadian ketika hampir 500 produk berisiko terbuang karena berbau apek. Selain itu, Boja Factory juga mengalami kendala keterlambatan pengiriman akibat produksi yang baru dilakukan ketika stok mulai menipis. Dalam kondisi tersebut, mitra dapat mengalami kekosongan pasokan selama proses produksi dan pengiriman berlangsung. Angka hampir 500 produk tersebut merupakan jumlah yang disampaikan dalam wawancara; waktu kejadian dan rincian unitnya belum terverifikasi lebih lanjut.

**Frekuensi Masalah**

Kendala dalam menentukan stok ideal merupakan persoalan operasional yang berkaitan dengan fluktuasi permintaan dan perbedaan pola pemesanan antar cabang. Keluhan mengenai keterlambatan pengiriman disebut lebih sering terjadi dibandingkan kasus produk terbuang. Namun, frekuensi pasti kejadian kekurangan stok maupun kelebihan stok belum diketahui karena belum tersedia pengukuran berkala yang terverifikasi.

**Pihak yang Terdampak**

Pihak yang terdampak secara langsung adalah admin Boja Factory yang bertanggung jawab mencatat pesanan dan membantu perencanaan persediaan, serta tim produksi yang perlu menyesuaikan jadwal dan jumlah produksi. Kafe mitra dan kafe milik sendiri juga terdampak ketika stok produk tidak mencukupi untuk memenuhi kebutuhan penjualan.

**Dampak terhadap Bisnis atau Customer**

Kekurangan stok dapat menyebabkan keterlambatan pemenuhan pesanan, kekosongan produk di kafe, dan keluhan dari mitra. Sebaliknya, kelebihan stok meningkatkan risiko produk terbuang karena masa simpannya terbatas. Kondisi tersebut dapat mengganggu efisiensi produksi, distribusi, dan pengelolaan persediaan. Berdasarkan wawancara, kegagalan dalam satu batch produksi juga berpotensi menimbulkan kerugian sekitar Rp 10–20 juta, meskipun angka tersebut tidak secara khusus menunjukkan kerugian akibat kesalahan perencanaan stok.

**Penanganan Saat Ini**

Admin menggunakan riwayat pesanan pada invoice dan spreadsheet sebagai acuan untuk memperkirakan kebutuhan produk. Analisis masih dilakukan secara manual dan terkadang dibantu dengan ChatGPT. Namun, pola pemesanan antar cabang yang berbeda serta pesanan yang dapat masuk secara bersamaan membuat penentuan jumlah stok ideal untuk setiap produk masih menjadi tantangan. Belum terdapat mekanisme prediksi permintaan yang terstruktur dan secara khusus memberikan rekomendasi jumlah stok siap jual per produk.

# **G. Target Pengguna**

**Pengguna Utama**

Admin Boja Factory yang bertanggung jawab mencatat pesanan dan membantu menentukan kebutuhan stok sachet jamu untuk periode berikutnya.

**Pengguna Lain yang Terlibat**

Tim produksi Boja Factory yang menggunakan rencana kebutuhan stok sebagai acuan untuk menyesuaikan jumlah dan jadwal produksi.

**Penerima Manfaat**

Boja Factory sebagai bisnis, serta kafe milik sendiri dan kafe mitra sebagai pihak yang membutuhkan ketersediaan produk untuk memenuhi permintaan pelanggan.

# **H. Tujuan dan Outcome Bisnis**

**Tujuan Utama**

Use case ini bertujuan membantu admin Boja Factory untuk memperkirakan permintaan bulanan setiap produk sachet jamu dan menentukan rekomendasi jumlah stok yang perlu disiapkan, sehingga perencanaan persediaan dan produksi dapat dilakukan dengan lebih terarah serta risiko kekurangan maupun kelebihan stok dapat dikurangi.

**Outcome yang Diharapkan**

* Tersedianya prediksi permintaan bulanan untuk setiap produk sachet jamu berdasarkan data historis yang tersedia.  
* Tersedianya rekomendasi jumlah stok siap jual untuk membantu admin merencanakan persediaan dan produksi.  
* Tersedianya informasi evaluasi performa prediksi menggunakan metrik yang sesuai pada data uji, sebagai dasar untuk menilai kelayakan hasil prediksi dalam mendukung pengambilan keputusan.

# **I. Arah Solusi dan Scope MVP**

**Arah Solusi**

Mengembangkan aplikasi web yang membantu admin Boja Factory memperkirakan permintaan bulanan untuk setiap produk sachet jamu dan memperoleh rekomendasi persediaan untuk periode berikutnya. Sistem memanfaatkan data historis pesanan untuk menghasilkan prediksi permintaan, yang kemudian dapat dijadikan bahan pertimbangan dalam perencanaan persediaan dan produksi.

Aplikasi dilengkapi fitur Generative AI untuk membantu menjelaskan hasil prediksi dan rekomendasi berdasarkan keluaran analisis yang dihasilkan sistem. Pemrosesan data dan penyajian hasil prediksi dilakukan melalui komponen backend dan REST API yang menghubungkan model prediksi dengan aplikasi web.

Rekomendasi stok dihitung berdasarkan hasil prediksi serta data persediaan dan aturan operasional yang tersedia. Apabila data stok aktual tidak tersedia, sistem membatasi hasilnya pada estimasi permintaan dan tidak mengklaim dapat menentukan kebutuhan tambahan stok secara akurat. Sistem berfungsi sebagai alat bantu pengambilan keputusan, bukan pengganti keputusan admin.

**Pengguna Utama MVP**

Admin Boja Factory yang bertanggung jawab mengelola riwayat pesanan dan membantu perencanaan persediaan produk.

**Masalah Utama yang Diselesaikan**

Belum adanya mekanisme prediksi permintaan yang terstruktur untuk membantu menentukan kebutuhan stok sachet jamu per produk pada periode berikutnya. MVP berfokus pada penyediaan prediksi dan rekomendasi stok agar admin memiliki dasar yang lebih terukur dalam merencanakan persediaan.

**Alur Utama MVP**

1. Admin memasukkan atau mengunggah data historis pesanan ke dalam sistem.  
2. Sistem memvalidasi format dan kelengkapan data yang diperlukan.  
3. Sistem mengolah data yang tersedia dan memperkirakan permintaan bulanan untuk produk yang memiliki data memadai.  
4. Sistem menampilkan hasil prediksi permintaan beserta rekomendasi jumlah stok siap jual untuk periode berikutnya.  
5. Admin menggunakan hasil tersebut sebagai bahan pertimbangan dalam menentukan kebutuhan persediaan dan rencana produksi.

**Cakupan MVP**

* Input atau unggah data historis pesanan dengan format yang telah ditentukan.  
* Validasi dan pemrosesan data untuk menyiapkan data yang layak digunakan dalam prediksi.  
* Prediksi permintaan bulanan dan rekomendasi jumlah stok siap jual untuk produk dengan data yang memadai.  
* Tampilan hasil prediksi dan rekomendasi stok yang dapat digunakan admin sebagai bahan pertimbangan perencanaan persediaan.  
* Penyediaan REST API untuk menjalankan model prediksi dan mengirimkan hasilnya ke aplikasi web.  
* Fitur Generative AI melalui API yang membantu menjelaskan hasil prediksi dan rekomendasi berdasarkan keluaran sistem, dengan pengujian terhadap konsistensi jawaban dan penanganan input di luar konteks.

**Bentuk Demonstrasi kepada UMKM**

Demonstrasi prototype mencakup tiga skenario utama. Pertama, skenario normal, yaitu sistem menerima data yang valid, menghasilkan prediksi permintaan, menampilkan rekomendasi stok sesuai data yang tersedia, dan memberikan penjelasan melalui fitur Generative AI. Kedua, skenario input tidak valid, yaitu sistem mendeteksi kesalahan format atau kelengkapan data dan menampilkan pesan yang membantu admin memperbaikinya. Ketiga, skenario data tidak memadai, yaitu sistem menginformasikan keterbatasan data dan tidak memaksakan prediksi yang tidak didukung oleh data.

Fitur Generative AI diuji untuk memastikan penjelasannya sesuai dengan hasil analisis yang dihasilkan sistem, tidak mengarang angka prediksi, serta dapat menangani pertanyaan di luar konteks. Pengujian dilakukan menggunakan skenario yang disiapkan tim dan hasilnya didokumentasikan sebagai bagian dari evaluasi prototype.

**Di Luar Scope**

* Integrasi otomatis dengan WhatsApp, invoice, atau sistem pencatatan pesanan yang sudah digunakan Boja Factory.  
* Prediksi permintaan secara terpisah untuk setiap cabang mitra.  
* Peramalan kebutuhan bahan baku dan pengelolaan persediaan bahan baku.  
* Otomatisasi proses produksi, pengemasan, dan pengiriman.  
* Pengembangan fitur pemasaran atau peningkatan penjualan kafe.  
* Penggantian sistem operasional Boja Factory secara menyeluruh.  
* Jaminan bahwa rekomendasi sistem akan menghilangkan kekurangan stok, kelebihan stok, atau keterlambatan pengiriman.

# **J. Hasil yang Diharapkan**

Pada akhir capstone, tim diharapkan menghasilkan:

1. **Prototype aplikasi web** yang membantu admin Boja Factory memperkirakan permintaan bulanan sachet jamu per produk dan melihat rekomendasi jumlah stok siap jual.  
2. **Model prediksi permintaan** yang telah melalui proses pelatihan dan evaluasi menggunakan data yang tersedia, disertai penjelasan mengenai metrik evaluasi serta keterbatasannya.  
3. **Evaluasi dan dokumentasi perbandingan model**, yang mencakup minimal dua model forecasting, penggunaan metrik evaluasi yang sama, hasil pengujian pada data yang tidak digunakan untuk pelatihan, serta alasan pemilihan model yang digunakan pada aplikasi.  
4. **REST API dan fitur Gen AI terintegrasi**, yang memungkinkan model prediksi diakses oleh aplikasi web serta menyediakan penjelasan hasil analisis melalui API Gen AI. Integrasi dilengkapi pengujian terhadap alur normal dan kondisi kegagalan yang relevan.  
5. **Alur pengolahan data yang dapat didemonstrasikan**, mulai dari input data historis pesanan, pemrosesan data, prediksi permintaan, hingga penyajian rekomendasi stok.  
6. **Dokumentasi dan panduan penggunaan singkat** yang menjelaskan cara memasukkan data, membaca hasil prediksi, memahami rekomendasi stok, serta mengetahui keterbatasan sistem.  
7. **Demonstrasi prototype dan evaluasi hasil** untuk menilai kesesuaian fungsi aplikasi dengan kebutuhan Boja Factory serta memperoleh masukan untuk pengembangan lebih lanjut, apabila sesi evaluasi bersama UMKM dapat dilakukan.

Hasil capstone merupakan prototype atau MVP untuk demonstrasi dan validasi. Penggunaan dalam operasional produksi memerlukan evaluasi dan pengembangan lebih lanjut.

# **K. Indikator Keberhasilan**

**Indikator Validasi selama Capstone**

* **Fungsi Aplikasi**  
  Aplikasi dapat menerima dan memvalidasi data historis pesanan, memproses data yang layak digunakan, serta menampilkan hasil prediksi permintaan, rekomendasi stok, dan penjelasan melalui fitur Generative AI. REST API dapat menghubungkan model prediksi dengan aplikasi web, sedangkan data yang tidak valid atau tidak memadai ditangani secara tepat.  
* **Performa Model**  
  Minimal dua model forecasting dibandingkan menggunakan metrik evaluasi yang sama pada data uji yang terpisah dari data pelatihan. Hasil evaluasi, dasar pemilihan model, dan keterbatasannya didokumentasikan menggunakan metrik yang sesuai, seperti MAE atau WAPE apabila karakteristik data memungkinkan.  
* **Kegunaan Rekomendasi**  
  Hasil prediksi dan rekomendasi stok dapat dipahami serta relevan sebagai bahan pertimbangan perencanaan persediaan. Fitur Generative AI diuji untuk memastikan penjelasannya sesuai dengan hasil analisis, tidak mengarang angka, dan dapat menangani pertanyaan di luar konteks. Penilaian kegunaan dilakukan melalui peninjauan hasil dan masukan pihak UMKM apabila memungkinkan.  
* **Kesiapan Demonstrasi**  
  Prototype dapat diakses secara online dan didemonstrasikan melalui alur utama, mulai dari input data hingga penyajian hasil prediksi, rekomendasi stok, dan penjelasan Gen AI. Demonstrasi mencakup skenario normal, data tidak valid, dan data tidak memadai, serta didukung dokumentasi dan panduan penggunaan.

**Potensi Indikator Bisnis Jika Solusi Diimplementasikan**

1. Perubahan jumlah kejadian produk tidak tersedia ketika dibutuhkan untuk memenuhi pesanan.  
2. Perubahan jumlah produk yang tidak terjual atau terbuang akibat masa simpan yang terbatas.  
3. Kesesuaian antara jumlah stok yang direncanakan dengan kebutuhan aktual pada periode berikutnya.  
4. Perubahan frekuensi keterlambatan pengiriman yang berkaitan dengan kekurangan stok dan waktu produksi.

Nilai awal (*baseline*) dan target kuantitatif untuk indikator bisnis tersebut belum ditetapkan. Penetapannya memerlukan data historis yang memadai dan kesepakatan dengan Boja Factory. Indikator bisnis tersebut merupakan potensi manfaat yang perlu dievaluasi setelah implementasi, bukan hasil yang dijamin oleh prototype capstone.

# **L. Data dan Referensi**

**Website UMKM:**  
https\://bojabhumi.com

**Media sosial UMKM:**  
https\://instagram.com/bojabhumi

**Dokumen atau Contoh Proses**

Tim memiliki rekaman dan transkrip wawancara yang menjelaskan alur pesanan, penggunaan invoice, pengelolaan gudang, dan proses produksi. Contoh spreadsheet riwayat pesanan, invoice, serta *production plan* belum diperiksa secara langsung.

**Data yang Dapat Digunakan:**

Riwayat pesanan yang tercatat dalam spreadsheet dan sistem invoice disebut tersedia dan dapat dibuka untuk keperluan analisis, dengan pengecualian informasi nama bahan di balik kode resep. Namun, periode historis, struktur kolom, satuan pencatatan, serta ketersediaan catatan stok dan produk terbuang masih perlu diverifikasi sebelum data digunakan untuk pengembangan model prediksi.

**Data yang Tidak Tersedia atau Tidak Dapat Digunakan**

Nama bahan di balik kode resep tidak diberikan karena resep disimpan dalam bentuk kode, misalnya A1. Ketersediaan dan kelengkapan data stok gudang, produksi harian, serta catatan produk terbuang belum terverifikasi sehingga belum dapat dipastikan apakah data tersebut bisa digunakan dalam pengembangan solusi.

**Sumber Data Alternatif**

Tim mengusulkan penggunaan data contoh berlabel *dummy* atau data sintetis untuk memeriksa alur aplikasi dan kebutuhan demonstrasi apabila data historis UMKM belum mencukupi. Data alternatif tersebut tidak digunakan sebagai bukti kinerja model terhadap kondisi bisnis Boja Factory yang sebenarnya.

**Ketentuan penggunaan data:**

Nama bahan di balik kode resep tidak boleh diungkapkan. Nama mitra besar juga tidak boleh disebutkan karena terikat perjanjian dengan mitra. Ketentuan mengenai penyimpanan, penyamaran, akses, dan penayangan data selama pengembangan maupun demonstrasi perlu disepakati dengan Boja Factory. Masa simpan produk yang disebutkan sekitar satu bulan juga perlu dikonfirmasi lebih lanjut untuk setiap produk sebelum digunakan sebagai pertimbangan dalam rekomendasi stok.

# **M. Asumsi dan Batasan**

* Tim mengasumsikan bahwa riwayat pesanan yang tersedia dapat digunakan untuk memperkirakan permintaan bulanan per produk. Asumsi ini perlu diverifikasi melalui pemeriksaan struktur, kelengkapan, dan panjang data historis. Tim juga mengasumsikan bahwa rekomendasi stok dapat membantu perencanaan persediaan, tetapi rumus dan parameter rekomendasi perlu disesuaikan dengan data serta kebutuhan operasional yang tersedia.  
* Periode historis, konsistensi pencatatan, struktur kolom, dan kelengkapan riwayat pesanan belum diperiksa. Ketersediaan data stok aktual, produksi harian, produk terbuang, serta pesanan yang tidak terpenuhi juga belum terverifikasi. Jika data tidak mencukupi untuk melatih dan mengevaluasi model secara layak, cakupan produk yang diprediksi atau pendekatan yang digunakan perlu disesuaikan. Data dummy atau sintetis hanya digunakan untuk menguji alur aplikasi, bukan untuk membuktikan kinerja prediksi pada kondisi bisnis sebenarnya.  
* Tim belum memeriksa secara langsung sistem invoice, spreadsheet pesanan, dan dokumen perencanaan produksi. Akses terhadap data akan mengikuti izin dan batasan yang diberikan Boja Factory. Nama bahan di balik kode resep dan identitas mitra yang bersifat rahasia tidak akan diungkapkan dalam aplikasi, dokumentasi, maupun demonstrasi.  
* Pengembangan dibatasi pada MVP yang ditargetkan memiliki alur utama berjalan paling lambat pada minggu ketiga, sedangkan minggu keempat digunakan untuk pengujian, demonstrasi, pengumpulan feedback, perbaikan, dan dokumentasi. Oleh karena itu, fitur difokuskan pada input data historis, validasi dan pemrosesan data, prediksi permintaan bulanan, serta rekomendasi jumlah stok siap jual.  
* Prototype digunakan sebagai alat bantu pengambilan keputusan dan demonstrasi konsep, bukan sebagai sistem operasional yang menggantikan keputusan admin. Hasil prediksi dan rekomendasi stok tidak menjamin hilangnya kekurangan stok, kelebihan stok, atau keterlambatan pengiriman. Kelayakan hasil bergantung pada kualitas data dan performa model yang diperoleh dari pengujian. Penggunaan untuk keputusan produksi secara langsung memerlukan evaluasi lebih lanjut.  
* Pengembangan selanjutnya dapat mencakup integrasi dengan sistem pencatatan pesanan, penggunaan data stok aktual dan produksi, pencatatan produk terbuang, serta evaluasi dampak rekomendasi terhadap kondisi persediaan. Prediksi per cabang dan peramalan kebutuhan bahan baku juga dapat dipertimbangkan apabila tersedia data yang memadai dan kebutuhan tersebut telah disepakati dengan Boja Factory.

# **N. Keterlibatan dan Tindak Lanjut UMKM**

**PIC untuk tindak lanjut:**  
Ismail Nuralamsyah

**Kontak PIC:**  
082316426172

**UMKM bersedia memberikan klarifikasi tambahan:**  
Ya

**UMKM bersedia menerima demonstrasi:**  
Ya

**UMKM bersedia mencoba prototype jika memungkinkan:**  
Ya

**UMKM bersedia memberikan feedback atau penilaian:**  
Ya

**Catatan tindak lanjut:**  
Tindak lanjut lewat WhatsApp atau pertemuan berikutnya dengan pemetaan data yang sudah ada, dll.

# **O. Konfirmasi Akhir**

Sebelum dokumen digunakan sebagai acuan capstone, pastikan:

* Dokumen hanya berisi satu use case utama.  
* Masalah berasal dari hasil wawancara.  
* Masalah menjadi prioritas bagi UMKM.  
* Masalah memiliki dampak yang jelas.  
* Pengguna yang terdampak sudah diketahui. Admin sudah disebut, orangnya belum.  
* Use case sesuai dengan skillset anggota tim. Perlu pemetaan skill seluruh tim.  
* Use case feasible dikerjakan dalam empat minggu. Perlu verifikasi data dan kemampuan tim.  
* Scope telah dipersempit menjadi satu MVP. Sudah diusulkan; perlu konfirmasi PIC.  
* Tim memiliki waktu untuk melakukan demonstrasi dan perbaikan. Usulan minggu keempat; jadwal UMKM belum disepakati.  
* Bagian di luar scope sudah ditentukan.  
* Data atau referensi yang diperlukan sudah diketahui. Sumber disebut tersedia; kelengkapan data belum diperiksa.  
* Indikator keberhasilan dapat dinilai. Metode diusulkan; baseline dan target perlu disepakati.  
* PIC UMKM sudah ditentukan. Belum dikonfirmasi.  
* UMKM bersedia menerima demonstrasi dan memberikan penilaian. Belum dikonfirmasi.  
* Dokumen tidak menjanjikan implementasi produksi atau adopsi wajib.

*Thank You*

Get in touch

| ![][image1] | capstone@student.devacademy.id | ![][image2] | @dicoding |
| :---- | :---- | :---- | :---- |
| ![][image3] | \+62 851-7342-2702 \- Denada | ![][image4] | Dicoding Indonesia |

[image1]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAC1klEQVR4Xr1XvWsUQRQ/C7+IdoJaarQyhZBC7azU3M6c1cUIsRK0shBUcrsnHEKIf4Cgl9jbhfSCH4T41YhiYxnBQgUhJEJOkOf7vdmNuzOz695XHvy42Xkf85vZN2/fVSolhe7U9lOkL1OoFhjvGN8p1L8NMFZvKVLzFAZTsLX9exYKzx/m4A8ZvxhUErBdoJnaMTteaaGb9b28u3scaMOzQEnICd2nGxO77fiFAubU0B/dgD1jhcLaQXsdr1BYPUkN9c0TpF984fwYs9fLiNn5UBZPsJp7EtQ6u4cN3nucBo1X3pyIE842Hg4iNWctLlfNzvYOgW1DPe0LiGFqRTZ2c2I0RUDuedpgkxrVUymOfQkXsNPxhtKnMG+UqHBOkdHPMgEa+irPtbsC+2RicExrkxvUqu8DO5TXtIIRLIlTpC7RrXMjSBqKgseuXQ5gCx/4cgxDIFhy7EI9ieNHbbcUMYFQPWF8SN4X7+o62UeZRQc2Yss+4ssxCgi0sQg+LEUEMLfGJ3VR5maCcZL7bPuor5x0Z4xN9QI//4znCwio11jkh6twCAB/mHFElcoOul09xM/LKd2yzEEHG7Hd0uUT4KKHRTxH6iWQYFES99r4Th4/EGBsknnRY59PgG9bLwSAz3RXn4CN2DXVcd7NJ48d8F8CZV+BjTW2mzbA2NEnyCcQv4IySdgP8glIEkobZSu2i0DwCIopj2J7CERBvbAUc1G54pTYrhFMm1jquUVgHZUSOuzUroYdfEBEOQBBgZKY2U22/xmgE3I+mfI8rM/xJjX1kRRHnAJ3r1mj4SHSs5nFhYBUNv3SMR48VrwtGQQNI0n36jgNCvlNaSKctWM0HBKr6fJdKNTSB9jhhSdIryj/xyQR0wWpOXKuT1fAdZ7l1muXHb+0cANyNC7XdtdchHUpQvZV60fQQHLQSdRv/n1D5h8UTqdjxjyH7prL61aFKyF/AalOA5OyTlikAAAAAElFTkSuQmCC>

[image2]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAADbUlEQVR4XrVWO28TQRC2oOAhoOMRIQoQ0IHEP6BAMvbuGSEwCQ2I9BQUgO/OoCOFCQ5QBsLjx1CAIdBECAkKmkQIAVICmEQEimEe68ft7cVnO4z0yeedx87uzM5MLpeRICrsgNA7D4F+jJhFfIXA+yOgb1wL9SMI1BhcK2239Qcm8IuH0fhTxDICMmIZQvUEqvqQbS8zwZXyFjzdXTT217FBRvDt1CE6vtm2vyaR56j4NmlwYDQgyI/Y+zgJKqVjIDG1jQyLBQhKR+39YmRO/j82b2EBrhb32PsyScx7XvtPxEeBeodZ/4ZB3+11lrH1utGAy4VN9v45k3C2MHAihfoOhuagrZNGJMs6koRJm6G6FVeQp+bIdjKg8iwTntqH3+OI68jzkTcZB60hz9eXSJZ1UDfFiWYsFCDv3BYiBybFQXUR/68k+alYIR1ju+7gk+1p2ZwqXFqR4aukk2fd3PsOVW8/VNUJ1iFdSWyHrP4FUXlbzpRXm0n4Ya5x3MFbxBNOoe4ZhuTPEsb9M0TeVnac5DAc5hbciRnqUWJSbU8yMaONsm+tv4Lo9C7mlcsbCSJX2o3OvmYn0Hkj6xsb9Dps+whvhpjUWBxM/Z6Vfe9m19oibU5Xx7WekolA37SGicVhaMmjrnHgg8M+oUHMbw4G0NsWZW+iY1BN8ZpsHpfHTigO63uddW9CbHCdSO7h6y/kwGqCIZgz3te6FM5CFG0AObkt3+SQhKrctVYzNuYc8oTfgzrgSqom8wZwIHsIMNuNwWTitkIQqPtd8plC0E8SLnG2U8KJEyYJcRLitfxI/0nIY1SCQUh7hrOtMspXjhA53JwbU0y2xzNUD+l6xpIMxhqFCE9J2U7x5pjztbfefgc9C5Eq52iAhHUrxTFkK8XsoetdC+rMH6QZBfqCnD6lzZukFQfYS1fbxLVK8aQ4iaehVistt0qdMgZes9uxVwBnm8enX1EH2g6IcGrblMm2jxHbHCh9og71bVsnR6Mz8PTqUOiAnl2vkcxVJbvx3DmSEUkz0fMOpfXCJ3R4r71vjGh0Bh6hE8rDYh5uFI/Y+zkJ/MJOjOEzh5FB8SJ1HE8jihNNr0DvNWkwK6jR1VJjnoXMkDEN/TmCst5M4qkNQzIF6VGq32j8JXUyc8JV+ca1QD/A33PtCpeB/gHDDxqh4a9XLgAAAABJRU5ErkJggg==>

[image3]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAC10lEQVR4XrWXS2sUQRCAR0TwDeJBUBDf3kT0ByiCSjLdgx5G0Zsg4kEQQeLO9B72FkxyFOPzB3jwJ+ghCvGkrl58HBVcJSjKRhIRy6rumdnZ7p5nJgUfDF3VXdWv6hrHKSkw5m2AkJ8Hwe5ByJ4hH5H5iA+yjXSCnyNbvX9tgba3H4T7AB38RqAkZHsf2myvPl5pgWv+GpzxFPLH4qAksu8EdI6u1sfPFWh5eyDgb8wBa9OF9shu3Y9VIBw9CAH7ahlkqfRobN3fkKiZL4vzmF7mStA+4Sl+benUNG/pfOn+HQjcSYtxzE9k1tJeD8Fuas5H9+Wc9h+oOwSOswK/b1n0dVik7R4EoO65bqQIXC+xazIITFpqUJnhMpIMnokkykhUEPy2YVudPnT89Y5MnaYy5qEeAAmE3gGLbXUEO+tEud1UStxHhvMxbyuo3G+xr4p7B2cjHxaLklGEX+DS4VWJ8+D0ZmjMOcFfUAD0qlmUEcL1kwBCftHQLwVMehRA31CkEewl+P5KGUDr1A5s+27Y1GehOABCsMvJKrT5sZycURUZQP4WKH5RskqCCNgFbPtnsatGtAXZh3CYLnRGNiZBqPPwV7P5hlf0OFAxYva3MVtwDXX40/RDgtfoJLbPRfo5yg+yXWXMabO/wXRRIrIxAy13UxKEYNuQK3g2dsZtpYOgG5abirN5V1hcOFEQAXti6U/04fqJdcqw/J6lWcAtEdDhazW/icANvh3tPln6IvzuwBCrV6An0jAqxWfkKu7/lpRvvCn8CGQ6p+fY3ZW2p1WYsBhWAW+E+xxn9hio6jH1AwQbH3IuA6CSLGSvDOOmoWrbVpKRUMEIsnq1dGyGnrH0usiyfHmCKC7LY4lWomsZpB5UbRfNXJfoTNDBrHs7iEWqgCv/mqVF/qyodE1/wbqDLOZln6yfkDpCBSTVcFRGAaXjkL0H9ZQT9D2jdPyMLDZLyn9relOBGKnspAAAAABJRU5ErkJggg==>

[image4]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAACsUlEQVR4Xr1WO4gUQRAdIxVUBBUUwUDQTMFQEM5Mdqd70WD9hMZyiOB6NzMKY6JwCGJynr/QyMTEzECT20MEA40MBG9VOMXIO3A1KKu6Z/emq3q82dlPwWNnuqqrXk9V11YQlBRIazsg0RcgVo8QbxDfIdZ/LOgZ1xL1EOLwPFxrbOf7KwtE9cPo/AliDQElsQZJ+Biuq0PcX2mBK82teLo76OyvJ0BJmK8zB+nJLdz/f4WY48b30mFltCE+tY/H8QrMNo6BzSl3Miw6EDeO8niOZCcfR/AeOtCq7+Vxjdicez87Fd9HRNejq4I2TNc28/hBVnDc+BWkp3ca/Yw+gO+fPDaDIwlvusHtVZPVHqm6YxeHM8KmGn45qQB7z7kREbiYi49E9V1hUxl63jqlDlfUZCK1YjobVi++X0b8FjbVsQppc1uQtVeunAwSdY4+P/V2qbQGL2zee1DvMt1Ld10v4dpnoK8U6Sk81Al8biG+CJ8O9AMiQH8sHiUi0ledGojVU7POqhhJTEN0Zld+zaynejem8YPwu05giZz+kIoBCQTBpvx7XpDAceG371+tkNPiBlOSQKa7hF/iOf16dNTIpH8s6pEQsDfF2Tfl6tUz4TtHYPgUROoe29ty9GZQ8fm3KRhFES6wvekG+h7axewmQiBckPmbJIEkbAbUDoHaIleOn4BtxcaABkhpMF4CmPp1AzMJmQFyUgS6MBsezNuQ8zlBgEaoRL3tI1Y/7br+xtbZGLeBPlG3neCGAI7OYKZXQWLUWPSOZCQ0paDBsmfTqPAVT7+fx3UkGz46ns3DYhlu1I/weF6BqLYH8/ja46QqFgvH8SKhPFG1Q1GPKAf6o7tVmPMyYutCz8NgRFZp2hFXbRgxHRNnOHuncQQzA6s5Ydc+m7HsPv6e7Xe4EvIPRJWjd06GF4UAAAAASUVORK5CYII=>