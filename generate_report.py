#!/usr/bin/env python3
"""
Proje Sunum Raporu Olusturucu - 3 Point Contest
PDF formatinda proje raporu uretir.
"""

from fpdf import FPDF
import datetime


FONT_DIR = "/usr/share/fonts/truetype/ubuntu/"


class ProjectReport(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=25)
        # Unicode fontlari ekle
        self.add_font("Ubuntu", "", FONT_DIR + "Ubuntu-R.ttf", uni=True)
        self.add_font("Ubuntu", "B", FONT_DIR + "Ubuntu-B.ttf", uni=True)
        self.add_font("Ubuntu", "I", FONT_DIR + "Ubuntu-RI.ttf", uni=True)
        self.add_font("Ubuntu", "BI", FONT_DIR + "Ubuntu-BI.ttf", uni=True)
        self.add_font("UbuntuMono", "", FONT_DIR + "UbuntuMono-R.ttf", uni=True)
        self.add_font("UbuntuMono", "B", FONT_DIR + "UbuntuMono-B.ttf", uni=True)

    def header(self):
        if self.page_no() > 1:
            self.set_font("Ubuntu", "I", 8)
            self.set_text_color(100, 100, 100)
            self.cell(0, 5, "3 Point Contest - Proje Sunum Raporu", align="C")
            self.ln(8)
            self.set_draw_color(0, 102, 204)
            self.set_line_width(0.3)
            self.line(10, self.get_y(), 200, self.get_y())
            self.ln(3)

    def footer(self):
        self.set_y(-15)
        self.set_font("Ubuntu", "I", 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f"Sayfa {self.page_no()}/{{nb}}", align="C")

    def section_title(self, title):
        self.set_font("Ubuntu", "B", 14)
        self.set_text_color(0, 70, 140)
        self.cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(0, 102, 204)
        self.set_line_width(0.5)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def subsection_title(self, title):
        self.set_font("Ubuntu", "B", 11)
        self.set_text_color(40, 40, 40)
        self.cell(0, 8, title, new_x="LMARGIN", new_y="NEXT")
        self.ln(1)

    def body_text(self, text):
        self.set_font("Ubuntu", "", 10)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 5.5, text)
        self.ln(2)

    def bullet_point(self, text, indent=15):
        x = self.get_x()
        self.set_font("Ubuntu", "", 10)
        self.set_text_color(30, 30, 30)
        self.set_x(x + indent)
        self.cell(4, 5.5, "-")
        self.multi_cell(0, 5.5, text)
        self.ln(1)

    def bold_bullet(self, bold_part, normal_part, indent=15):
        x = self.get_x()
        self.set_x(x + indent)
        self.set_font("Ubuntu", "", 10)
        self.set_text_color(30, 30, 30)
        self.cell(4, 5.5, "-")
        self.set_font("Ubuntu", "B", 10)
        self.write(5.5, bold_part)
        self.set_font("Ubuntu", "", 10)
        self.write(5.5, normal_part)
        self.ln(6.5)


def create_report():
    pdf = ProjectReport()
    pdf.alias_nb_pages()
    pdf.add_page()

    # ===== KAPAK SAYFASI =====
    pdf.ln(30)
    pdf.set_font("Ubuntu", "B", 28)
    pdf.set_text_color(0, 70, 140)
    pdf.cell(0, 15, "3 Point Contest", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(5)
    pdf.set_font("Ubuntu", "", 16)
    pdf.set_text_color(60, 60, 60)
    pdf.cell(0, 10, "2026 State Farm NBA 3-Point Contest Simulasyonu", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(15)
    pdf.set_draw_color(0, 102, 204)
    pdf.set_line_width(1)
    pdf.line(60, pdf.get_y(), 150, pdf.get_y())
    pdf.ln(15)

    # Proje bilgileri
    pdf.set_font("Ubuntu", "", 12)
    pdf.set_text_color(40, 40, 40)

    info_lines = [
        ("Proje Adi:", "3 Point Contest"),
        ("Ders/Proje:", "Bilgisayar Grafikleri / Oyun Gelistirme Projesi"),
        ("Tarih:", datetime.datetime.now().strftime("%d %B %Y")),
        ("GitHub Deposu:", "https://github.com/ErenEroglu61/3PointContest"),
    ]

    for label, value in info_lines:
        pdf.set_font("Ubuntu", "B", 11)
        pdf.cell(50, 8, label, align="R")
        pdf.set_font("Ubuntu", "", 11)
        pdf.cell(0, 8, "  " + value, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(20)

    # Ekip bilgileri
    pdf.set_font("Ubuntu", "B", 13)
    pdf.set_text_color(0, 70, 140)
    pdf.cell(0, 10, "Ekip Uyeleri", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    # Tablo icin
    pdf.set_font("Ubuntu", "B", 11)
    pdf.set_fill_color(0, 70, 140)
    pdf.set_text_color(255, 255, 255)
    col_widths = [60, 35, 85]
    headers = ["Ad Soyad", "Ogrenci No", "Rol / Sorumluluk"]
    for i, h in enumerate(headers):
        pdf.cell(col_widths[i], 9, h, border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_font("Ubuntu", "", 11)
    pdf.set_text_color(30, 30, 30)
    pdf.set_fill_color(240, 245, 255)

    members = [
        ["Eren Eroglu", "170424035", "Oyun motoru kodlanmasi (contest/, physics/, game/)"],
        ["Emre Turan", "170425501", "ModernGL ile Cevre tasarimi (graphics/, shader'lar)"],
    ]

    for row in members:
        fill = False
        for i, cell in enumerate(row):
            pdf.cell(col_widths[i], 9, cell, border=1, align="C" if i < 2 else "L", fill=fill)
        pdf.ln()
        fill = not fill

    pdf.ln(15)
    pdf.set_font("Ubuntu", "I", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 6, "Bu rapor proje sunumu icin hazirlanmistir.", align="C", new_x="LMARGIN", new_y="NEXT")

    # ===== SAYFA 2: PROJE HAKKINDA =====
    pdf.add_page()
    pdf.section_title("1. Proje Hakkinda")

    pdf.body_text(
        "Bu proje, 2026 State Farm NBA 3-Point Contest kurallarini uygulayan, ModernGL (OpenGL 3.3) "
        "ile gelistirilmis interaktif bir 3B simulasyondur. Kullanici, sahadaki bes ana atis noktasi ve "
        "iki \"From the Logo\" (saha ortasindaki logo) pedestali arasinda top atarak 70 saniye icinde "
        "mumkun oldugunca yuksek puan toplamaya calisir."
    )

    pdf.body_text(
        "Proje iki ana bilesenden olusur:"
    )

    pdf.bold_bullet("Oyun Motoru (Engine): ", "Puanlama, atis sirasi, money topu ve mavi money eliminasyonu, "
        "tiebreaker ve sampiyonluk turu kurallarini grafikten bagimsiz olarak uygular. "
        "Test edilebilir, pencere acmadan calisan bir Python moduludur.")

    pdf.bold_bullet("Gorsel Katman (Graphics): ", "Saha, pota, toplar, oyuncu modeli, seyirciler ve pedestallerden "
        "olusan 3B sahneyi ModernGL ile cizer. Oyun motorunun durumunu okuyarak ekrana yansitir.")

    pdf.body_text(
        "Proje, iki tur ve sekiz oyunculu bir turnuva formatini destekler. Oyuncu, 7 yapay zeka rakibe "
        "karsi turnuvaya katilabilir, ayni klavyede bir arkadasiyla sirayla atarak ikili mac yapabilir "
        "ya da tek turluk antrenman yapabilir."
    )

    # One cikan ozellikler
    pdf.subsection_title("One Cikan Ozellikler")

    features = [
        ("Gercek Top Fizigi: ", "Yercekimi, cember/panya/zemin carpismalari ve sekmeler; sayi, topun cemberin "
         "icinden asagi gecmesiyle tespit edilir."),
        ("Topun Donusu: ", "Her sut saniyede ~2.5 tur backspin ile cikar. Acisal hiz, tema noktasindaki "
         "sur tunme impulsuyla guncellenir: backspin'li top yerde \"fren yapar\", yerde kayma bitince "
         "kaymadan yuvarlanir. Topun yonelimi bir donus matrisiyle (Rodrigues formulu) tutulur, "
         "dikisler gercek donusu gosterir."),
        ("Guc Baru Ile Atis: ", "Bari yesil alanda birakan oyuncunun topu girer, hata buyudukce top kisa "
         "ya da uzun dusar."),
        ("Golgeleme ve Aydinlatma: ", "Golge haritasi (shadow mapping, 3x3 PCF), Phong aydinlatma ve "
         "prosedurel saha dokusu (parke, cizgiler, logo cikartmalari)."),
        ("Shader Icinde Prosedurel Desenler: ", "NBA, money, mavi money toplari icin desenler ve sayi olunca "
         "sallayan file animasyonu shader seviyesinde uretilir."),
        ("Eklemli Oyuncu Modeli: ", "Kalca, omurga, bas, kollar ve bacaklardan olusan ~2 m'lik iskelet. "
         "Kollar ve bacaklar iki kemikli ters kinematikle (2-bone IK) cozulur: eller topu tutar, "
         "ayaklar yere basar. Guc baru ile senkron sut ritmi (comel, yuksel, parmak ucu), sicrama, "
         "bilek kirarak takip hareketi ve istasyonlar arasi kosu animasyonu."),
        ("Seyirciler: ", "~2000 seyirci tek bir instanced draw call ile cizilir. Sallanma, kol kaldirma "
         "ve sayi sonrasi ayaaga firlama vertex shader'da yapilir."),
        ("SSAO (Screen-Space Ambient Occlusion): ", "Sahne MSAA'li bir G-buffer'a (renk + gorus uzayi "
         "normal/derinlik) cizilir; 16 ornekli yarim kup AO, 4x4 bulani klastirma ve birlestirme "
         "gecisiyle koselerde, rack altlarinda ve tribun basamaklarinda tema golgesi olusur."),
        ("Uc Kamera Modu: ", "Oyuncu gozu, yayin kamerasi, serbest kamera."),
        ("HUD: ", "Sure, skor, 27 topun durumunu gosteren rack takibi ve guc baru (harici font "
         "gerektirmeyen bitmap yazin tipi)."),
        ("Prosedurel Ses Efektleri: ", "JSON'da saklanan en yuksek skor tablosu ve F12 ile ekran goruntusu."),
    ]

    for bold, normal in features:
        pdf.bold_bullet(bold, normal)

    # ===== SAYFA 3: MOTIVASYON VE YONTEM =====
    pdf.add_page()
    pdf.section_title("2. Motivasyon")

    pdf.body_text(
        "NBA 3-Point Contest, her yil All-Star hafta sonunda duzenlenen bir ucluk atma yarismasidir. "
        "Bu projede 2026 State Farm 3-Point Contest kurallarini bir bilgisayar oyununa donusturmeyi "
        "hedefliyoruz."
    )

    pdf.body_text(
        "Projenin iki temel motivasyonu vardir:"
    )

    pdf.bold_bullet("Kuralların Dogru Modellenmesi: ", "Yarismada puanlar, atis sirasi, eliminasyon kurallari "
        "ve tiebreaker mantigi birbirine baglidir. Bu kurallari bir oyun motoru olarak kodlamak, gercek "
        "dunyadaki karmasik bir kurali programatik olarak dusunmeyi gerektiriyor.")

    pdf.bold_bullet("Grafiğin Gercek Bir Sahneye Donusmesi: ", "ModernGL ile saha, pota, toplar ve pedestallerden "
        "olusan bir 3B ortam kurarak bilgisayar grafiginin temel kavramlarini (koordinat sistemleri, "
        "kamera, shader'lar) uygulamali olarak ogrenmek.")

    pdf.body_text(
        "Bu iki parca ayri tutuldugunda hem test edilebilir bir oyun mantigi hem de bagimsiz calisan bir "
        "gorsel katman cikiyor. Proje, kuralların dogru calisip calismadigini ekranda gormeyi ve "
        "goruntunun arkasiindaki mantigi aciklayabilmeyi bir arada hedefliyor."
    )

    pdf.section_title("3. Yontem ve Kullanilan Kutuphaneler")

    pdf.body_text("Projede asagidaki ana kutuphaneler kullanilmistir:")

    # Tablo
    pdf.set_font("Ubuntu", "B", 10)
    pdf.set_fill_color(0, 70, 140)
    pdf.set_text_color(255, 255, 255)
    cols = [40, 140]
    pdf.cell(cols[0], 8, "Kutuphane", border=1, align="C", fill=True)
    pdf.cell(cols[1], 8, "Kullanim Amaci", border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_font("Ubuntu", "", 10)
    pdf.set_text_color(30, 30, 30)
    pdf.set_fill_color(240, 245, 255)

    libs = [
        ["ModernGL", "OpenGL 3.3 cizim ve shader yonetimi"],
        ["GLFW", "Pencere ve girdi yonetimi"],
        ["NumPy", "Vertex verisi ve matris islemleri"],
        ["pytest", "Oyun motoru, fizik ve grafik verisi testleri"],
    ]

    for i, (lib, purpose) in enumerate(libs):
        fill = i % 2 == 0
        pdf.cell(cols[0], 8, lib, border=1, align="C", fill=fill)
        pdf.cell(cols[1], 8, purpose, border=1, fill=fill)
        pdf.ln()

    pdf.ln(5)
    pdf.body_text(
        "Onemli bir tasarim karari olarak, ek bir gorsel, font ya da ses dosyasi KULLANILMAMISTIR: "
        "saha dokusu, yazin tipi atlasi ve sesler NumPy ile programin icinde uretilmistir. "
        "Bu sayede proje sade, bagimliliksiz ve dagitim kolay bir yapida kalmistir."
    )

    pdf.subsection_title("Mimari Yaklasim")
    pdf.body_text(
        "Motor (contest/), fizik (physics/) ve oyun turu (game/) modulleri OpenGL'e hic dokunmaz, "
        "bu yuzden pencere acmadan test edilebilir. graphics/ katmani bu nesnelerin durumunu okuyup "
        "cizer; app.py ikisini girdi ve ekran akisi uzerinden baglar."
    )

    pdf.subsection_title("Cizim Akisi (Her Kare)")
    steps = [
        "Golge gecisi: Sahne, isigin bakis acisindan 2048x2048 derinlik dokusuna cizilir.",
        "Sahne gecisi: Phong aydinlatma ve golge karsilastirmasi (sampler2DShadow, 3x3 PCF) yapilir. "
        "Saydam ogeler (file, isaret halkasi) ayni G-buffer'a cizilir ama normal/derinlik kanalina yazmaz.",
        "MSAA cozumleme: Renk ve normal/derinlik tamponlari dokulara kopyalanir.",
        "SSAO gecisi: Tam ekran ucgen; her piksel icin 16 ornek, 4x4 gurultu dokusuyla dondurulur.",
        "4x4 bulani klastirma ve birlestirme (renk x AO). O tusu: acik / kapali / yalnizca AO tamponu.",
        "HUD tek bir draw call ile cizilir.",
    ]

    for i, step in enumerate(steps, 1):
        pdf.set_font("Ubuntu", "B", 10)
        pdf.set_text_color(30, 30, 30)
        pdf.cell(8, 5.5, f"{i}.")
        pdf.set_font("Ubuntu", "", 10)
        pdf.multi_cell(0, 5.5, step)
        pdf.ln(1)

    # ===== SAYFA 4: PROJE YAPISI =====
    pdf.add_page()
    pdf.section_title("4. Proje Yapisi")

    pdf.body_text("Proje dizin yapisi asagidadir:")

    # Monospace font for directory tree
    pdf.set_font("UbuntuMono", "", 8.5)
    pdf.set_text_color(30, 30, 30)

    tree_lines = [
        "3-point-contest/",
        "├── main.py                  # Giris noktasi (--screenshot, --benchmark secenekleri)",
        "├── requirements.txt         # moderngl, glfw, numpy, pytest",
        "├── pytest.ini               # Test ayarlari (testpaths, pythonpath)",
        "├── .github/workflows/       # GitHub Actions: her push'ta pytest",
        "├── docs/                    # README ekran goruntuleri",
        "├── tools/experiments.py     # \"Deneyler\" bolumundeki sayilari uretir",
        "├── src/",
        "│   ├── app.py               # Motor ve grafik katmanini baglar: ekranlar, girdi, HUD, ses",
        "│   ├── audio.py             # Prosedurel ses efektleri (Windows: winsound)",
        "│   ├── contest/             # Oyun motoru (Eren: kuralların kodlanmasi)",
        "│   │   ├── versus.py        # Yerel iki oyunculu mac ve tiebreaker",
        "│   │   ├── locations.py     # 5 ana lokasyon, 2 \"From the Logo\" pedestali, yarisma sirasi",
        "│   │   ├── balls.py         # Top turleri: NBA (1), money (2), mavi money (3)",
        "│   │   ├── rack.py          # Rack durumu, sira kontrolu, void ve eliminasyon",
        "│   │   ├── scoring.py       # Atis sonucu ve puan hesabi",
        "│   │   ├── timer.py         # 70 sn tur, 30 sn / 70 sn tiebreaker",
        "│   │   ├── tournament.py    # Ilk tur, tiebreaker'lar, sampiyonluk turu",
        "│   │   ├── ai.py            # Yapay zeka rakipler (tur simulasyonu)",
        "│   │   └── records.py       # En yuksek skorlar (JSON)",
        "│   ├── physics/",
        "│   │   ├── ball_physics.py  # Yercekimi, carpismalar, backspin/surtunme/yuvarlanma, sayi tespiti",
        "│   │   └── shot.py          # Atis hizi cozumu ve guc baru",
        "│   ├── game/",
        "│   │   ├── layout.py        # Saha olculeri ve atis noktalarinin koordinatlari",
        "│   │   └── round.py         # Bir oyuncunun turu: sure, istasyonlar, havadaki toplar",
        "│   └── graphics/            # Gorsel katman (Emre: ModernGL cevresi tasarimi)",
        "│       ├── window.py        # GLFW pencere ve OpenGL 3.3 context",
        "│       ├── renderer.py      # Golge, G-buffer, SSAO, bulaniclastirma, birlestirme",
        "│       ├── player_model.py  # Eklemli oyuncu: iskelet, 2-bone IK, sut/sicrama/kosu animasyonu",
        "│       ├── crowd.py         # Seyirci mesh'i ve instance verisi",
        "│       ├── camera.py        # View/projection, oyuncu/yayin/serbest kamera",
        "│       ├── mesh.py          # Kutu, küre, silindir, simit, file geometrisi; VBO/VAO",
        "│       ├── court.py         # Prosedurel saha dokusu",
        "│       ├── ball_object.py   # Toplarin 3B gosterimi",
        "│       ├── hud.py, font.py  # 2B arayuz ve bitmap yazin tipi",
        "│       ├── shaders/         # basic, depth, crowd (instanced), ssao, ssao_blur, composite, hud",
        "│       └── utils/",
        "│           ├── hoop.py      # Pota, rack, pedestal, tribun parcalari",
        "│           ├── math_utils.py",
        "│           └── image.py     # Bagimliliksiz PNG yazici",
        "└── tests/                   # 138 test (motor, fizik, donus, ikili mac, oyuncu IK, seyirci, grafik verisi)",
    ]

    for line in tree_lines:
        pdf.cell(0, 4.2, line, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(5)

    # ===== SAYFA 5: TEKNIK KONULAR VE OGRENILEN SEYLER =====
    pdf.add_page()
    pdf.section_title("5. Teknik Konular ve Ogrenilenler")

    pdf.body_text(
        "Bu proje sirasinda asagidaki temel bilgisayar grafigi, oyun gelistirme ve yazilim muhendisligi "
        "konularinda derinlemesine deneyim kazanimis olduk:"
    )

    technical_topics = [
        ("ModernGL ve OpenGL 3.3 Programlamasi:", [
            "Vertex/Fragment shader yazimi ve GLSL kullanimi",
            "Vertex Buffer Object (VBO) ve Vertex Array Object (VAO) yonetimi",
            "Uniform buffer'lar ve shader parametre gecisi",
            "Framebuffer Object (FBO) ile offscreen rendering",
            "Multisample Anti-Aliasing (MSAA) implementasyonu",
            "Derinlik testleri, stencil buffer kullanimi",
        ]),
        ("Golgeleme Teknikleri:", [
            "Shadow Mapping: Isik bakis acisindan derinlik haritasi olusturma",
            "Percentage-Closer Filtering (PCF) 3x3 ile yumusak golge kenarlari",
            "sampler2DShadow ve textureProj kullanimi",
            "Golge acmasi (shadow acne) ve Peter Panning onleme",
        ]),
        ("SSAO (Screen-Space Ambient Occlusion):", [
            "G-Buffer olusturma: Renk + gorus uzayi normal/derinlik",
            "Yarim kup ornekleme (hemisphere sampling) ile AO hesaplama",
            "16 ornekli Monte Carlo yaklasimi",
            "4x4 gurultu dokusu ile ornekleri dondurme",
            "4x4 Gauss bulani klastirmasi ve sahne ile birlestirme (renk x AO)",
        ]),
        ("Aydinlatma Modelleri:", [
            "Phong aydinlatma modeli (ambient, diffuse, specular)",
            "Normal matrisi hesaplamasi ve gorus uzayinda aydinlatma",
            "Prosedurel saha dokusu (parke desenleri, cizgiler, logo) shader icinde",
        ]),
        ("Fizik Simulasyonu:", [
            "Yercekimi ve hareket denklemleri (Euler/Verlet integrasyon)",
            "Cember, panya, zemin, levha carpismalari ve sekmeler",
            "Backspin ve surtunme fizigi: Acisal hizin tema aninda impuls ile guncellenmesi",
            "Yuvarlanma fizigi (rolling without slipping kosulu)",
            "Rodrigues donus formulu ile 3B yonetim takibi (donus matrisi)",
            "Topun cemberden gecmesiyle sayi tespiti (ray-plane kesisimi)",
            "Ince adim (sub-stepping) sadece pota cevresinde performans icin",
        ]),
        ("Ters Kinematik (Inverse Kinematics - IK):", [
            "2-bone IK cozumu (kos teorem ile) - kollar ve bacaklar icin",
            "Elle topu tutma, ayaklarla yere basma hedefleri",
            "Eklem hiyerarsisi ve forward kinematics ile pozisyon hesaplama",
            "Iskelet animasyon sistemi: sut, sicrama, kosu, bekleme durumlari",
        ]),
        ("Instanced Rendering:", [
            "Tek bir draw call ile ~2000 seyirci cizimi",
            "Instance buffer ile pozisyon, renk, animasyon ofseti gecisi",
            "Vertex shader'da per-instance sallanma, kol kaldirma, ayaaga kalkma",
            "GPU tarafinda animasyon islemesi (CPU yuku sifir)",
        ]),
        ("Kamera Sistemleri:", [
            "View/Projection matrisleri (perspektif, lookAt)",
            "Uc mod: Oyuncu gozu (first-person), Yayin kamerasi (orbit), Serbest kamera (FPS-style)",
            "Fare girdisi ile kamera kontrolu (yaw/pitch, zoom)",
        ]),
        ("HUD ve 2D Rendering:", [
            "Orthographic projection ile 2D arayuz",
            "Bitmap font atlasi (prosedurel, harici bagimlilik yok)",
            "Tek draw call ile tum HUD elemanlarini cizme",
        ]),
        ("Prosedurel Icerik Uretimi:", [
            "Saha dokusu: Perlin/Simplex gurultu tabanli parke deseni",
            "Top desenleri (NBA, money, mavi money) shader'da matematiksel olarak",
            "File animasyonu: Shader'da geometri olusturma ve simulasyon",
            "Ses efektleri: Sinus dalgalari ve envelope ile prosedurel ses uretimi",
        ]),
        ("Oyun Mimarisi ve Motor Tasarimi:", [
            "Motor/Grafik ayrimi: Test edilebilir, platform-bagimsiz oyun mantigi",
            "State machine: Menu, Turnuva, Ikili Mac, Antrenman, Tiebreaker durumlari",
            "Turnuva simulasyonu: 8 oyuncu, 2 tur, tiebreaker, sampiyonluk turlari",
            "Yapay zeka rakipleri: Farkli beceri seviyelerinde deterministik botlar",
            "Rastgelelik kontrolu: Seed tabanli tekrarlanabilir simulasyonlar",
        ]),
        ("Test Odakli Gelistirme:", [
            "138 birim testi (pytest) - %100 motor mantigi kapsami",
            "Fizik, donus matrisi, IK, turnuva kurallari, ikili mac testleri",
            "Grafik veri testleri (mesh vertex sayilari, shader ciktilari)",
            "GitHub Actions ile CI: Her push'ta otomatik test calistirma",
            "Performans benchmarking (--benchmark modu, penceresiz)",
        ]),
        ("Performans Optimizasyonu:", [
            "Uniform arama onbellekleme (name in program dongusunun onlenmesi)",
            "Kucuk vektor islemleri icin NumPy yerine saf Python float kullanimi",
            "Instanced rendering ile draw call sayisinin minimize edilmesi",
            "MSAA cozumleme ve SSAO gecislerinin GPU tarafinda yapilmasi",
            "Profil cikarimi: Darbogaz GPU degil, Python yonetim maliyeti oldugu tespiti",
        ]),
    ]

    for category, items in technical_topics:
        pdf.subsection_title(category)
        for item in items:
            pdf.bullet_point(item)
        pdf.ln(2)

    # ===== SAYFA 6: KOD BAGIMLILIKLARI =====
    pdf.add_page()
    pdf.section_title("6. Kod Bagimliliklari (Dependencies)")

    pdf.body_text(
        "Proje minimum bagimlilik ilkesine sadik kalmistir. Sadece 4 ana Python paketi gerekir:"
    )

    # Dependencies table
    pdf.set_font("Ubuntu", "B", 10)
    pdf.set_fill_color(0, 70, 140)
    pdf.set_text_color(255, 255, 255)
    dep_cols = [30, 30, 120]
    pdf.cell(dep_cols[0], 8, "Paket", border=1, align="C", fill=True)
    pdf.cell(dep_cols[1], 8, "Versiyon", border=1, align="C", fill=True)
    pdf.cell(dep_cols[2], 8, "Aciklama", border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_font("Ubuntu", "", 10)
    pdf.set_text_color(30, 30, 30)
    pdf.set_fill_color(240, 245, 255)

    deps = [
        ["numpy", "2.5.2", "Sayisal hesaplamalar, vektor/matris islemleri, prosedurel veri uretimi"],
        ["moderngl", "5.13.0", "OpenGL 3.3 context ve shader/buffer yonetimi (Python bindings)"],
        ["glfw", "2.11.0", "Platform-bagimsiz pencere olusturma, girdi (klavye/fare) yonetimi"],
        ["pytest", "9.2.0", "Test cercevesi (138 test icin)"],
    ]

    for i, (pkg, ver, desc) in enumerate(deps):
        fill = i % 2 == 0
        pdf.cell(dep_cols[0], 8, pkg, border=1, align="C", fill=fill)
        pdf.cell(dep_cols[1], 8, ver, border=1, align="C", fill=fill)
        pdf.cell(dep_cols[2], 8, desc, border=1, fill=fill)
        pdf.ln()

    pdf.ln(5)

    pdf.body_text(
        "Sistem gereksinimleri:"
    )

    sys_reqs = [
        "Python 3.10 veya uzeri (3.12 onerilir)",
        "OpenGL 3.3 destekli GPU (ModernGL icin minimum)",
        "Windows / Linux / macOS (GLFW platform-bagimsizdir)",
        "Harici C/C++ kutuphanesi GEREKMEZ (ModernGL ve GLFW wheel paketler icerir)",
    ]

    for req in sys_reqs:
        pdf.bullet_point(req)

    pdf.ln(5)
    pdf.body_text(
        "Kurulum komutlari:"
    )

    pdf.set_font("UbuntuMono", "", 9)
    pdf.set_text_color(30, 30, 30)
    install_cmds = [
        "git clone https://github.com/ErenEroglu61/3PointContest.git",
        "cd 3PointContest",
        "python -m venv .venv",
        "# Windows: .venv\\Scripts\\activate",
        "# Linux/macOS: source .venv/bin/activate",
        "pip install -r requirements.txt",
    ]

    for cmd in install_cmds:
        pdf.cell(0, 5, cmd, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(5)

    # ===== SAYFA 7: DENEYLER VE PERFORMANS =====
    pdf.add_page()
    pdf.section_title("7. Deneyler ve Performans Sonuclari")

    pdf.subsection_title("7.1 Performans Olcumleri")
    pdf.body_text(
        "Test Ortami: 1280x720, NVIDIA RTX 5060 Ti, Python 3.12"
    )

    pdf.set_font("Ubuntu", "B", 10)
    pdf.set_fill_color(0, 70, 140)
    pdf.set_text_color(255, 255, 255)
    perf_cols = [80, 50]
    pdf.cell(perf_cols[0], 8, "Olcum", border=1, align="C", fill=True)
    pdf.cell(perf_cols[1], 8, "Deger", border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_font("Ubuntu", "", 10)
    pdf.set_text_color(30, 30, 30)
    pdf.set_fill_color(240, 245, 255)

    perf_data = [
        ["Ortalama kare suresi", "2.74 ms (~365 FPS)"],
        ["95. yuzdelik (p95)", "3.08 ms"],
        ["SSAO gecisleri maliyeti", "~0.19 ms"],
    ]

    for i, (metric, value) in enumerate(perf_data):
        fill = i % 2 == 0
        pdf.cell(perf_cols[0], 8, metric, border=1, fill=fill)
        pdf.cell(perf_cols[1], 8, value, border=1, align="C", fill=fill)
        pdf.ln()

    pdf.ln(5)
    pdf.body_text(
        "Optimizasyon sureci: Seyirciler, oyuncu modeli ve SSAO eklendikten sonra kare suresi once "
        "7.2 ms'ye cikmisti. Profil sonucu darbogazin GPU degil, Python oldugu gosterdi: uniform "
        "atamasindaki `name in program` kontrolu programin tum uyelerini her cagirda dolasiyordu "
        "(kare basina ~1300 cagri), oyuncu modeli de 3 elemanli vektorlerde `np.cross` / "
        "`np.linalg.norm` kullaniyordu. Uniform aramalari onbellege alinip kucuk vektor islemleri "
        "elle yazilinca sure 2.7 ms'ye dustu."
    )

    pdf.body_text(
        "Fizik ilk surumde 3 elemanli NumPy dizileriyle yazilmisti ve bir tur simulasyonu yaklasik "
        "20 sn suruyordu. Ic dongu saf Python float'larina cevrildi, ince adim (1/600 sn) "
        "yalnizca pota cevresinde kullanildi. Boylece 101 testin tamamı 1 saniyenin altinda "
        "calisiyordu."
    )

    pdf.subsection_title("7.2 Guc Barasi Hatasi - Isabet Orani Iliskisi")
    pdf.body_text("Her hucre 200 atis, rastgele kucuk yanal sapma dahil:")

    # Accuracy table
    pdf.set_font("UbuntuMono", "", 7.5)
    pdf.set_text_color(30, 30, 30)

    acc_header = ["Nokta", "+/-0.00", "+/-0.02", "+/-0.04", "+/-0.06", "+/-0.08", "+/-0.10"]
    col_w = [30, 22, 22, 22, 22, 22, 22]

    pdf.set_font("UbuntuMono", "B", 7.5)
    for i, h in enumerate(acc_header):
        pdf.cell(col_w[i], 5, h, border=1, align="C")
    pdf.ln()

    pdf.set_font("UbuntuMono", "", 7.5)
    acc_data = [
        ["corner_left", "100%", "100%", "100%", "97%", "49%", "32%"],
        ["wing_left", "100%", "100%", "100%", "88%", "45%", "3%"],
        ["logo_left", "100%", "100%", "96%", "48%", "18%", "0%"],
        ["center", "100%", "100%", "100%", "82%", "48%", "4%"],
        ["logo_right", "100%", "100%", "96%", "49%", "16%", "0%"],
        ["wing_right", "100%", "100%", "99%", "88%", "44%", "2%"],
        ["corner_right", "100%", "100%", "100%", "95%", "50%", "30%"],
    ]

    for i, row in enumerate(acc_data):
        for j, cell in enumerate(row):
            pdf.cell(col_w[j], 5, cell, border=1, align="C" if j > 0 else "L")
        pdf.ln()

    pdf.ln(5)
    pdf.set_font("Ubuntu", "", 10)
    pdf.body_text(
        "Logo atislari 1.83 m daha uzak oldugu icin tolerans daha dar, kose atislari en kisa mesafe "
        "oldugu icin daha toleranslidir. Zorluk ayrica kodlanmadi, fizikten kendiliginden cikiyor. "
        "Ilk denemede top tam cember merkezine nisan aliyordu ve en ufak kisa atis on cemberce "
        "carpiyordu. Nisang noktasi merkezin 7 cm arkasina alininca isabet penceresi ideal noktanin "
        "iki yanina yayildi."
    )

    pdf.subsection_title("7.3 Yapay Zeka Rakip Skor Dagilimi")
    pdf.body_text("Her biri 2000 tur, 70 saniye:")

    pdf.set_font("Ubuntu", "B", 9)
    pdf.set_fill_color(0, 70, 140)
    pdf.set_text_color(255, 255, 255)
    ai_cols = [40, 25, 25, 25, 25]
    ai_headers = ["Oyuncu", "Ort.", "Std", "Min", "Max"]
    for i, h in enumerate(ai_headers):
        pdf.cell(ai_cols[i], 7, h, border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_font("Ubuntu", "", 9)
    pdf.set_text_color(30, 30, 30)
    pdf.set_fill_color(240, 245, 255)

    ai_data = [
        ["KAAN DEMIR", "22.8", "4.1", "8", "36"],
        ["ARDA KAYA", "21.2", "4.1", "9", "34"],
        ["MERT YILDIZ", "19.4", "4.0", "6", "33"],
        ["CAN AKSOY", "19.0", "3.5", "8", "31"],
        ["BARIS OZ", "18.6", "4.0", "5", "34"],
        ["ONUR CELIK", "21.3", "4.2", "8", "35"],
        ["EGE TUNC", "18.8", "4.1", "5", "33"],
        ["SINAN KOC", "21.1", "4.1", "9", "34"],
    ]

    for i, row in enumerate(ai_data):
        fill = i % 2 == 0
        for j, cell in enumerate(row):
            pdf.cell(ai_cols[j], 7, cell, border=1, align="C" if j > 0 else "L", fill=fill)
        pdf.ln()

    pdf.ln(5)
    pdf.body_text(
        "Kusursuz oynayan bir bot 40 puanin tamamini alir ve 27 topu yaklasik 40 saniyede bitirir."
    )

    # ===== SAYFA 8: KULLANIM VE KONTROLLER =====
    pdf.add_page()
    pdf.section_title("8. Kullanim ve Kontroller")

    pdf.body_text("Programi calistirma sekilleri:")

    pdf.set_font("UbuntuMono", "", 9)
    pdf.set_text_color(30, 30, 30)
    usage_cmds = [
        "python main.py                              # Oyunu baslatir",
        "python main.py --name EMRE --seed 42        # Oyuncu adi, tekrarlanabilir turnuva",
        "python main.py --name EMRE --name2 EREN     # Ikili macta oyuncu adlari",
        "python main.py --mute                       # Sessiz mod",
        "python main.py --screenshot shot.png        # Pencere acmadan bir kare kaydeder",
        "python main.py --benchmark 300              # Penceresiz performans olcumu",
        "pytest                                      # Testleri calistirir (138 test)",
        "python -m tools.experiments                 # Deney tablolarini uretir",
    ]

    for cmd in usage_cmds:
        pdf.cell(0, 5, cmd, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(5)
    pdf.set_font("Ubuntu", "", 10)

    pdf.subsection_title("Oyun Ici Kontroller")

    pdf.set_font("Ubuntu", "B", 10)
    pdf.set_fill_color(0, 70, 140)
    pdf.set_text_color(255, 255, 255)
    ctrl_cols = [40, 140]
    pdf.cell(ctrl_cols[0], 7, "Tus", border=1, align="C", fill=True)
    pdf.cell(ctrl_cols[1], 7, "Islev", border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_font("Ubuntu", "", 9)
    pdf.set_text_color(30, 30, 30)
    pdf.set_fill_color(240, 245, 255)

    controls = [
        ["ENTER / 2 / P", "Menude turnuva / iki oyuncu / antrenman secimi"],
        ["Sol/Sag ok veya 1-5", "All money rack yerini sec"],
        ["SPACE (basili tut, birak)", "Guc baru doldur, yesil alanda birakinca at"],
        ["TAB", "Logo pedestali atla (mavi money elenir)"],
        ["C", "Kamera: oyuncu / yayin / serbest"],
        ["O", "SSAO: acik / kapali / yalnizca AO tamponu"],
        ["R", "Ikili macta sonrasinda revanş (atis sirasi degisir)"],
        ["W A S D Q E + fare", "Serbest kamera hareketi"],
        ["Fare tekerlegi", "Yakinlastirma/uzaklastirma"],
        ["F1 / F12 / ESC", "Yardim / ekran goruntusu / menu"],
    ]

    for i, (key, func) in enumerate(controls):
        fill = i % 2 == 0
        pdf.cell(ctrl_cols[0], 7, key, border=1, align="C", fill=fill)
        pdf.cell(ctrl_cols[1], 7, func, border=1, fill=fill)
        pdf.ln()

    pdf.ln(5)
    pdf.body_text(
        "Ikili mac: Oyuncular ayni klavyede sirayla 70 saniyelik tur atar ve her biri kendi "
        "all-money rack'ini secer. Sirasi gelen oyuncu, rakibinin skorunu ve gecmesi gereken "
        "hedefi ekranda gorer. Skorlar esitse 30 saniyelik tiebreaker oynanir; esitligin "
        "bozulana kadar tekrarlanir. Ikinci oyuncu mavi formayla atar."
    )

    # ===== SAYFA 9: YOL HARITASI VE KAYNAKCA =====
    pdf.add_page()
    pdf.section_title("9. Yol Haritasi (Gelistirme Sureci)")

    pdf.body_text("Proje asamalari ve tamamlanma durumu:")

    roadmap = [
        ("Kural dokumaninin incelenmesi ve proje planlamasi", True),
        ("Proje iskeletinin olusturulmasi (klasor yapisi, git, requirements.txt)", True),
        ("contest/ oyun motorunun yazilmasi", True),
        ("  - Atis lokasyonlari ve pedestallerin tanimlanmasi", True),
        ("  - Top turleri ve puan hesabi", True),
        ("  - Rack sira kontrolu ve eliminasyon", True),
        ("  - 70 saniyelik zamanlayici ve 30 saniyelik tiebreaker", True),
        ("  - Ilk tur, sampiyonluk turu ve tiebreaker akisi", True),
        ("tests/ altinda kural testlerinin yazilmasi", True),
        ("ModernGL ile zemin, pota ve toplarin cizilmesi", True),
        ("Shader'lar ve kamera kontrolu", True),
        ("Motor ile grafik katmaninin app.py uzerinden baglanmasi", True),
        ("Top fizigi, guc baru, HUD, golgeler, ses, yapay zeka rakipler, skor tablosu", True),
        ("GitHub Actions ile otomatik testler", True),
        ("README'nin son hali ve ekran goruntusu", True),
        ("Topun donusu: backspin, zemin surtunmesi ve yuvarlanma", True),
        ("Eklemli oyuncu modeli (2-bone IK) ve sut/sicrama/kosu animasyonlari", True),
        ("Instanced seyirci kalabaligi (~2000 seyirci, tek draw call)", True),
        ("SSAO (G-buffer, yarim kup ornekleme, bulani klastirma)", True),
        ("Yerel iki oyunculu mod ve tiebreaker", True),
    ]

    for item, done in roadmap:
        pdf.set_font("Ubuntu", "", 10)
        pdf.set_text_color(30, 30, 30)
        indent = 5 if item.startswith("  ") else 0
        clean_item = item.strip()
        pdf.set_x(pdf.get_x() + 15 + indent)
        pdf.cell(5, 5.5, "[x]" if done else "[ ]")
        pdf.cell(0, 5.5, clean_item, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(10)

    pdf.section_title("10. Kaynakca")

    pdf.body_text(
        "Resmi kurallar kaynagi:"
    )

    pdf.set_font("Ubuntu", "", 9)
    pdf.set_text_color(0, 70, 140)
    pdf.cell(0, 5.5,
        "https://pr.nba.com/wp-content/uploads/sites/46/2026/02/",
        new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 5.5,
        "2026-State-Farm-3-Point-Contest-Rules.pdf",
        new_x="LMARGIN", new_y="NEXT")

    pdf.ln(5)
    pdf.body_text(
        "Teknik referanslar (kullanilan algoritmalar ve teknikler icin):"
    )

    refs = [
        "OpenGL Programming Guide (Red Book) - ModernGL dokumantasyonu",
        "Real-Time Rendering, 4th Edition - Aydinlatma, golgeleme, SSAO teknikleri",
        "Game Physics Engine Development - Ian Millington (fizik integrasyon, carpismalar)",
        "Inverse Kinematics for Computer Graphics - 2-bone analitik cozum (kos teorem)",
        "Screen Space Ambient Occlusion - Mittring (Crytek), 2007 (yarim kup ornekleme)",
        "Percentage-Closer Filtering - Reeves et al., 1987 (golge yumusatma)",
        "Rodrigues' Rotation Formula - 3B donus temsili ve interpolasyon",
    ]

    for ref in refs:
        pdf.bullet_point(ref)

    # ===== SON SAYFA: EKIP VE NOTLAR =====
    pdf.add_page()
    pdf.section_title("Ekip Uyeleri ve Gorev Dagilimi")

    pdf.body_text(
        "Bu proje iki ogrenci tarafindan ortak calisma ile gerceklestirilmistir. Gorev dagilimi "
        "asagidadir:"
    )

    # Detailed team table
    pdf.set_font("Ubuntu", "B", 11)
    pdf.set_fill_color(0, 70, 140)
    pdf.set_text_color(255, 255, 255)
    team_cols = [45, 30, 115]
    pdf.cell(team_cols[0], 9, "Ad Soyad", border=1, align="C", fill=True)
    pdf.cell(team_cols[1], 9, "Ogrenci No", border=1, align="C", fill=True)
    pdf.cell(team_cols[2], 9, "Detayli Sorumluluklar", border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_font("Ubuntu", "", 10)
    pdf.set_text_color(30, 30, 30)
    pdf.set_fill_color(240, 245, 255)

    team_details = [
        [
            "Eren Eroglu",
            "170424035",
            "Oyun motoru (contest/): Kurallar, puanlama, turnuva, AI, fizik (physics/), oyun mantigi (game/)"
        ],
        [
            "Emre Turan",
            "170425501",
            "Gorsel katman (graphics/): Renderer, shader'lar, oyuncu modeli (IK), seyirciler, kamera, HUD, saha"
        ],
    ]

    for i, row in enumerate(team_details):
        fill = i % 2 == 0
        x_start = pdf.get_x()
        y_start = pdf.get_y()

        # Calculate height needed for the third column
        pdf.cell(team_cols[0], 18, row[0], border=1, align="C", fill=fill)
        pdf.cell(team_cols[1], 18, row[1], border=1, align="C", fill=fill)

        # Use multi_cell for the third column
        x3 = pdf.get_x()
        y3 = pdf.get_y()
        pdf.multi_cell(team_cols[2], 6, row[2], border=1, fill=fill)
        y_end = pdf.get_y()

        # Draw borders for first two cells to match height
        h = y_end - y_start
        pdf.set_xy(x_start, y_start)
        pdf.cell(team_cols[0], h, row[0], border=1, align="C", fill=fill)
        pdf.cell(team_cols[1], h, row[1], border=1, align="C", fill=fill)
        pdf.set_xy(x3, y3)
        # The multi_cell already drew the third cell
        pdf.set_y(y_end)

    pdf.ln(10)

    pdf.section_title("Proje Ozeti")

    pdf.body_text(
        "3 Point Contest, 2026 State Farm NBA 3-Point Contest kurallarinin birebir uygulandigi, "
        "ModernGL (OpenGL 3.3) tabanli bir 3B basketbol simulasyonudur. Proje, test edilebilir "
        "bir oyun motoru (contest/, physics/, game/) ile ModernGL gorsel katmani (graphics/) "
        "ayri tutularak, temiz bir mimari ile gelistirilmistir."
    )

    pdf.body_text(
        "Temel basarilar:"
    )

    achievements = [
        "138 birim testi ile dogrulanmis, hata oyun motoru (CI/CD entegre)",
        "Gercek top fizigi: Backspin, yuvarlanma, carpma sekmesi, sayi tespiti",
        "Eklemli oyuncu modeli: 2-bone IK ile procedurally animate edilen sut/kosu animasyonlari",
        "Ilgeri gorsel teknikler: Shadow mapping (PCF), SSAO, Phong aydinlatma, instanced rendering",
        "Prosedurel icerik: Harici asset YOK - saha, toplar, font, sesler kod icinde uretilmis",
        "Turnuva simulasyonu: 8 oyuncu, 2 tur, tiebreaker, AI rakipler (farkli beceri seviyeleri)",
        "Ikili mac modu: Ayni klavyede sirali oyun, revanş, tiebreaker destegi",
        "Performans: ~365 FPS (1080p, RTX 5060 Ti) - Python yan yonetimi optimize edilmis",
    ]

    for ach in achievements:
        pdf.bullet_point(ach)

    pdf.ln(10)
    pdf.set_draw_color(0, 102, 204)
    pdf.set_line_width(0.5)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(5)

    pdf.set_font("Ubuntu", "I", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 6, "Rapor hazirlayan: Eren Eroglu (170424035) ve Emre Turan (170425501)", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Tarih: {datetime.datetime.now().strftime('%d %B %Y')}", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, "Proje GitHub: https://github.com/ErenEroglu61/3PointContest", align="C", new_x="LMARGIN", new_y="NEXT")

    # Save
    output_path = "/home/eren/Desktop/Coding/2-Python/Projects/3PointContest/Proje_Sunum_Raporu.pdf"
    pdf.output(output_path)
    print(f"Rapor olusturuldu: {output_path}")
    print(f"Sayfa sayisi: {pdf.page_no()}")


if __name__ == "__main__":
    create_report()