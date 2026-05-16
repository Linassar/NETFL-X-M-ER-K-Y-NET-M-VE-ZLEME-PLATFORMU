
import sys
from datetime import date
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QStackedWidget,
    QVBoxLayout, QHBoxLayout, QFormLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QCheckBox,
    QTableWidget, QTableWidgetItem, QMessageBox, QDateEdit,
    QSpinBox, QTextEdit, QTabWidget, QDialog, QHeaderView,
    QGroupBox, QScrollArea, QFrame, QSplitter, QListWidget,
    QListWidgetItem, QAbstractItemView
)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QFont, QColor, QPalette

from models import (
    giris_yap, kayit_ol, kayit_sonrasi_oneriler,
    tum_turleri_getir, NormalKullanici, YoneticiKullanici
)
from database import initialize_db


RENK = {
    "arkaplan":   "#141414",
    "panel":      "#1f1f1f",
    "kart":       "#2a2a2a",
    "vurgu":      "#e50914",
    "vurgu2":     "#b20710",
    "metin":      "#ffffff",
    "metin2":     "#aaaaaa",
    "giris":      "#333333",
    "hata":       "#ff4444",
    "basari":     "#46d369",
}

STIL = f"""
QWidget {{
    background-color: {RENK['arkaplan']};
    color: {RENK['metin']};
    font-family: Arial;
    font-size: 13px;
}}
QLineEdit, QComboBox, QSpinBox, QDateEdit, QTextEdit {{
    background-color: {RENK['giris']};
    color: {RENK['metin']};
    border: 1px solid #555;
    border-radius: 4px;
    padding: 6px;
}}
QPushButton {{
    background-color: {RENK['vurgu']};
    color: white;
    border: none;
    border-radius: 4px;
    padding: 8px 16px;
    font-weight: bold;
}}
QPushButton:hover {{ background-color: {RENK['vurgu2']}; }}
QPushButton#btn_ikincil {{
    background-color: {RENK['panel']};
    border: 1px solid {RENK['vurgu']};
}}
QPushButton#btn_ikincil:hover {{ background-color: #3a3a3a; }}
QTableWidget {{
    background-color: {RENK['panel']};
    gridline-color: #333;
    border: none;
}}
QHeaderView::section {{
    background-color: #2a2a2a;
    color: {RENK['metin']};
    padding: 6px;
    border: none;
    font-weight: bold;
}}
QTabWidget::pane {{ border: none; }}
QTabBar::tab {{
    background: {RENK['panel']};
    color: {RENK['metin2']};
    padding: 8px 20px;
    border-bottom: 2px solid transparent;
}}
QTabBar::tab:selected {{
    color: {RENK['metin']};
    border-bottom: 2px solid {RENK['vurgu']};
}}
QLabel#baslik {{
    font-size: 22px;
    font-weight: bold;
    color: {RENK['vurgu']};
}}
QLabel#alt_baslik {{
    font-size: 16px;
    font-weight: bold;
}}
QGroupBox {{
    border: 1px solid #444;
    border-radius: 6px;
    margin-top: 12px;
    padding-top: 10px;
}}
QGroupBox::title {{
    color: {RENK['vurgu']};
    font-weight: bold;
}}
QScrollBar:vertical {{ width: 8px; background: {RENK['arkaplan']}; }}
QScrollBar::handle:vertical {{ background: #555; border-radius: 4px; }}
"""


def yeni_tablo(sutunlar: list) -> QTableWidget:
    t = QTableWidget()
    t.setColumnCount(len(sutunlar))
    t.setHorizontalHeaderLabels(sutunlar)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.horizontalHeader().setStretchLastSection(True)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    t.setAlternatingRowColors(True)
    t.setStyleSheet("alternate-background-color: #252525;")
    return t


def tablo_doldur(tablo: QTableWidget, satirlar: list):
    tablo.setRowCount(len(satirlar))
    for r, row in enumerate(satirlar):
        for c, val in enumerate(row):
            item = QTableWidgetItem(str(val) if val is not None else "—")
            item.setTextAlignment(Qt.AlignCenter)
            tablo.setItem(r, c, item)


class GirisSayfasi(QWidget):
    def __init__(self, stack: QStackedWidget, pencere):
        super().__init__()
        self.stack = stack
        self.pencere = pencere
        self._ui()

    def _ui(self):
        ana = QVBoxLayout(self)
        ana.setAlignment(Qt.AlignCenter)

        logo = QLabel("NETFLIXIM")
        logo.setObjectName("baslik")
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet(f"font-size:36px; font-weight:bold; color:{RENK['vurgu']}; letter-spacing:4px;")
        ana.addWidget(logo)
        ana.addSpacing(30)

        kutu = QGroupBox("Giriş Yap")
        kutu.setFixedWidth(380)
        form = QFormLayout(kutu)
        form.setSpacing(12)

        self.email = QLineEdit(); self.email.setPlaceholderText("ornek@mail.com")
        self.sifre = QLineEdit(); self.sifre.setEchoMode(QLineEdit.Password)
        self.sifre.setPlaceholderText("Şifreniz")

        form.addRow("E-posta:", self.email)
        form.addRow("Şifre:", self.sifre)

        btn_giris = QPushButton("Giriş Yap")
        btn_giris.clicked.connect(self._giris)
        btn_kayit = QPushButton("Kayıt Ol")
        btn_kayit.setObjectName("btn_ikincil")
        btn_kayit.clicked.connect(self._kayit_sayfasina_git)

        form.addRow(btn_giris)
        form.addRow(btn_kayit)

        self.hata_lbl = QLabel("")
        self.hata_lbl.setStyleSheet(f"color:{RENK['hata']};")
        self.hata_lbl.setAlignment(Qt.AlignCenter)
        form.addRow(self.hata_lbl)

        kutu_sarici = QHBoxLayout()
        kutu_sarici.addStretch()
        kutu_sarici.addWidget(kutu)
        kutu_sarici.addStretch()
        ana.addLayout(kutu_sarici)

    def _giris(self):
        email = self.email.text().strip()
        sifre = self.sifre.text()
        if not email or not sifre:
            self.hata_lbl.setText("Lütfen tüm alanları doldurun.")
            return
        kullanici, hata = giris_yap(email, sifre)
        if hata:
            self.hata_lbl.setText(hata)
        else:
            self.pencere.kullanici_giris(kullanici)

    def _kayit_sayfasina_git(self):
        self.stack.setCurrentIndex(1)


class KayitSayfasi(QWidget):
    def __init__(self, stack: QStackedWidget, pencere):
        super().__init__()
        self.stack = stack
        self.pencere = pencere
        self._ui()

    def _ui(self):
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        ic = QWidget()
        scroll.setWidget(ic)
        ana_layout = QVBoxLayout(self)
        ana_layout.addWidget(scroll)

        layout = QVBoxLayout(ic)
        layout.setAlignment(Qt.AlignCenter)

        baslik = QLabel("Kayıt Ol")
        baslik.setObjectName("baslik")
        baslik.setAlignment(Qt.AlignCenter)
        layout.addWidget(baslik)
        layout.addSpacing(10)

        kutu = QGroupBox("Kişisel Bilgiler")
        kutu.setFixedWidth(460)
        form = QFormLayout(kutu)
        form.setSpacing(10)

        self.ad = QLineEdit()
        self.soyad = QLineEdit()
        self.email = QLineEdit()
        self.sifre = QLineEdit(); self.sifre.setEchoMode(QLineEdit.Password)
        self.sifre2 = QLineEdit(); self.sifre2.setEchoMode(QLineEdit.Password)
        self.dogum = QDateEdit(QDate(2000, 1, 1)); self.dogum.setCalendarPopup(True)
        self.cinsiyet = QComboBox(); self.cinsiyet.addItems(["Belirtilmedi", "Erkek", "Kadın"])
        self.ulke = QLineEdit(); self.ulke.setPlaceholderText("Türkiye")

        form.addRow("Ad:", self.ad)
        form.addRow("Soyad:", self.soyad)
        form.addRow("E-posta:", self.email)
        form.addRow("Şifre:", self.sifre)
        form.addRow("Şifre Tekrar:", self.sifre2)
        form.addRow("Doğum Tarihi:", self.dogum)
        form.addRow("Cinsiyet:", self.cinsiyet)
        form.addRow("Ülke:", self.ulke)

        layout.addWidget(kutu, alignment=Qt.AlignCenter)


        tur_kutu = QGroupBox("Favori Türler (3 tane seçin)")
        tur_kutu.setFixedWidth(460)
        tur_layout = QVBoxLayout(tur_kutu)
        self.tur_checkboxlar = []
        self.turler = tum_turleri_getir()
        grid = QGridLayout()
        for i, (tid, tad) in enumerate(self.turler):
            cb = QCheckBox(tad)
            cb.tur_id = tid
            self.tur_checkboxlar.append(cb)
            grid.addWidget(cb, i // 3, i % 3)
        tur_layout.addLayout(grid)
        layout.addWidget(tur_kutu, alignment=Qt.AlignCenter)

        btn_kayit = QPushButton("Kayıt Ol")
        btn_kayit.setFixedWidth(460)
        btn_kayit.clicked.connect(self._kayit)
        layout.addWidget(btn_kayit, alignment=Qt.AlignCenter)

        btn_geri = QPushButton("Giriş Sayfasına Dön")
        btn_geri.setObjectName("btn_ikincil")
        btn_geri.setFixedWidth(460)
        btn_geri.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        layout.addWidget(btn_geri, alignment=Qt.AlignCenter)

        self.hata_lbl = QLabel("")
        self.hata_lbl.setStyleSheet(f"color:{RENK['hata']};")
        self.hata_lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.hata_lbl)

    def _kayit(self):
        ad = self.ad.text().strip()
        soyad = self.soyad.text().strip()
        email = self.email.text().strip()
        sifre = self.sifre.text()
        sifre2 = self.sifre2.text()
        dogum = self.dogum.date().toPyDate()
        cinsiyet = self.cinsiyet.currentText()
        ulke = self.ulke.text().strip() or "Belirtilmedi"

        secili_turler = [cb.tur_id for cb in self.tur_checkboxlar if cb.isChecked()]


        if not all([ad, soyad, email, sifre, sifre2, ulke]):
            self.hata_lbl.setText("Lütfen tüm alanları doldurun."); return
        if "@" not in email:
            self.hata_lbl.setText("Geçersiz e-posta formatı."); return
        if sifre != sifre2:
            self.hata_lbl.setText("Şifreler eşleşmiyor."); return
        if len(sifre) < 6:
            self.hata_lbl.setText("Şifre en az 6 karakter olmalı."); return
        if dogum >= date.today():
            self.hata_lbl.setText("Doğum tarihi bugünden küçük olmalı."); return
        if len(secili_turler) != 3:
            self.hata_lbl.setText("Tam olarak 3 tür seçmelisiniz."); return

        kid, hata = kayit_ol(ad, soyad, email, sifre, str(dogum), cinsiyet, ulke, secili_turler)
        if hata:
            self.hata_lbl.setText(hata); return

        oneriler = kayit_sonrasi_oneriler(kid)
        dlg = OneriDialogu(oneriler, self)
        dlg.exec_()
        self.stack.setCurrentIndex(0)


class OneriDialogu(QDialog):
    def __init__(self, oneriler, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Size Özel Öneriler")
        self.setMinimumWidth(600)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("🎬 Favori türlerinize göre önerilerimiz:"))
        t = yeni_tablo(["İçerik Adı", "Tür", "Tip", "Puan"])
        rows = [(r[1], r[3], r[2], f"{r[4]:.1f}") for r in oneriler]
        tablo_doldur(t, rows)
        layout.addWidget(t)
        btn = QPushButton("Tamam, Giriş Yap")
        btn.clicked.connect(self.accept)
        layout.addWidget(btn)


class KullaniciAnaSayfasi(QWidget):
    def __init__(self, kullanici: NormalKullanici, pencere):
        super().__init__()
        self.kullanici = kullanici
        self.pencere = pencere
        self._ui()
        self._icerik_yukle()

    def _ui(self):
        ana = QVBoxLayout(self)
        ana.setSpacing(0)
        ana.setContentsMargins(0, 0, 0, 0)


        ust = QWidget(); ust.setStyleSheet(f"background:{RENK['panel']};")
        ust_layout = QHBoxLayout(ust)
        logo = QLabel("NETFLIXIM")
        logo.setStyleSheet(f"color:{RENK['vurgu']}; font-size:22px; font-weight:bold;")
        ust_layout.addWidget(logo)
        ust_layout.addStretch()
        hosgeldin = QLabel(self.kullanici.ana_sayfa_basligi())
        hosgeldin.setStyleSheet(f"color:{RENK['metin2']};")
        ust_layout.addWidget(hosgeldin)
        btn_cikis = QPushButton("Çıkış")
        btn_cikis.setObjectName("btn_ikincil")
        btn_cikis.clicked.connect(self.pencere.cikis)
        ust_layout.addWidget(btn_cikis)
        ana.addWidget(ust)


        self.tabs = QTabWidget()
        self.tabs.addTab(self._icerik_sekmesi(), "🎬 İçerikler")
        self.tabs.addTab(self._favori_sekmesi(), "❤️ Favoriler")
        self.tabs.addTab(self._gecmis_sekmesi(), "📋 Geçmiş")
        self.tabs.addTab(self._profil_sekmesi(), "👤 Profil")
        self.tabs.addTab(self._oneri_sekmesi(), "⭐ Öneriler")
        self.tabs.currentChanged.connect(self._sekme_degisti)
        ana.addWidget(self.tabs)


    def _icerik_sekmesi(self):
        w = QWidget()
        layout = QVBoxLayout(w)

        filtre_kutu = QGroupBox("Ara / Filtrele")
        filtre_layout = QVBoxLayout(filtre_kutu)

        # Satır 1: arama, tür, tip, sıralama
        filtre1 = QHBoxLayout()
        self.arama = QLineEdit(); self.arama.setPlaceholderText("İçerik adı...")
        self.tur_combo = QComboBox()
        self.tur_combo.addItem("Tüm Türler", None)
        for tid, tad in tum_turleri_getir():
            self.tur_combo.addItem(tad, tid)
        self.tip_combo = QComboBox()
        self.tip_combo.addItems(["Tümü", "Film", "Dizi", "Tv Show"])
        self.siralama_combo = QComboBox()
        self.siralama_combo.addItems(["A-Z", "En Yüksek Puan", "En Çok İzlenen"])
        filtre1.addWidget(QLabel("Arama:")); filtre1.addWidget(self.arama)
        filtre1.addWidget(QLabel("Tür:")); filtre1.addWidget(self.tur_combo)
        filtre1.addWidget(QLabel("Tip:")); filtre1.addWidget(self.tip_combo)
        filtre1.addWidget(QLabel("Sırala:")); filtre1.addWidget(self.siralama_combo)
        filtre_layout.addLayout(filtre1)

        # Satır 2: yayın yılı, minimum puan, butonlar
        filtre2 = QHBoxLayout()
        self.yayin_yili_spin = QSpinBox()
        self.yayin_yili_spin.setRange(0, 2030)
        self.yayin_yili_spin.setValue(0)
        self.yayin_yili_spin.setSpecialValueText("Tüm Yıllar")
        self.yayin_yili_spin.setFixedWidth(110)

        self.min_puan_spin = QSpinBox()
        self.min_puan_spin.setRange(0, 10)
        self.min_puan_spin.setValue(0)
        self.min_puan_spin.setSpecialValueText("Min. Puan Yok")
        self.min_puan_spin.setFixedWidth(130)

        btn_ara = QPushButton("Ara")
        btn_ara.clicked.connect(self._icerik_yukle)
        btn_temizle = QPushButton("Temizle"); btn_temizle.setObjectName("btn_ikincil")
        btn_temizle.clicked.connect(self._temizle)

        filtre2.addWidget(QLabel("Yayın Yılı:")); filtre2.addWidget(self.yayin_yili_spin)
        filtre2.addWidget(QLabel("Min. Puan:")); filtre2.addWidget(self.min_puan_spin)
        filtre2.addStretch()
        filtre2.addWidget(btn_ara); filtre2.addWidget(btn_temizle)
        filtre_layout.addLayout(filtre2)

        layout.addWidget(filtre_kutu)


        self.icerik_tablo = yeni_tablo([
            "ID", "Program Adı", "Tip", "Türler",
            "Bölüm", "Süre (dk)", "Ortalama Puan", "İzlenme"
        ])
        self.icerik_tablo.doubleClicked.connect(self._icerik_detay_ac)
        layout.addWidget(self.icerik_tablo)

        btn_layout = QHBoxLayout()
        btn_izle = QPushButton("▶ İzle")
        btn_izle.clicked.connect(self._izle)
        btn_fav = QPushButton("❤ Favoriye Ekle")
        btn_fav.clicked.connect(self._favori_ekle)
        btn_puan = QPushButton("⭐ Puan Ver")
        btn_puan.clicked.connect(self._puan_ver)
        btn_detay = QPushButton("📄 Detay")
        btn_detay.clicked.connect(self._icerik_detay_ac)
        for b in [btn_izle, btn_fav, btn_puan, btn_detay]:
            btn_layout.addWidget(b)
        layout.addLayout(btn_layout)
        return w

    def _temizle(self):
        self.arama.clear()
        self.tur_combo.setCurrentIndex(0)
        self.tip_combo.setCurrentIndex(0)
        self.siralama_combo.setCurrentIndex(0)
        self.yayin_yili_spin.setValue(0)
        self.min_puan_spin.setValue(0)
        self._icerik_yukle()

    def _icerik_yukle(self):
        siralama_map = {0: "program_adi", 1: "ort_puan", 2: "toplam_izlenme"}
        siralama = siralama_map.get(self.siralama_combo.currentIndex(), "program_adi")
        tip_val = self.tip_combo.currentText()
        tip = None if tip_val == "Tümü" else tip_val
        tur_id = self.tur_combo.currentData()
        yayin_yili = self.yayin_yili_spin.value() if self.yayin_yili_spin.value() > 0 else None
        min_puan = self.min_puan_spin.value() if self.min_puan_spin.value() > 0 else None
        rows = self.kullanici.icerik_listele(
            arama=self.arama.text().strip(),
            tur_id=tur_id, tip=tip, siralama=siralama,
            min_puan=min_puan, yayin_yili=yayin_yili
        )
        tablo_rows = [(r[0], r[1], r[2], r[3] or "—", r[4], r[5],
                       f"{r[6]:.1f}", r[7]) for r in rows]
        tablo_doldur(self.icerik_tablo, tablo_rows)

    def _secili_program_id(self):
        row = self.icerik_tablo.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Uyarı", "Lütfen bir içerik seçin.")
            return None
        return int(self.icerik_tablo.item(row, 0).text())

    def _izle(self):
        pid = self._secili_program_id()
        if pid is None: return
        row_data, kp_row, izleme_log = self.kullanici.icerik_detay(pid)
        if not row_data: return

        dlg = IzlemeDialogu(self.kullanici, pid, row_data, izleme_log, self)
        dlg.exec_()
        self._icerik_yukle()

    def _favori_ekle(self):
        pid = self._secili_program_id()
        if pid is None: return
        self.kullanici.favori_ekle(pid)
        QMessageBox.information(self, "Başarılı", "Favorilere eklendi! ❤️")

    def _puan_ver(self):
        pid = self._secili_program_id()
        if pid is None: return
        _, kp_row, _ = self.kullanici.icerik_detay(pid)
        if kp_row is None:
            QMessageBox.warning(self, "Uyarı", "Puan vermek için önce izlemelisiniz.")
            return
        dlg = PuanDialogu(self.kullanici, pid, kp_row[0] if kp_row else None, self)
        dlg.exec_()
        self._icerik_yukle()

    def _icerik_detay_ac(self):
        pid = self._secili_program_id()
        if pid is None: return
        row_data, kp_row, izleme_log = self.kullanici.icerik_detay(pid)
        dlg = DetayDialogu(self.kullanici, pid, row_data, kp_row, izleme_log, self)
        dlg.exec_()
        self._icerik_yukle()


    def _favori_sekmesi(self):
        w = QWidget()
        layout = QVBoxLayout(w)

        filtre = QHBoxLayout()
        self.fav_tur = QComboBox()
        self.fav_tur.addItem("Tüm Türler", None)
        for tid, tad in tum_turleri_getir():
            self.fav_tur.addItem(tad, tid)
        btn_fav_filtre = QPushButton("Filtrele")
        btn_fav_filtre.clicked.connect(self._favorileri_yukle)
        filtre.addWidget(QLabel("Tür:")); filtre.addWidget(self.fav_tur)
        filtre.addWidget(btn_fav_filtre); filtre.addStretch()
        layout.addLayout(filtre)

        self.fav_tablo = yeni_tablo(["ID", "Program Adı", "Tip", "Türler", "Eklenme Tarihi"])
        layout.addWidget(self.fav_tablo)

        btn_cikar = QPushButton("❌ Favoriden Çıkar")
        btn_cikar.clicked.connect(self._favori_cikar)
        layout.addWidget(btn_cikar)
        return w

    def _favorileri_yukle(self):
        tur_id = self.fav_tur.currentData()
        rows = self.kullanici.favoriler(tur_id)
        tablo_doldur(self.fav_tablo, rows)

    def _favori_cikar(self):
        row = self.fav_tablo.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Uyarı", "Lütfen bir içerik seçin."); return
        pid = int(self.fav_tablo.item(row, 0).text())
        self.kullanici.favori_cikar(pid)
        self._favorileri_yukle()


    def _gecmis_sekmesi(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        self.gecmis_tablo = yeni_tablo([
            "Program Adı", "İzleme Tarihi", "Bölüm", "Süre (dk)", "Puan", "Tamamlandı"
        ])
        layout.addWidget(self.gecmis_tablo)
        return w

    def _gecmis_yukle(self):
        rows = self.kullanici.izleme_gecmisi()
        fmt_rows = []
        for r in rows:
            tarih = r[1].strftime("%d.%m.%Y %H:%M") if r[1] else "—"
            tamamlandi = "✅" if r[5] else "❌"
            fmt_rows.append((r[0], tarih, r[2] or "—", r[3] or "—", r[4] or "—", tamamlandi))
        tablo_doldur(self.gecmis_tablo, fmt_rows)


    def _profil_sekmesi(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setAlignment(Qt.AlignTop)

        kutu = QGroupBox("Profil Bilgileri")
        form = QFormLayout(kutu)

        self.profil_ad = QLineEdit()
        self.profil_soyad = QLineEdit()
        self.profil_email = QLineEdit(); self.profil_email.setReadOnly(True)
        self.profil_ulke = QLineEdit()
        self.profil_sifre = QLineEdit(); self.profil_sifre.setEchoMode(QLineEdit.Password)
        self.profil_sifre.setPlaceholderText("(boş bırakırsanız değişmez)")
        self.profil_izleme_sayisi = QLabel()
        self.profil_toplam_sure = QLabel()
        self.profil_ort_puan = QLabel()
        self.profil_dogum = QLabel()
        self.profil_favori_turler = QLabel()

        form.addRow("Ad:", self.profil_ad)
        form.addRow("Soyad:", self.profil_soyad)
        form.addRow("E-posta:", self.profil_email)
        form.addRow("Doğum Tarihi:", self.profil_dogum)
        form.addRow("Ülke:", self.profil_ulke)
        form.addRow("Yeni Şifre:", self.profil_sifre)
        form.addRow("Favori Türler:", self.profil_favori_turler)
        form.addRow("İzlenen İçerik:", self.profil_izleme_sayisi)
        form.addRow("Toplam İzleme (dk):", self.profil_toplam_sure)
        form.addRow("Ortalama Puan:", self.profil_ort_puan)

        btn_kaydet = QPushButton("Güncelle")
        btn_kaydet.clicked.connect(self._profil_guncelle)
        form.addRow(btn_kaydet)
        layout.addWidget(kutu)

        # Favori tür güncelleme grubu
        tur_kutu = QGroupBox("Favori Türleri Güncelle (3 tane seçin)")
        tur_layout = QVBoxLayout(tur_kutu)
        self.profil_tur_checkboxlar = []
        grid = QGridLayout()
        for i, (tid, tad) in enumerate(tum_turleri_getir()):
            cb = QCheckBox(tad)
            cb.tur_id = tid
            self.profil_tur_checkboxlar.append(cb)
            grid.addWidget(cb, i // 3, i % 3)
        tur_layout.addLayout(grid)
        btn_tur_guncelle = QPushButton("Favori Türleri Güncelle")
        btn_tur_guncelle.clicked.connect(self._favori_tur_guncelle)
        tur_layout.addWidget(btn_tur_guncelle)
        layout.addWidget(tur_kutu)
        return w

    def _favori_tur_guncelle(self):
        secili = [cb.tur_id for cb in self.profil_tur_checkboxlar if cb.isChecked()]
        basarili, mesaj = self.kullanici.favori_tur_guncelle(secili)
        if basarili:
            QMessageBox.information(self, "Başarılı", mesaj)
            self._profil_yukle()
        else:
            QMessageBox.warning(self, "Uyarı", mesaj)

    def _profil_yukle(self):
        row = self.kullanici.profil_getir()
        if not row: return
        ad, soyad, email, dogum, ulke, izlenen, sure, ort = row
        self.profil_ad.setText(ad)
        self.profil_soyad.setText(soyad)
        self.profil_email.setText(email)
        self.profil_dogum.setText(str(dogum))
        self.profil_ulke.setText(ulke or "")
        self.profil_izleme_sayisi.setText(str(izlenen))
        self.profil_toplam_sure.setText(str(sure))
        self.profil_ort_puan.setText(f"{ort:.1f}")
        turler = self.kullanici.favori_turleri()
        mevcut_tur_idler = {t[0] for t in turler}
        self.profil_favori_turler.setText(", ".join(t[1] for t in turler))
        # Favori tür checkbox'larını işaretle
        for cb in self.profil_tur_checkboxlar:
            cb.setChecked(cb.tur_id in mevcut_tur_idler)

    def _profil_guncelle(self):
        ad = self.profil_ad.text().strip()
        soyad = self.profil_soyad.text().strip()
        ulke = self.profil_ulke.text().strip()
        sifre = self.profil_sifre.text() or None
        if not ad or not soyad:
            QMessageBox.warning(self, "Uyarı", "Ad ve soyad boş bırakılamaz."); return
        if sifre and len(sifre) < 6:
            QMessageBox.warning(self, "Uyarı", "Şifre en az 6 karakter olmalı."); return
        self.kullanici.profil_guncelle(ad, soyad, ulke, sifre)
        QMessageBox.information(self, "Başarılı", "Profil güncellendi.")
        self.profil_sifre.clear()


    def _oneri_sekmesi(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        lbl = QLabel("🎯 Size Özel Öneriler (Favori türleriniz + Benzer kullanıcılar)")
        lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl)
        self.oneri_tablo = yeni_tablo(["ID", "Program Adı", "Tip", "Puan", "Türler"])
        layout.addWidget(self.oneri_tablo)
        return w

    def _onerileri_yukle(self):
        rows = self.kullanici.onerileri_getir()
        tablo_rows = [(r[0], r[1], r[2], f"{r[3]:.1f}", r[4]) for r in rows]
        tablo_doldur(self.oneri_tablo, tablo_rows)


    def _sekme_degisti(self, idx):
        if idx == 1: self._favorileri_yukle()
        elif idx == 2: self._gecmis_yukle()
        elif idx == 3: self._profil_yukle()
        elif idx == 4: self._onerileri_yukle()



class IzlemeDialogu(QDialog):
    def __init__(self, kullanici, pid, row_data, izleme_log, parent=None):
        super().__init__(parent)
        self.kullanici = kullanici
        self.pid = pid
        self.row_data = row_data
        self.setWindowTitle(f"▶ {row_data[1]}")
        self.setMinimumWidth(500)
        layout = QVBoxLayout(self)

        bolum_sayisi = row_data[5] or 1
        sure = row_data[6] or 0
        tipi = row_data[3]


        self.baslangic_bolum = 1
        self.baslangic_sure = 0
        if izleme_log:
            b, s = izleme_log
            cevap = QMessageBox.question(
                self, "Devam et?",
                f"{b}. bölüm {s}. dakikadan devam etmek ister misiniz?",
                QMessageBox.Yes | QMessageBox.No
            )
            if cevap == QMessageBox.Yes:
                self.baslangic_bolum = b
                self.baslangic_sure = s

        form = QFormLayout()
        self.bolum_spin = QSpinBox()
        self.bolum_spin.setRange(1, bolum_sayisi)
        self.bolum_spin.setValue(self.baslangic_bolum)
        self.sure_spin = QSpinBox()
        self.sure_spin.setRange(0, sure if sure > 0 else 999)
        self.sure_spin.setValue(self.baslangic_sure)
        self.sure_spin.setSuffix(" dk")

        if tipi in ("Dizi", "Tv Show"):
            form.addRow("Bölüm No:", self.bolum_spin)
        form.addRow(f"İzleme Süresi (max {sure} dk):", self.sure_spin)

        layout.addLayout(form)

        # Puan verme alanı
        puan_grp = QGroupBox("Puan Ver (1-10)")
        puan_layout = QHBoxLayout(puan_grp)
        self.puan_spin_izleme = QSpinBox()
        self.puan_spin_izleme.setRange(1, 10)
        self.puan_spin_izleme.setValue(5)
        self.puan_ver_cb = QCheckBox("Puan vermek istiyorum")
        puan_layout.addWidget(self.puan_ver_cb)
        puan_layout.addWidget(self.puan_spin_izleme)
        layout.addWidget(puan_grp)

        btn_layout = QHBoxLayout()
        btn_tamamla = QPushButton("✅ İzlemeyi Tamamla")
        btn_tamamla.clicked.connect(lambda: self._kaydet(True))
        btn_kaydet = QPushButton("💾 Kaldığım Yere Kaydet")
        btn_kaydet.setObjectName("btn_ikincil")
        btn_kaydet.clicked.connect(lambda: self._kaydet(False))
        btn_layout.addWidget(btn_tamamla)
        btn_layout.addWidget(btn_kaydet)
        layout.addLayout(btn_layout)

    def _kaydet(self, tamamlandi):
        bolum = self.bolum_spin.value()
        sure = self.sure_spin.value()
        self.kullanici.izle(self.pid, bolum, sure, tamamlandi)
        if self.puan_ver_cb.isChecked():
            self.kullanici.puan_ver(self.pid, self.puan_spin_izleme.value())
        msg = "İzleme tamamlandı! ✅" if tamamlandi else f"Kaydedildi: Bölüm {bolum}, {sure}. dakika."
        QMessageBox.information(self, "Bilgi", msg)
        self.accept()


class PuanDialogu(QDialog):
    def __init__(self, kullanici, pid, mevcut_puan, parent=None):
        super().__init__(parent)
        self.kullanici = kullanici
        self.pid = pid
        self.setWindowTitle("Puan Ver")
        layout = QVBoxLayout(self)
        lbl = QLabel(f"Mevcut puan: {mevcut_puan or 'Yok'}")
        layout.addWidget(lbl)
        self.puan_spin = QSpinBox()
        self.puan_spin.setRange(1, 10)
        if mevcut_puan:
            self.puan_spin.setValue(mevcut_puan)
        layout.addWidget(QLabel("Puan (1-10):"))
        layout.addWidget(self.puan_spin)
        btn = QPushButton("Puanı Kaydet")
        btn.clicked.connect(self._kaydet)
        layout.addWidget(btn)

    def _kaydet(self):
        self.kullanici.puan_ver(self.pid, self.puan_spin.value())
        QMessageBox.information(self, "Başarılı", f"Puanınız kaydedildi: {self.puan_spin.value()} ⭐")
        self.accept()


class DetayDialogu(QDialog):
    def __init__(self, kullanici, pid, row_data, kp_row, izleme_log, parent=None):
        super().__init__(parent)
        self.kullanici = kullanici
        self.pid = pid
        self.row_data = row_data
        self.izleme_log = izleme_log
        self.setWindowTitle(f"📄 {row_data[1]}")
        self.setMinimumWidth(560)
        layout = QVBoxLayout(self)

        # Bilgi etiketi
        izlendi_mi = "✅ İzlendi" if kp_row else "❌ Henüz İzlenmedi"
        tamamlandi_str = ""
        kendi_puan_str = "—"
        if kp_row:
            tamamlandi_str = f"<b>Tamamlandı:</b> {'✅' if kp_row[1] else '❌'}<br>"
            kendi_puan_str = str(kp_row[0]) if kp_row[0] else "—"

        kalindi_str = ""
        if izleme_log:
            kalindi_str = f"<b>Kaldığınız Yer:</b> {izleme_log[0]}. Bölüm, {izleme_log[1]}. dk<br>"

        bilgi = f"""
<b>Ad:</b> {row_data[1]}<br>
<b>Açıklama:</b> {row_data[2] or '—'}<br>
<b>Tip:</b> {row_data[3]}<br>
<b>Türler:</b> {row_data[4] or '—'}<br>
<b>Bölüm Sayısı:</b> {row_data[5]}<br>
<b>Bölüm Süresi:</b> {row_data[6]} dk<br>
<b>Yayın Yılı:</b> {row_data[7]}<br>
<b>Ortalama Puan:</b> {float(row_data[9]):.1f} ⭐<br>
<b>Toplam İzlenme:</b> {row_data[8]}<br>
<b>Durum:</b> {izlendi_mi}<br>
<b>Sizin Puanınız:</b> {kendi_puan_str}<br>
{tamamlandi_str}{kalindi_str}"""

        lbl = QLabel(bilgi)
        lbl.setWordWrap(True)
        lbl.setTextFormat(Qt.RichText)
        layout.addWidget(lbl)

        # Dizi ise bölüm seçme alanı
        tipi = row_data[3]
        bolum_sayisi = row_data[5] or 1
        if tipi in ("Dizi", "Tv Show"):
            bolum_grp = QGroupBox("Bölüm Seç")
            bolum_layout = QHBoxLayout(bolum_grp)
            bolum_layout.addWidget(QLabel("Bölüm No:"))
            self.detay_bolum_spin = QSpinBox()
            self.detay_bolum_spin.setRange(1, bolum_sayisi)
            # Kaldığı bölümden başlat
            if izleme_log:
                self.detay_bolum_spin.setValue(izleme_log[0])
            bolum_layout.addWidget(self.detay_bolum_spin)
            bolum_layout.addStretch()
            layout.addWidget(bolum_grp)
        else:
            self.detay_bolum_spin = None

        # Butonlar
        btn_layout = QHBoxLayout()
        fav_text = "❌ Favoriden Çıkar" if kullanici.favori_mi(pid) else "❤️ Favoriye Ekle"
        self.btn_fav = QPushButton(fav_text)
        self.btn_fav.clicked.connect(self._fav_toggle)
        btn_izle = QPushButton("▶ İzle")
        btn_izle.clicked.connect(self._izle)
        btn_layout.addWidget(self.btn_fav)
        btn_layout.addWidget(btn_izle)
        layout.addLayout(btn_layout)

    def _fav_toggle(self):
        if self.kullanici.favori_mi(self.pid):
            self.kullanici.favori_cikar(self.pid)
            self.btn_fav.setText("❤️ Favoriye Ekle")
        else:
            self.kullanici.favori_ekle(self.pid)
            self.btn_fav.setText("❌ Favoriden Çıkar")

    def _izle(self):
        # Eğer dizi ise seçilen bölümü izleme dialoguna ilet
        if self.detay_bolum_spin is not None:
            secili_bolum = self.detay_bolum_spin.value()
            # izleme_log'u seçilen bölüme göre ayarla
            if self.izleme_log and self.izleme_log[0] == secili_bolum:
                log = self.izleme_log
            else:
                log = None
        else:
            log = self.izleme_log
        dlg = IzlemeDialogu(self.kullanici, self.pid, self.row_data, log, self)
        if self.detay_bolum_spin is not None:
            dlg.bolum_spin.setValue(self.detay_bolum_spin.value())
        dlg.exec_()


class YoneticiPaneli(QWidget):
    def __init__(self, kullanici: YoneticiKullanici, pencere):
        super().__init__()
        self.kullanici = kullanici
        self.pencere = pencere
        self._ui()

    def _ui(self):
        ana = QVBoxLayout(self)
        ana.setSpacing(0)
        ana.setContentsMargins(0, 0, 0, 0)


        ust = QWidget(); ust.setStyleSheet(f"background:{RENK['panel']};")
        ust_layout = QHBoxLayout(ust)
        logo = QLabel("NETFLIXIM — YÖNETİCİ")
        logo.setStyleSheet(f"color:{RENK['vurgu']}; font-size:18px; font-weight:bold;")
        ust_layout.addWidget(logo)
        ust_layout.addStretch()
        btn_cikis = QPushButton("Çıkış")
        btn_cikis.setObjectName("btn_ikincil")
        btn_cikis.clicked.connect(self.pencere.cikis)
        ust_layout.addWidget(btn_cikis)
        ana.addWidget(ust)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._icerik_sekmesi(), "🎬 İçerik Yönetimi")
        self.tabs.addTab(self._tur_sekmesi(), "🏷️ Tür Yönetimi")
        self.tabs.addTab(self._kullanici_sekmesi(), "👥 Kullanıcılar")
        self.tabs.addTab(self._rapor_sekmesi(), "📊 Raporlar")
        self.tabs.currentChanged.connect(self._sekme_degisti)
        ana.addWidget(self.tabs)
        self._icerik_yukle()

    def _icerik_sekmesi(self):
        w = QWidget()
        layout = QVBoxLayout(w)

        self.ynt_icerik_tablo = yeni_tablo(
            ["ID", "Program Adı", "Tip", "Türler", "Bölüm", "Yayın Yılı", "İzlenme"]
        )
        layout.addWidget(self.ynt_icerik_tablo)

        btn_layout = QHBoxLayout()
        btn_ekle = QPushButton("➕ Yeni İçerik")
        btn_ekle.clicked.connect(self._icerik_ekle_dialog)
        btn_guncelle = QPushButton("✏️ Güncelle")
        btn_guncelle.setObjectName("btn_ikincil")
        btn_guncelle.clicked.connect(self._icerik_guncelle_dialog)
        btn_sil = QPushButton("🗑️ Sil")
        btn_sil.setObjectName("btn_ikincil")
        btn_sil.clicked.connect(self._icerik_sil)
        for b in [btn_ekle, btn_guncelle, btn_sil]:
            btn_layout.addWidget(b)
        layout.addLayout(btn_layout)
        return w

    def _icerik_yukle(self):
        rows = self.kullanici.icerik_listele()
        tablo_rows = [(r[0], r[1], r[2], r[3] or "—", r[4], "—", r[7]) for r in rows]
        tablo_doldur(self.ynt_icerik_tablo, tablo_rows)

    def _icerik_ekle_dialog(self):
        dlg = IcerikFormDialogu(self.kullanici, parent=self)
        if dlg.exec_():
            self._icerik_yukle()

    def _icerik_guncelle_dialog(self):
        row = self.ynt_icerik_tablo.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Uyarı", "İçerik seçin."); return
        pid = int(self.ynt_icerik_tablo.item(row, 0).text())
        dlg = IcerikFormDialogu(self.kullanici, program_id=pid, parent=self)
        if dlg.exec_():
            self._icerik_yukle()

    def _icerik_sil(self):
        row = self.ynt_icerik_tablo.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Uyarı", "İçerik seçin."); return
        pid = int(self.ynt_icerik_tablo.item(row, 0).text())
        cevap = QMessageBox.question(self, "Onay", "Bu içeriği silmek istiyor musunuz?",
                                     QMessageBox.Yes | QMessageBox.No)
        if cevap == QMessageBox.Yes:
            self.kullanici.icerik_sil(pid)
            self._icerik_yukle()


    def _tur_sekmesi(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        self.tur_tablo = yeni_tablo(["ID", "Tür Adı"])
        layout.addWidget(self.tur_tablo)

        form = QHBoxLayout()
        self.tur_input = QLineEdit(); self.tur_input.setPlaceholderText("Tür adı...")
        btn_ekle = QPushButton("➕ Ekle"); btn_ekle.clicked.connect(self._tur_ekle)
        btn_guncelle = QPushButton("✏️ Güncelle"); btn_guncelle.setObjectName("btn_ikincil")
        btn_guncelle.clicked.connect(self._tur_guncelle)
        btn_sil = QPushButton("🗑️ Sil"); btn_sil.setObjectName("btn_ikincil")
        btn_sil.clicked.connect(self._tur_sil)
        form.addWidget(self.tur_input)
        form.addWidget(btn_ekle); form.addWidget(btn_guncelle); form.addWidget(btn_sil)
        layout.addLayout(form)
        return w

    def _tur_yukle(self):
        turler = tum_turleri_getir()
        tablo_doldur(self.tur_tablo, turler)

    def _tur_ekle(self):
        adi = self.tur_input.text().strip()
        if not adi: return
        self.kullanici.tur_ekle(adi)
        self.tur_input.clear()
        self._tur_yukle()

    def _tur_guncelle(self):
        row = self.tur_tablo.currentRow()
        if row < 0: return
        tid = int(self.tur_tablo.item(row, 0).text())
        yeni_ad = self.tur_input.text().strip()
        if not yeni_ad: return
        self.kullanici.tur_guncelle(tid, yeni_ad)
        self.tur_input.clear()
        self._tur_yukle()

    def _tur_sil(self):
        row = self.tur_tablo.currentRow()
        if row < 0: return
        tid = int(self.tur_tablo.item(row, 0).text())
        basarili, mesaj = self.kullanici.tur_sil(tid)
        if basarili:
            self._tur_yukle()
        else:
            QMessageBox.warning(self, "Silinemedi", mesaj)


    def _kullanici_sekmesi(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        self.kull_tablo = yeni_tablo(
            ["ID", "Ad", "Soyad", "E-posta", "Rol", "Aktif", "İzlenen", "Toplam Süre (dk)"]
        )
        layout.addWidget(self.kull_tablo)

        btn_layout = QHBoxLayout()
        btn_gecmis = QPushButton("📋 İzleme Geçmişi")
        btn_gecmis.clicked.connect(self._kullanici_gecmis)
        btn_pasif = QPushButton("🚫 Pasif Yap")
        btn_pasif.setObjectName("btn_ikincil")
        btn_pasif.clicked.connect(self._kullanici_pasif)
        btn_layout.addWidget(btn_gecmis); btn_layout.addWidget(btn_pasif)
        layout.addLayout(btn_layout)
        return w

    def _kullanici_yukle(self):
        rows = self.kullanici.kullanicilari_listele()
        tablo_rows = [(r[0], r[1], r[2], r[3], r[4],
                       "✅" if r[5] else "❌", r[6], r[7]) for r in rows]
        tablo_doldur(self.kull_tablo, tablo_rows)

    def _kullanici_gecmis(self):
        row = self.kull_tablo.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Uyarı", "Kullanıcı seçin."); return
        kid = int(self.kull_tablo.item(row, 0).text())
        rows = self.kullanici.kullanici_gecmisi(kid)
        dlg = QDialog(self)
        dlg.setWindowTitle("Kullanıcı İzleme Geçmişi")
        dlg.setMinimumSize(700, 400)
        layout = QVBoxLayout(dlg)
        t = yeni_tablo(["Program", "Tarih", "Bölüm", "Süre", "Puan", "Tamamlandı"])
        fmt_rows = []
        for r in rows:
            tarih = r[1].strftime("%d.%m.%Y") if r[1] else "—"
            fmt_rows.append((r[0], tarih, r[2] or "—", r[3] or "—",
                              r[4] or "—", "✅" if r[5] else "❌"))
        tablo_doldur(t, fmt_rows)
        layout.addWidget(t)
        dlg.exec_()

    def _kullanici_pasif(self):
        row = self.kull_tablo.currentRow()
        if row < 0: return
        kid = int(self.kull_tablo.item(row, 0).text())
        cevap = QMessageBox.question(self, "Onay", "Kullanıcıyı pasif yapmak istiyor musunuz?",
                                     QMessageBox.Yes | QMessageBox.No)
        if cevap == QMessageBox.Yes:
            self.kullanici.kullanici_pasif_yap(kid)
            self._kullanici_yukle()


    def _rapor_sekmesi(self):
        w = QWidget()
        layout = QVBoxLayout(w)

        self.genel_lbl = QLabel()
        self.genel_lbl.setStyleSheet("font-size:14px; padding:10px;")
        layout.addWidget(self.genel_lbl)

        sub_tabs = QTabWidget()

        self.r_izlenen = yeni_tablo(["Program Adı", "Tip", "İzlenme"])
        sub_tabs.addTab(self.r_izlenen, "En Çok İzlenen")

        self.r_puan = yeni_tablo(["Program Adı", "Tip", "Ort. Puan"])
        sub_tabs.addTab(self.r_puan, "En Yüksek Puan")

        self.r_turler = yeni_tablo(["Tür", "Toplam İzlenme"])
        sub_tabs.addTab(self.r_turler, "Popüler Türler")

        self.r_aktif = yeni_tablo(["Kullanıcı", "İzlenen İçerik"])
        sub_tabs.addTab(self.r_aktif, "En Aktif Kullanıcılar")

        self.r_7gun = yeni_tablo(["Program Adı", "İzlenme"])
        sub_tabs.addTab(self.r_7gun, "Son 7 Gün")

        layout.addWidget(sub_tabs)
        return w

    def _rapor_yukle(self):
        k, i, p = self.kullanici.rapor_genel()
        self.genel_lbl.setText(
            f"👥 Toplam Kullanıcı: <b>{k}</b>  |  "
            f"▶ Toplam İzlenme: <b>{i}</b>  |  "
            f"⭐ Toplam Puan: <b>{p}</b>"
        )
        self.genel_lbl.setTextFormat(Qt.RichText)

        tablo_doldur(self.r_izlenen, self.kullanici.rapor_en_cok_izlenen())
        rows_puan = self.kullanici.rapor_en_yuksek_puan()
        tablo_doldur(self.r_puan, [(r[0], r[1], f"{r[2]:.1f}") for r in rows_puan])
        tablo_doldur(self.r_turler, self.kullanici.rapor_en_cok_izlenen_turler())
        tablo_doldur(self.r_aktif, self.kullanici.rapor_en_aktif_kullanicilar())
        tablo_doldur(self.r_7gun, self.kullanici.rapor_son_7_gun())

    def _sekme_degisti(self, idx):
        if idx == 0: self._icerik_yukle()
        elif idx == 1: self._tur_yukle()
        elif idx == 2: self._kullanici_yukle()
        elif idx == 3: self._rapor_yukle()

class IcerikFormDialogu(QDialog):
    def __init__(self, kullanici, program_id=None, parent=None):
        super().__init__(parent)
        self.kullanici = kullanici
        self.program_id = program_id
        self.setWindowTitle("İçerik Ekle" if not program_id else "İçerik Güncelle")
        self.setMinimumWidth(500)
        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.adi = QLineEdit()
        self.aciklama = QTextEdit(); self.aciklama.setFixedHeight(80)
        self.tip = QComboBox(); self.tip.addItems(["Film", "Dizi", "Tv Show"])
        self.bolum = QSpinBox(); self.bolum.setRange(1, 500)
        self.sure = QSpinBox(); self.sure.setRange(1, 999); self.sure.setSuffix(" dk")
        self.yil = QSpinBox(); self.yil.setRange(1900, 2030); self.yil.setValue(2023)

        form.addRow("Program Adı:", self.adi)
        form.addRow("Açıklama:", self.aciklama)
        form.addRow("Tip:", self.tip)
        form.addRow("Bölüm Sayısı:", self.bolum)
        form.addRow("Bölüm Süresi:", self.sure)
        form.addRow("Yayın Yılı:", self.yil)


        tur_grp = QGroupBox("Türler")
        tur_layout = QGridLayout(tur_grp)
        self.tur_cblar = []
        for i, (tid, tad) in enumerate(tum_turleri_getir()):
            cb = QCheckBox(tad); cb.tur_id = tid
            self.tur_cblar.append(cb)
            tur_layout.addWidget(cb, i // 3, i % 3)

        layout.addLayout(form)
        layout.addWidget(tur_grp)

        btn = QPushButton("Kaydet")
        btn.clicked.connect(self._kaydet)
        layout.addWidget(btn)


        if program_id:
            self._doldur(program_id)

    def _doldur(self, pid):
        from database import get_connection
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT program_adi,aciklama,program_tipi,bolum_sayisi,bolum_suresi,yayin_yili FROM Program WHERE program_id=%s;", (pid,))
        row = cur.fetchone()
        cur.execute("SELECT tur_id FROM ProgramTur WHERE program_id=%s;", (pid,))
        tur_idler = {r[0] for r in cur.fetchall()}
        cur.close(); conn.close()
        if row:
            self.adi.setText(row[0])
            self.aciklama.setText(row[1] or "")
            self.tip.setCurrentText(row[2])
            self.bolum.setValue(row[3] or 1)
            self.sure.setValue(row[4] or 1)
            self.yil.setValue(row[5] or 2023)
        for cb in self.tur_cblar:
            cb.setChecked(cb.tur_id in tur_idler)

    def _kaydet(self):
        adi = self.adi.text().strip()
        if not adi:
            QMessageBox.warning(self, "Uyarı", "Program adı boş olamaz."); return
        aciklama = self.aciklama.toPlainText()
        tipi = self.tip.currentText()
        bolum = self.bolum.value()
        sure = self.sure.value()
        yil = self.yil.value()
        tur_idler = [cb.tur_id for cb in self.tur_cblar if cb.isChecked()]

        if self.program_id:
            self.kullanici.icerik_guncelle(self.program_id, adi, aciklama, bolum, sure, yil)
        else:
            self.kullanici.icerik_ekle(adi, aciklama, tipi, bolum, sure, yil, tur_idler)
        self.accept()


class AnaPencere(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Netflixim — İçerik Platformu")
        self.setMinimumSize(1100, 700)
        self.setStyleSheet(STIL)

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)


        self.giris_sayfasi = GirisSayfasi(self.stack, self)
        self.stack.addWidget(self.giris_sayfasi)


        self.kayit_sayfasi = KayitSayfasi(self.stack, self)
        self.stack.addWidget(self.kayit_sayfasi)

        self.stack.setCurrentIndex(0)

    def kullanici_giris(self, kullanici):
        # Oturum başlat
        try:
            kullanici.oturum_baslat()
        except Exception:
            pass
        self._aktif_kullanici = kullanici

        if isinstance(kullanici, YoneticiKullanici):
            panel = YoneticiPaneli(kullanici, self)
        else:
            panel = KullaniciAnaSayfasi(kullanici, self)

        if self.stack.count() > 2:
            w = self.stack.widget(2)
            self.stack.removeWidget(w)
            w.deleteLater()

        self.stack.addWidget(panel)
        self.stack.setCurrentIndex(2)

    def cikis(self):
        # Oturum bitir
        if hasattr(self, '_aktif_kullanici') and self._aktif_kullanici:
            try:
                self._aktif_kullanici.oturum_bitir()
            except Exception:
                pass
            self._aktif_kullanici = None

        self.giris_sayfasi.email.clear()
        self.giris_sayfasi.sifre.clear()
        self.giris_sayfasi.hata_lbl.clear()
        if self.stack.count() > 2:
            w = self.stack.widget(2)
            self.stack.removeWidget(w)
            w.deleteLater()
        self.stack.setCurrentIndex(0)
