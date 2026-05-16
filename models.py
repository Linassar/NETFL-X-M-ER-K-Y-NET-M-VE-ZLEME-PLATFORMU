
from abc import ABC, abstractmethod
from database import get_connection, hash_password
from datetime import date

class KullaniciBazli(ABC):

    def __init__(self, kullanici_id, ad, soyad, email, rol):
        self._kullanici_id = kullanici_id   # encapsulation: protected
        self._ad = ad
        self._soyad = soyad
        self._email = email
        self._rol = rol

    @property
    def kullanici_id(self):
        return self._kullanici_id

    @property
    def ad(self):
        return self._ad

    @property
    def soyad(self):
        return self._soyad

    @property
    def email(self):
        return self._email

    @property
    def rol(self):
        return self._rol

    @property
    def tam_ad(self):
        return f"{self._ad} {self._soyad}"


    @abstractmethod
    def ana_sayfa_basligi(self) -> str:
        pass

    @abstractmethod
    def yetkili_mi(self, islem: str) -> bool:
        pass


class NormalKullanici(KullaniciBazli):


    def ana_sayfa_basligi(self) -> str:
        return f"Hoş geldiniz, {self._ad}! 🎬"

    def yetkili_mi(self, islem: str) -> bool:
        izin_listesi = {
            "icerik_listele", "icerik_ara", "icerik_izle",
            "puan_ver", "favori_ekle", "gecmis_goruntule",
            "profil_guncelle", "oneri_goruntule"
        }
        return islem in izin_listesi


    def profil_getir(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT k.ad, k.soyad, k.email, k.dogum_tarihi, k.ulke,
                   COUNT(DISTINCT kp.program_id)                            AS izlenen_sayi,
                   COALESCE(SUM(p.bolum_suresi * kp.tamamlandi::int), 0)   AS toplam_sure,
                   COALESCE(AVG(kp.puan), 0)                               AS ort_puan
            FROM Kullanici k
            LEFT JOIN KullaniciProgram kp ON kp.kullanici_id = k.kullanici_id
            LEFT JOIN Program p           ON p.program_id    = kp.program_id
            WHERE k.kullanici_id = %s
            GROUP BY k.ad, k.soyad, k.email, k.dogum_tarihi, k.ulke
        """, (self._kullanici_id,))
        row = cur.fetchone()
        cur.close(); conn.close()
        return row

    def profil_guncelle(self, ad, soyad, ulke, yeni_sifre=None):
        conn = get_connection()
        cur = conn.cursor()
        if yeni_sifre:
            cur.execute("""
                UPDATE Kullanici SET ad=%s, soyad=%s, ulke=%s, sifre=%s
                WHERE kullanici_id=%s
            """, (ad, soyad, ulke, hash_password(yeni_sifre), self._kullanici_id))
        else:
            cur.execute("""
                UPDATE Kullanici SET ad=%s, soyad=%s, ulke=%s
                WHERE kullanici_id=%s
            """, (ad, soyad, ulke, self._kullanici_id))
        conn.commit(); cur.close(); conn.close()
        self._ad = ad; self._soyad = soyad


    def icerik_listele(self, arama="", tur_id=None, tip=None,
                       siralama="program_adi", min_puan=None, yayin_yili=None):
        conn = get_connection()
        cur = conn.cursor()
        where = ["1=1"]
        params = []

        if arama:
            where.append("p.program_adi ILIKE %s")
            params.append(f"%{arama}%")
        if tur_id:
            where.append("EXISTS (SELECT 1 FROM ProgramTur pt WHERE pt.program_id=p.program_id AND pt.tur_id=%s)")
            params.append(tur_id)
        if tip:
            where.append("p.program_tipi = %s")
            params.append(tip)
        if yayin_yili:
            where.append("p.yayin_yili = %s")
            params.append(yayin_yili)
        if min_puan:
            where.append("COALESCE(AVG(kp2.puan),0) >= %s")
            params.append(min_puan)

        order_map = {
            "program_adi": "p.program_adi",
            "ort_puan": "ort_puan DESC NULLS LAST",
            "toplam_izlenme": "p.toplam_izlenme DESC"
        }
        order_col = order_map.get(siralama, "p.program_adi")

        cur.execute(f"""
            SELECT p.program_id, p.program_adi, p.program_tipi,
                   STRING_AGG(DISTINCT t.tur_adi, ', ') AS turler,
                   p.bolum_sayisi, p.bolum_suresi,
                   COALESCE(AVG(kp2.puan), 0)           AS ort_puan,
                   p.toplam_izlenme
            FROM Program p
            LEFT JOIN ProgramTur pt   ON pt.program_id = p.program_id
            LEFT JOIN Tur t           ON t.tur_id      = pt.tur_id
            LEFT JOIN KullaniciProgram kp2 ON kp2.program_id = p.program_id
            WHERE {' AND '.join(where)}
            GROUP BY p.program_id
            ORDER BY {order_col}
        """, params)
        rows = cur.fetchall()
        cur.close(); conn.close()
        return rows

    def icerik_detay(self, program_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT p.program_id, p.program_adi, p.aciklama, p.program_tipi,
                   STRING_AGG(DISTINCT t.tur_adi, ', '), p.bolum_sayisi,
                   p.bolum_suresi, p.yayin_yili, p.toplam_izlenme,
                   COALESCE(AVG(kp2.puan),0)
            FROM Program p
            LEFT JOIN ProgramTur pt    ON pt.program_id = p.program_id
            LEFT JOIN Tur t            ON t.tur_id = pt.tur_id
            LEFT JOIN KullaniciProgram kp2 ON kp2.program_id = p.program_id
            WHERE p.program_id = %s
            GROUP BY p.program_id
        """, (program_id,))
        row = cur.fetchone()


        cur.execute("""
            SELECT kp.puan, kp.tamamlandi
            FROM KullaniciProgram kp
            WHERE kp.kullanici_id=%s AND kp.program_id=%s
        """, (self._kullanici_id, program_id))
        kp_row = cur.fetchone()


        cur.execute("""
            SELECT bolum_no, kalinan_sure FROM IzlemeLog
            WHERE kullanici_id=%s AND program_id=%s
        """, (self._kullanici_id, program_id))
        izleme_log = cur.fetchone()

        cur.close(); conn.close()
        return row, kp_row, izleme_log


    def izle(self, program_id, bolum_no, kalinan_sure, tamamlandi=False):
        conn = get_connection()
        cur = conn.cursor()


        cur.execute("""
            INSERT INTO KullaniciProgram (kullanici_id, program_id, tamamlandi)
            VALUES (%s, %s, %s)
            ON CONFLICT (kullanici_id, program_id)
            DO UPDATE SET tamamlandi = EXCLUDED.tamamlandi,
                          izlenme_tarihi = CURRENT_TIMESTAMP;
        """, (self._kullanici_id, program_id, tamamlandi))


        cur.execute("""
            INSERT INTO IzlemeLog (kullanici_id, program_id, bolum_no, kalinan_sure)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (kullanici_id, program_id)
            DO UPDATE SET bolum_no=EXCLUDED.bolum_no,
                          kalinan_sure=EXCLUDED.kalinan_sure,
                          log_tarihi=CURRENT_TIMESTAMP;
        """, (self._kullanici_id, program_id, bolum_no, kalinan_sure))


        cur.execute("""
            UPDATE Program SET toplam_izlenme = toplam_izlenme + 1
            WHERE program_id = %s;
        """, (program_id,))

        conn.commit(); cur.close(); conn.close()


    def puan_ver(self, program_id, puan):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            UPDATE KullaniciProgram SET puan=%s
            WHERE kullanici_id=%s AND program_id=%s;
        """, (puan, self._kullanici_id, program_id))
        conn.commit(); cur.close(); conn.close()


    def favori_ekle(self, program_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO Favori (kullanici_id, program_id)
            VALUES (%s, %s) ON CONFLICT DO NOTHING;
        """, (self._kullanici_id, program_id))
        conn.commit(); cur.close(); conn.close()

    def favori_cikar(self, program_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            DELETE FROM Favori WHERE kullanici_id=%s AND program_id=%s;
        """, (self._kullanici_id, program_id))
        conn.commit(); cur.close(); conn.close()

    def favoriler(self, tur_id=None):
        conn = get_connection()
        cur = conn.cursor()
        where = "f.kullanici_id=%s"
        params = [self._kullanici_id]
        if tur_id:
            where += " AND EXISTS (SELECT 1 FROM ProgramTur pt WHERE pt.program_id=p.program_id AND pt.tur_id=%s)"
            params.append(tur_id)
        cur.execute(f"""
            SELECT p.program_id, p.program_adi, p.program_tipi,
                   STRING_AGG(DISTINCT t.tur_adi,', '), f.ekleme_tarihi
            FROM Favori f
            JOIN Program p ON p.program_id = f.program_id
            LEFT JOIN ProgramTur pt ON pt.program_id = p.program_id
            LEFT JOIN Tur t ON t.tur_id = pt.tur_id
            WHERE {where}
            GROUP BY p.program_id, p.program_adi, p.program_tipi, f.ekleme_tarihi
        """, params)
        rows = cur.fetchall(); cur.close(); conn.close()
        return rows

    def favori_mi(self, program_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM Favori WHERE kullanici_id=%s AND program_id=%s",
                    (self._kullanici_id, program_id))
        result = cur.fetchone() is not None
        cur.close(); conn.close()
        return result

    def izleme_gecmisi(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT p.program_adi, kp.izlenme_tarihi, il.bolum_no,
                   il.kalinan_sure, kp.puan, kp.tamamlandi
            FROM KullaniciProgram kp
            JOIN Program p ON p.program_id = kp.program_id
            LEFT JOIN IzlemeLog il ON il.kullanici_id=kp.kullanici_id
                                  AND il.program_id=kp.program_id
            WHERE kp.kullanici_id = %s
            ORDER BY kp.izlenme_tarihi DESC
        """, (self._kullanici_id,))
        rows = cur.fetchall(); cur.close(); conn.close()
        return rows


    def onerileri_getir(self):
        conn = get_connection()
        cur = conn.cursor()

        # Yöntem 1: Favori türlere göre (kişiselleştirilmiş)
        cur.execute("""
            SELECT DISTINCT p.program_id, p.program_adi, p.program_tipi,
                   COALESCE(AVG(kp2.puan),0) AS ort_puan,
                   STRING_AGG(DISTINCT t.tur_adi,', ')
            FROM Program p
            JOIN ProgramTur pt  ON pt.program_id = p.program_id
            JOIN KullaniciTur kt ON kt.tur_id = pt.tur_id
                                AND kt.kullanici_id = %s
            LEFT JOIN KullaniciProgram kp2 ON kp2.program_id = p.program_id
            LEFT JOIN Tur t ON t.tur_id = pt.tur_id
            WHERE p.program_id NOT IN (
                SELECT program_id FROM KullaniciProgram WHERE kullanici_id=%s
            )
            GROUP BY p.program_id
            ORDER BY ort_puan DESC
            LIMIT 6
        """, (self._kullanici_id, self._kullanici_id))
        tur_onerileri = cur.fetchall()

        # Yöntem 2: Benzer kullanıcıların izlediği içerikler (collaborative filtering)
        # Benzer kullanıcı = aynı türleri seven ve yüksek puan veren kullanıcılar
        cur.execute("""
            SELECT DISTINCT p.program_id, p.program_adi, p.program_tipi,
                   COALESCE(AVG(kp2.puan),0) AS ort_puan,
                   STRING_AGG(DISTINCT t.tur_adi,', ')
            FROM KullaniciProgram kp_benzer
            JOIN Program p ON p.program_id = kp_benzer.program_id
            LEFT JOIN KullaniciProgram kp2 ON kp2.program_id = p.program_id
            LEFT JOIN ProgramTur pt ON pt.program_id = p.program_id
            LEFT JOIN Tur t ON t.tur_id = pt.tur_id
            WHERE kp_benzer.kullanici_id IN (
                -- Benzer kullanıcılar: aynı türleri seven kullanıcılar
                SELECT DISTINCT kt2.kullanici_id
                FROM KullaniciTur kt1
                JOIN KullaniciTur kt2 ON kt2.tur_id = kt1.tur_id
                                     AND kt2.kullanici_id != %s
                WHERE kt1.kullanici_id = %s
            )
            AND p.program_id NOT IN (
                SELECT program_id FROM KullaniciProgram WHERE kullanici_id=%s
            )
            AND kp_benzer.puan >= 7
            GROUP BY p.program_id
            ORDER BY ort_puan DESC
            LIMIT 6
        """, (self._kullanici_id, self._kullanici_id, self._kullanici_id))
        benzer_onerileri = cur.fetchall()

        cur.close(); conn.close()

        # İki listeyi birleştir, tekrar eden program_id'leri çıkar
        goruldu = set()
        sonuc = []
        for row in tur_onerileri + benzer_onerileri:
            if row[0] not in goruldu:
                goruldu.add(row[0])
                sonuc.append(row)
        return sonuc[:10]

    def favori_turleri(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT t.tur_id, t.tur_adi FROM KullaniciTur kt
            JOIN Tur t ON t.tur_id = kt.tur_id
            WHERE kt.kullanici_id = %s
        """, (self._kullanici_id,))
        rows = cur.fetchall(); cur.close(); conn.close()
        return rows

    def oturum_baslat(self):
        """Kullanıcı giriş yaptığında OturumLog'a kayıt ekler, oturum_id döndürür."""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO OturumLog (kullanici_id)
            VALUES (%s) RETURNING oturum_id;
        """, (self._kullanici_id,))
        oturum_id = cur.fetchone()[0]
        conn.commit(); cur.close(); conn.close()
        self._oturum_id = oturum_id
        return oturum_id

    def oturum_bitir(self):
        """Kullanıcı çıkış yaptığında OturumLog'a çıkış zamanını kaydeder."""
        if not hasattr(self, '_oturum_id') or self._oturum_id is None:
            return
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            UPDATE OturumLog SET cikis_zamani = CURRENT_TIMESTAMP
            WHERE oturum_id = %s;
        """, (self._oturum_id,))
        conn.commit(); cur.close(); conn.close()
        self._oturum_id = None

    def favori_tur_guncelle(self, yeni_tur_idler: list):
        """Kullanıcının favori türlerini günceller (3 tür)."""
        if len(yeni_tur_idler) != 3:
            return False, "Tam olarak 3 tür seçmelisiniz."
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM KullaniciTur WHERE kullanici_id=%s;", (self._kullanici_id,))
        for tid in yeni_tur_idler:
            cur.execute("INSERT INTO KullaniciTur VALUES (%s,%s) ON CONFLICT DO NOTHING;",
                        (self._kullanici_id, tid))
        conn.commit(); cur.close(); conn.close()
        return True, "Favori türler güncellendi."


class YoneticiKullanici(NormalKullanici):


    def ana_sayfa_basligi(self) -> str:
        return f"Yönetici Paneli — {self._ad} {self._soyad} 🛠️"

    def yetkili_mi(self, islem: str) -> bool:
        return True   # Yönetici her şeyi yapabilir

    def icerik_ekle(self, adi, aciklama, tipi, bolum_sayisi, bolum_suresi, yayin_yili, tur_idler):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO Program (program_adi, aciklama, program_tipi,
                                 bolum_sayisi, bolum_suresi, yayin_yili)
            VALUES (%s,%s,%s,%s,%s,%s) RETURNING program_id;
        """, (adi, aciklama, tipi, bolum_sayisi, bolum_suresi, yayin_yili))
        program_id = cur.fetchone()[0]

        for tur_id in tur_idler:
            cur.execute("INSERT INTO ProgramTur VALUES (%s,%s) ON CONFLICT DO NOTHING;",
                        (program_id, tur_id))


        for b in range(1, bolum_sayisi + 1):
            cur.execute("""
                INSERT INTO Bolum (program_id, bolum_no, bolum_adi, sure)
                VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING;
            """, (program_id, b, f"Bölüm {b}", bolum_suresi))

        conn.commit(); cur.close(); conn.close()
        return program_id

    def icerik_guncelle(self, program_id, adi, aciklama, bolum_sayisi, bolum_suresi, yayin_yili):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            UPDATE Program SET program_adi=%s, aciklama=%s,
                bolum_sayisi=%s, bolum_suresi=%s, yayin_yili=%s
            WHERE program_id=%s;
        """, (adi, aciklama, bolum_sayisi, bolum_suresi, yayin_yili, program_id))
        conn.commit(); cur.close(); conn.close()

    def icerik_sil(self, program_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM Program WHERE program_id=%s;", (program_id,))
        conn.commit(); cur.close(); conn.close()


    def tur_ekle(self, tur_adi):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO Tur (tur_adi) VALUES (%s) ON CONFLICT DO NOTHING RETURNING tur_id;",
                    (tur_adi,))
        row = cur.fetchone()
        conn.commit(); cur.close(); conn.close()
        return row[0] if row else None

    def tur_guncelle(self, tur_id, yeni_ad):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE Tur SET tur_adi=%s WHERE tur_id=%s;", (yeni_ad, tur_id))
        conn.commit(); cur.close(); conn.close()

    def tur_sil(self, tur_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM ProgramTur WHERE tur_id=%s;", (tur_id,))
        sayi = cur.fetchone()[0]
        if sayi > 0:
            cur.close(); conn.close()
            return False, "Bu türe bağlı içerikler var, silinemez!"
        cur.execute("DELETE FROM Tur WHERE tur_id=%s;", (tur_id,))
        conn.commit(); cur.close(); conn.close()
        return True, "Tür silindi."


    def kullanicilari_listele(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT k.kullanici_id, k.ad, k.soyad, k.email, r.rol_adi,
                   k.aktif,
                   COUNT(kp.program_id) AS izlenen,
                   COALESCE(SUM(p.bolum_suresi * kp.tamamlandi::int), 0) AS toplam_sure
            FROM Kullanici k
            JOIN Rol r ON r.rol_id = k.rol_id
            LEFT JOIN KullaniciProgram kp ON kp.kullanici_id = k.kullanici_id
            LEFT JOIN Program p ON p.program_id = kp.program_id
            GROUP BY k.kullanici_id, r.rol_adi
            ORDER BY k.ad
        """)
        rows = cur.fetchall(); cur.close(); conn.close()
        return rows

    def kullanici_pasif_yap(self, kullanici_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE Kullanici SET aktif=FALSE WHERE kullanici_id=%s;", (kullanici_id,))
        conn.commit(); cur.close(); conn.close()

    def kullanici_gecmisi(self, kullanici_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT p.program_adi, kp.izlenme_tarihi, il.bolum_no,
                   il.kalinan_sure, kp.puan, kp.tamamlandi
            FROM KullaniciProgram kp
            JOIN Program p ON p.program_id = kp.program_id
            LEFT JOIN IzlemeLog il ON il.kullanici_id=kp.kullanici_id
                                  AND il.program_id=kp.program_id
            WHERE kp.kullanici_id=%s ORDER BY kp.izlenme_tarihi DESC
        """, (kullanici_id,))
        rows = cur.fetchall(); cur.close(); conn.close()
        return rows


    def rapor_en_cok_izlenen(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT program_adi, program_tipi, toplam_izlenme
            FROM Program ORDER BY toplam_izlenme DESC LIMIT 10;
        """)
        rows = cur.fetchall(); cur.close(); conn.close()
        return rows

    def rapor_en_yuksek_puan(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT p.program_adi, p.program_tipi, COALESCE(AVG(kp.puan),0) AS ort
            FROM Program p
            LEFT JOIN KullaniciProgram kp ON kp.program_id = p.program_id
            GROUP BY p.program_id
            ORDER BY ort DESC LIMIT 10;
        """)
        rows = cur.fetchall(); cur.close(); conn.close()
        return rows

    def rapor_en_cok_izlenen_turler(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT t.tur_adi, SUM(p.toplam_izlenme) AS toplam
            FROM Tur t
            JOIN ProgramTur pt ON pt.tur_id = t.tur_id
            JOIN Program p ON p.program_id = pt.program_id
            GROUP BY t.tur_adi ORDER BY toplam DESC;
        """)
        rows = cur.fetchall(); cur.close(); conn.close()
        return rows

    def rapor_en_aktif_kullanicilar(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT k.ad||' '||k.soyad AS kullanici, COUNT(kp.program_id) AS sayi
            FROM Kullanici k
            LEFT JOIN KullaniciProgram kp ON kp.kullanici_id = k.kullanici_id
            GROUP BY k.kullanici_id ORDER BY sayi DESC LIMIT 10;
        """)
        rows = cur.fetchall(); cur.close(); conn.close()
        return rows

    def rapor_son_7_gun(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT p.program_adi, COUNT(*) AS izlenme
            FROM KullaniciProgram kp
            JOIN Program p ON p.program_id = kp.program_id
            WHERE kp.izlenme_tarihi >= CURRENT_DATE - INTERVAL '7 days'
            GROUP BY p.program_id ORDER BY izlenme DESC;
        """)
        rows = cur.fetchall(); cur.close(); conn.close()
        return rows

    def rapor_genel(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM Kullanici WHERE rol_id != (SELECT rol_id FROM Rol WHERE rol_adi='admin');")
        kullanici_sayisi = cur.fetchone()[0]
        cur.execute("SELECT SUM(toplam_izlenme) FROM Program;")
        toplam_izlenme = cur.fetchone()[0] or 0
        cur.execute("SELECT COUNT(*) FROM KullaniciProgram WHERE puan IS NOT NULL;")
        toplam_puan = cur.fetchone()[0]
        cur.close(); conn.close()
        return kullanici_sayisi, toplam_izlenme, toplam_puan


def giris_yap(email: str, sifre: str):
    """E-posta ve şifre ile giriş yapar. Kullanıcı nesnesi döndürür."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT k.kullanici_id, k.ad, k.soyad, k.email, r.rol_adi, k.aktif
        FROM Kullanici k JOIN Rol r ON r.rol_id = k.rol_id
        WHERE k.email=%s AND k.sifre=%s
    """, (email, hash_password(sifre)))
    row = cur.fetchone()
    cur.close(); conn.close()

    if not row:
        return None, "E-posta veya şifre hatalı."
    if not row[5]:
        return None, "Hesabınız pasif durumdadır."

    kullanici_id, ad, soyad, email_, rol, _ = row
    if rol == "admin":
        return YoneticiKullanici(kullanici_id, ad, soyad, email_, rol), None
    return NormalKullanici(kullanici_id, ad, soyad, email_, rol), None


def kayit_ol(ad, soyad, email, sifre, dogum_tarihi, cinsiyet, ulke, tur_idler):
    """Yeni kullanıcı kaydı oluşturur."""
    conn = get_connection()
    cur = conn.cursor()

    # E-posta kontrolü
    cur.execute("SELECT 1 FROM Kullanici WHERE email=%s;", (email,))
    if cur.fetchone():
        cur.close(); conn.close()
        return None, "Bu e-posta zaten kayıtlı."

    cur.execute("SELECT rol_id FROM Rol WHERE rol_adi='kullanici';")
    rol_id = cur.fetchone()[0]

    cur.execute("""
        INSERT INTO Kullanici (ad, soyad, email, sifre, dogum_tarihi, cinsiyet, ulke, rol_id)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING kullanici_id;
    """, (ad, soyad, email, hash_password(sifre), dogum_tarihi, cinsiyet, ulke, rol_id))
    kullanici_id = cur.fetchone()[0]


    for tur_id in tur_idler:
        cur.execute("INSERT INTO KullaniciTur VALUES (%s,%s) ON CONFLICT DO NOTHING;",
                    (kullanici_id, tur_id))

    conn.commit(); cur.close(); conn.close()
    return kullanici_id, None


def tum_turleri_getir():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT tur_id, tur_adi FROM Tur ORDER BY tur_adi;")
    rows = cur.fetchall(); cur.close(); conn.close()
    return rows


def kayit_sonrasi_oneriler(kullanici_id):

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT DISTINCT p.program_id, p.program_adi, p.program_tipi,
               t2.tur_adi, COALESCE(AVG(kp.puan),0) AS ort
        FROM KullaniciTur kt
        JOIN Tur t2 ON t2.tur_id = kt.tur_id
        JOIN ProgramTur pt ON pt.tur_id = kt.tur_id
        JOIN Program p ON p.program_id = pt.program_id
        LEFT JOIN KullaniciProgram kp ON kp.program_id = p.program_id
        WHERE kt.kullanici_id=%s
        GROUP BY p.program_id, t2.tur_adi
        ORDER BY t2.tur_adi, ort DESC
    """, (kullanici_id,))
    rows = cur.fetchall()
    cur.close(); conn.close()


    tur_sayac = {}
    sonuc = []
    for row in rows:
        tur = row[3]
        if tur_sayac.get(tur, 0) < 2:
            sonuc.append(row)
            tur_sayac[tur] = tur_sayac.get(tur, 0) + 1
    return sonuc[:6]
