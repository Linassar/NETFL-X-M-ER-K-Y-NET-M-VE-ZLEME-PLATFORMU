
import sys
from PyQt5.QtWidgets import QApplication, QMessageBox
from database import initialize_db
from ui import AnaPencere

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Netflixim")

    try:
        initialize_db()
    except Exception as e:
        msg = QMessageBox()
        msg.setWindowTitle("Veritabanı Hatası")
        msg.setText(
            "Veritabanına bağlanılamadı!\n\n"
            f"Hata: {e}\n\n"
            "Lütfen database.py dosyasındaki DB_CONFIG bilgilerini "
            "kendi PostgreSQL bağlantı bilgilerinizle güncelleyin."
        )
        msg.setIcon(QMessageBox.Critical)
        msg.exec_()
        sys.exit(1)

    pencere = AnaPencere()
    pencere.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
