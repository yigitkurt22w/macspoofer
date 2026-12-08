import os
import sys
from PyQt6 import QtCore, QtGui, QtWidgets

class Ui_Dialog(object):
    def setupUi(self, Dialog):
        Dialog.setObjectName("Dialog")
        Dialog.resize(467, 496)
        self.buttonBox = QtWidgets.QDialogButtonBox(parent=Dialog)
        self.buttonBox.setGeometry(QtCore.QRect(120, 460, 341, 32))
        self.buttonBox.setOrientation(QtCore.Qt.Orientation.Horizontal)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.StandardButton.Cancel|QtWidgets.QDialogButtonBox.StandardButton.Ok)
        self.buttonBox.setObjectName("buttonBox")
        self.pushButton = QtWidgets.QPushButton(parent=Dialog)
        self.pushButton.setGeometry(QtCore.QRect(70, 290, 93, 26))
        self.pushButton.setObjectName("pushButton")
        self.pushButton_2 = QtWidgets.QPushButton(parent=Dialog)
        self.pushButton_2.setGeometry(QtCore.QRect(200, 290, 121, 26))
        self.pushButton_2.setObjectName("pushButton_2")
        self.commandLinkButton = QtWidgets.QCommandLinkButton(parent=Dialog)
        self.commandLinkButton.setGeometry(QtCore.QRect(10, 320, 181, 41))
        self.commandLinkButton.setObjectName("commandLinkButton")
        self.commandLinkButton_2 = QtWidgets.QCommandLinkButton(parent=Dialog)
        self.commandLinkButton_2.setGeometry(QtCore.QRect(200, 320, 181, 41))
        self.commandLinkButton_2.setObjectName("commandLinkButton_2")
        self.listView = QtWidgets.QListView(parent=Dialog)
        self.listView.setGeometry(QtCore.QRect(110, 80, 181, 181))
        self.listView.setObjectName("listView")

        self.retranslateUi(Dialog)
        self.buttonBox.accepted.connect(Dialog.accept) # type: ignore
        self.buttonBox.rejected.connect(Dialog.reject) # type: ignore
        QtCore.QMetaObject.connectSlotsByName(Dialog)

        # ---- YENİ MAC VE ORİJİNAL MAC BUTONLARI BAĞLANDI ----
        self.commandLinkButton.clicked.connect(self.mac_degistir)
        self.commandLinkButton_2.clicked.connect(self.eski_mace_don)

    def mac_degistir(self):
        arayuz = "eth0" 
        os.system(f"sudo ifconfig {arayuz} down")
        os.system(f"sudo macchanger -r {arayuz}")
        os.system(f"sudo ifconfig {arayuz} up")
        print("Yeni MAC adresine geçildi.")

    def eski_mace_don(self):
        arayuz = "eth0" 
        os.system(f"sudo ifconfig {arayuz} down")
        os.system(f"sudo macchanger -p {arayuz}")
        os.system(f"sudo ifconfig {arayuz} up")
        print("Orijinal MAC adresine dönüldü.")

    def retranslateUi(self, Dialog):
        _translate = QtCore.QCoreApplication.translate
        Dialog.setWindowTitle(_translate("Dialog", "MAC Spoofer"))
        self.pushButton.setText(_translate("Dialog", "mac değiştir"))
        self.pushButton_2.setText(_translate("Dialog", "eski mac'e dön"))
        self.commandLinkButton.setText(_translate("Dialog", "yeni mac"))
        self.commandLinkButton_2.setText(_translate("Dialog", "orijinal mac"))

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    Dialog = QtWidgets.QDialog()
    ui = Ui_Dialog()
    ui.setupUi(Dialog)
    Dialog.show()
    sys.exit(app.exec())