
import psycopg2
from psycopg2 import sql
import hashlib


DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "netflix_db",
    "user": "postgres",
    "password": "12345"
}


def get_connection():
    return psycopg2.connect(**DB_CONFIG)


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def create_tables():

    conn = get_connection()
    cur = conn.cursor()

    statements = [

        """
        CREATE TABLE IF NOT EXISTS Rol (
            rol_id   SERIAL PRIMARY KEY,
            rol_adi  VARCHAR(50) NOT NULL UNIQUE
        );
        """,


        """
        CREATE TABLE IF NOT EXISTS Kullanici (
            kullanici_id  SERIAL PRIMARY KEY,
            ad            VARCHAR(100) NOT NULL,
            soyad         VARCHAR(100) NOT NULL,
            email         VARCHAR(150) NOT NULL UNIQUE,
            sifre         VARCHAR(256) NOT NULL,
            dogum_tarihi  DATE NOT NULL,
            cinsiyet      VARCHAR(20),
            ulke          VARCHAR(100),
            rol_id        INTEGER NOT NULL REFERENCES Rol(rol_id),
            aktif         BOOLEAN DEFAULT TRUE,
            kayit_tarihi  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,


        """
        CREATE TABLE IF NOT EXISTS Tur (
            tur_id   SERIAL PRIMARY KEY,
            tur_adi  VARCHAR(100) NOT NULL UNIQUE
        );
        """,


        """
        CREATE TABLE IF NOT EXISTS Program (
            program_id      SERIAL PRIMARY KEY,
            program_adi     VARCHAR(200) NOT NULL,
            aciklama        TEXT,
            program_tipi    VARCHAR(20) NOT NULL CHECK (program_tipi IN ('Film','Dizi','Tv Show')),
            bolum_sayisi    INTEGER DEFAULT 1,
            bolum_suresi    INTEGER,        -- dakika cinsinden
            yayin_yili      INTEGER,
            toplam_izlenme  INTEGER DEFAULT 0
        );
        """,


        """
        CREATE TABLE IF NOT EXISTS ProgramTur (
            program_id  INTEGER NOT NULL REFERENCES Program(program_id) ON DELETE CASCADE,
            tur_id      INTEGER NOT NULL REFERENCES Tur(tur_id) ON DELETE RESTRICT,
            PRIMARY KEY (program_id, tur_id)
        );
        """,


        """
        CREATE TABLE IF NOT EXISTS Bolum (
            bolum_id    SERIAL PRIMARY KEY,
            program_id  INTEGER NOT NULL REFERENCES Program(program_id) ON DELETE CASCADE,
            bolum_no    INTEGER NOT NULL,
            bolum_adi   VARCHAR(200),
            sure        INTEGER,   -- dakika
            UNIQUE (program_id, bolum_no)
        );
        """,


        """
        CREATE TABLE IF NOT EXISTS KullaniciTur (
            kullanici_id  INTEGER NOT NULL REFERENCES Kullanici(kullanici_id) ON DELETE CASCADE,
            tur_id        INTEGER NOT NULL REFERENCES Tur(tur_id) ON DELETE CASCADE,
            PRIMARY KEY (kullanici_id, tur_id)
        );
        """,


        """
        CREATE TABLE IF NOT EXISTS KullaniciProgram (
            id               SERIAL PRIMARY KEY,
            kullanici_id     INTEGER NOT NULL REFERENCES Kullanici(kullanici_id) ON DELETE CASCADE,
            program_id       INTEGER NOT NULL REFERENCES Program(program_id) ON DELETE CASCADE,
            puan             INTEGER CHECK (puan BETWEEN 1 AND 10),
            izlenme_tarihi   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            tamamlandi       BOOLEAN DEFAULT FALSE,
            UNIQUE (kullanici_id, program_id)
        );
        """,


        """
        CREATE TABLE IF NOT EXISTS Favori (
            kullanici_id  INTEGER NOT NULL REFERENCES Kullanici(kullanici_id) ON DELETE CASCADE,
            program_id    INTEGER NOT NULL REFERENCES Program(program_id) ON DELETE CASCADE,
            ekleme_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (kullanici_id, program_id)
        );
        """,


        """
        CREATE TABLE IF NOT EXISTS IzlemeLog (
            log_id        SERIAL PRIMARY KEY,
            kullanici_id  INTEGER NOT NULL REFERENCES Kullanici(kullanici_id) ON DELETE CASCADE,
            program_id    INTEGER NOT NULL REFERENCES Program(program_id) ON DELETE CASCADE,
            bolum_no      INTEGER DEFAULT 1,
            kalinan_sure  INTEGER DEFAULT 0,   -- dakika
            log_tarihi    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (kullanici_id, program_id)
        );
        """,


        """
        CREATE TABLE IF NOT EXISTS OturumLog (
            oturum_id     SERIAL PRIMARY KEY,
            kullanici_id  INTEGER NOT NULL REFERENCES Kullanici(kullanici_id) ON DELETE CASCADE,
            giris_zamani  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            cikis_zamani  TIMESTAMP
        );
        """,
    ]

    for stmt in statements:
        cur.execute(stmt)

    conn.commit()
    cur.close()
    conn.close()


CONTENT_DATA = [
    ("Recep İvedik 6", "Film", ["Aksiyon ve Macera"]),
    ("Assassın's Creed", "Film", ["Aksiyon ve Macera", "Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Alaca Karanlık", "Film", ["Aksiyon ve Macera", "Romantik"]),
    ("Yüzüklerin Efendisi İki Kule", "Film", ["Aksiyon ve Macera", "Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Maske", "Film", ["Aksiyon ve Macera", "Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Kara Şövalye", "Film", ["Aksiyon ve Macera", "Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Sherlock Holmes", "Film", ["Aksiyon ve Macera"]),
    ("Yüzüklerin Efendisi Kralın Dönüşü", "Film", ["Aksiyon ve Macera", "Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Transformers Kayıp Çağ", "Film", ["Aksiyon ve Macera"]),
    ("Başlangıç", "Film", ["Aksiyon ve Macera"]),
    ("Interstellar", "Film", ["Aksiyon ve Macera", "Drama"]),
    ("Harry Potter Ölüm Yadigarları", "Film", ["Aksiyon ve Macera", "Bilim Kurgu ve Fantastik Yapımlar", "Çocuk ve Aile"]),
    ("Jurassic World", "Film", ["Aksiyon ve Macera"]),
    ("Fantastik Canavarlar", "Film", ["Aksiyon ve Macera", "Çocuk ve Aile"]),
    ("Ninja Kaplumbağalar", "Film", ["Aksiyon ve Macera", "Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Kuşlarla Dans", "Film", ["Belgesel"]),
    ("Mission Blue", "Film", ["Belgesel"]),
    ("Mercan Peşinde", "Film", ["Belgesel"]),
    ("Dream Big", "Film", ["Belgesel"]),
    ("Ay'daki Son Adam", "Film", ["Belgesel"]),
    ("Plastik Okyanus", "Film", ["Belgesel"]),
    ("Rakamlarla Tahmin", "Film", ["Belgesel"]),
    ("Ben Efsaneyim", "Film", ["Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Arif V 216", "Film", ["Bilim Kurgu ve Fantastik Yapımlar", "Komedi"]),
    ("PK", "Film", ["Bilim Kurgu ve Fantastik Yapımlar", "Romantik"]),
    ("Örümcek Adam", "Film", ["Aksiyon ve Macera", "Bilim Kurgu ve Fantastik Yapımlar"]),
    ("Jurassic Park", "Film", ["Bilim Kurgu ve Fantastik Yapımlar", "Aksiyon ve Macera"]),
    ("Frankenstein", "Film", ["Bilim Kurgu ve Fantastik Yapımlar", "Korku"]),
    ("Gezegenimiz", "Film", ["Belgesel", "Bilim ve Doğa"]),
    ("72 Sevimli Hayvan", "Film", ["Belgesel", "Bilim ve Doğa"]),
    ("Kuşçular", "Film", ["Belgesel", "Bilim ve Doğa"]),
    ("Marsta Keşif", "Film", ["Belgesel", "Bilim ve Doğa"]),
    ("Pandemi", "Film", ["Belgesel", "Bilim ve Doğa"]),
    ("Pokemon", "Film", ["Çocuk ve Aile"]),
    ("Şirinler", "Film", ["Çocuk ve Aile", "Komedi"]),
    ("Charlie'nin Çikolata Fabrikası", "Film", ["Çocuk ve Aile", "Komedi"]),
    ("Alvin ve Sincaplar", "Film", ["Çocuk ve Aile"]),
    ("Scooby-Doo", "Film", ["Çocuk ve Aile"]),
    ("Kung Fu Panda", "Film", ["Çocuk ve Aile", "Aksiyon ve Macera"]),
    ("Mr. Bean Tatilde", "Film", ["Çocuk ve Aile"]),
    ("Shrek", "Film", ["Çocuk ve Aile", "Komedi"]),
    ("Mega Zeka", "Film", ["Çocuk ve Aile", "Komedi"]),
    ("Bizi Hatırla", "Film", ["Drama"]),
    ("Delibal", "Film", ["Drama", "Romantik"]),
    ("Kardeşim Benim", "Film", ["Drama", "Komedi"]),
    ("Dangal", "Film", ["Drama"]),
    ("Yerçekimi", "Film", ["Bilim Kurgu ve Fantastik Yapımlar", "Drama"]),
    ("Jaws", "Film", ["Gerilim"]),
    ("Da Vinci Şifresi", "Film", ["Gerilim"]),
    ("Marvel Iron Fist", "Dizi", ["Aksiyon ve Macera"]),
    ("Ejderhalar", "Dizi", ["Çocuk ve Aile", "Aksiyon ve Macera"]),
    ("Diriliş Ertuğrul", "Dizi", ["Aksiyon ve Macera"]),
    ("Trol Avcıları: Arcadia Hikayeleri", "Dizi", ["Çocuk ve Aile", "Aksiyon ve Macera"]),
    ("How I Met Your Mother", "Dizi", ["Romantik"]),
    ("Leyla ile Mecnun", "Dizi", ["Romantik"]),
    ("Beni Böyle Sev", "Dizi", ["Drama", "Romantik"]),
    ("Patron Bebek Yine İş Başında", "Dizi", ["Çocuk ve Aile", "Komedi"]),
    ("Atiye", "Dizi", ["Aksiyon ve Macera", "Romantik"]),
    ("Maşa ve Koca Ayı", "Dizi", ["Çocuk ve Aile"]),
    ("Sünger Bob", "Dizi", ["Çocuk ve Aile", "Komedi"]),
    ("Stranger Things", "Dizi", ["Aksiyon ve Macera", "Korku"]),
    ("The Originals", "Dizi", ["Drama", "Korku"]),
    ("Angry Birds", "Dizi", ["Çocuk ve Aile", "Komedi"]),
    ("Criminal", "Dizi", ["Gerilim"]),
    ("Beyblade", "Dizi", ["Anime", "Çocuk ve Aile"]),
    ("Sonic X", "Dizi", ["Anime", "Aksiyon ve Macera"]),
    ("Kung Fu Panda Muhteşem Sırlar", "Dizi", ["Aksiyon ve Macera"]),
    ("The Blacklist", "Dizi", ["Aksiyon ve Macera", "Gerilim"]),
    ("Dünyanın En Sıra Dışı Evleri", "Tv Show", ["Reality Program"]),
    ("Car Masters", "Tv Show", ["Reality Program"]),
    ("Büyük Tasarımlar", "Tv Show", ["Reality Program"]),
    ("Basketball or Nothing", "Tv Show", ["Reality Program"]),
    ("The Big Family Cooking", "Tv Show", ["Reality Program"]),
    ("Sıradışı Kulübeler", "Tv Show", ["Reality Program"]),
]

ALL_GENRES = sorted(set(
    g for _, _, genres in CONTENT_DATA for g in genres
))


def seed_data():
    conn = get_connection()
    cur = conn.cursor()


    cur.execute("INSERT INTO Rol (rol_adi) VALUES ('admin') ON CONFLICT (rol_adi) DO NOTHING;")
    cur.execute("INSERT INTO Rol (rol_adi) VALUES ('kullanici') ON CONFLICT (rol_adi) DO NOTHING;")

    cur.execute("SELECT rol_id FROM Rol WHERE rol_adi='admin';")
    admin_rol_id = cur.fetchone()[0]
    cur.execute("""
        INSERT INTO Kullanici (ad, soyad, email, sifre, dogum_tarihi, cinsiyet, ulke, rol_id)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (email) DO NOTHING;
    """, ("Admin", "User", "admin@netflix.com", hash_password("admin123"),
          "1990-01-01", "Belirtilmedi", "Türkiye", admin_rol_id))

    for genre in ALL_GENRES:
        cur.execute("INSERT INTO Tur (tur_adi) VALUES (%s) ON CONFLICT (tur_adi) DO NOTHING;", (genre,))

    for idx, (adi, tipi, turler) in enumerate(CONTENT_DATA):
        cur.execute("SELECT program_id FROM Program WHERE program_adi=%s AND program_tipi=%s;", (adi, tipi))
        row = cur.fetchone()
        if row:
            program_id = row[0]
        else:
            bolum_sayisi = 1 if tipi == "Film" else 12
            bolum_suresi = 120 if tipi == "Film" else 45
            yayin_yili = 2015 + (idx % 9)
            cur.execute("""
                INSERT INTO Program (program_adi, aciklama, program_tipi, bolum_sayisi, bolum_suresi, yayin_yili)
                VALUES (%s, %s, %s, %s, %s, %s) RETURNING program_id;
            """, (adi, f"{adi} açıklaması.", tipi, bolum_sayisi, bolum_suresi, yayin_yili))
            program_id = cur.fetchone()[0]

            for b in range(1, bolum_sayisi + 1):
                cur.execute("""
                    INSERT INTO Bolum (program_id, bolum_no, bolum_adi, sure)
                    VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING;
                """, (program_id, b, f"Bölüm {b}", bolum_suresi))

        for tur_adi in turler:
            cur.execute("SELECT tur_id FROM Tur WHERE tur_adi=%s;", (tur_adi,))
            tur_row = cur.fetchone()
            if tur_row:
                cur.execute("""
                    INSERT INTO ProgramTur (program_id, tur_id)
                    VALUES (%s, %s) ON CONFLICT DO NOTHING;
                """, (program_id, tur_row[0]))

    conn.commit()
    cur.close()
    conn.close()


def initialize_db():
    create_tables()
    seed_data()
