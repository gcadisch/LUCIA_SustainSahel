# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/dialogs/MailSettingsDialog.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_Dialog(object):
    def setupUi(self, Dialog):
        Dialog.setObjectName("Dialog")
        Dialog.resize(540, 324)
        self.gridLayout_2 = QtWidgets.QGridLayout(Dialog)
        self.gridLayout_2.setObjectName("gridLayout_2")
        self.groupBox = QtWidgets.QGroupBox(Dialog)
        self.groupBox.setObjectName("groupBox")
        self.gridLayout = QtWidgets.QGridLayout(self.groupBox)
        self.gridLayout.setObjectName("gridLayout")
        self.label_8 = QtWidgets.QLabel(self.groupBox)
        self.label_8.setObjectName("label_8")
        self.gridLayout.addWidget(self.label_8, 0, 0, 1, 1)
        self.lineEditUserEmailAddress = QtWidgets.QLineEdit(self.groupBox)
        self.lineEditUserEmailAddress.setObjectName("lineEditUserEmailAddress")
        self.gridLayout.addWidget(self.lineEditUserEmailAddress, 0, 1, 1, 1)
        self.lineEditUserName = QtWidgets.QLineEdit(self.groupBox)
        self.lineEditUserName.setObjectName("lineEditUserName")
        self.gridLayout.addWidget(self.lineEditUserName, 2, 1, 1, 1)
        self.label_2 = QtWidgets.QLabel(self.groupBox)
        self.label_2.setObjectName("label_2")
        self.gridLayout.addWidget(self.label_2, 2, 0, 1, 1)
        self.lineEditSMTPServer = QtWidgets.QLineEdit(self.groupBox)
        self.lineEditSMTPServer.setObjectName("lineEditSMTPServer")
        self.gridLayout.addWidget(self.lineEditSMTPServer, 1, 1, 1, 1)
        self.label = QtWidgets.QLabel(self.groupBox)
        self.label.setObjectName("label")
        self.gridLayout.addWidget(self.label, 1, 0, 1, 1)
        self.lineEditUserPassword = QtWidgets.QLineEdit(self.groupBox)
        self.lineEditUserPassword.setText("")
        self.lineEditUserPassword.setEchoMode(QtWidgets.QLineEdit.Password)
        self.lineEditUserPassword.setObjectName("lineEditUserPassword")
        self.gridLayout.addWidget(self.lineEditUserPassword, 3, 1, 1, 1)
        self.label_3 = QtWidgets.QLabel(self.groupBox)
        self.label_3.setObjectName("label_3")
        self.gridLayout.addWidget(self.label_3, 3, 0, 1, 1)
        self.checkBox = QtWidgets.QCheckBox(self.groupBox)
        self.checkBox.setObjectName("checkBox")
        self.gridLayout.addWidget(self.checkBox, 4, 1, 1, 1)
        self.gridLayout_2.addWidget(self.groupBox, 2, 0, 1, 3)
        self.label_7 = QtWidgets.QLabel(Dialog)
        self.label_7.setWordWrap(True)
        self.label_7.setObjectName("label_7")
        self.gridLayout_2.addWidget(self.label_7, 0, 0, 1, 3)
        self.pushButton = QtWidgets.QPushButton(Dialog)
        self.pushButton.setObjectName("pushButton")
        self.gridLayout_2.addWidget(self.pushButton, 3, 0, 1, 1)
        spacerItem = QtWidgets.QSpacerItem(20, 13, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.gridLayout_2.addItem(spacerItem, 4, 1, 1, 1)
        spacerItem1 = QtWidgets.QSpacerItem(404, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_2.addItem(spacerItem1, 3, 1, 1, 2)
        self.buttonBox = QtWidgets.QDialogButtonBox(Dialog)
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Cancel|QtWidgets.QDialogButtonBox.Ok)
        self.buttonBox.setObjectName("buttonBox")
        self.gridLayout_2.addWidget(self.buttonBox, 5, 2, 1, 1)
        spacerItem2 = QtWidgets.QSpacerItem(20, 10, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Fixed)
        self.gridLayout_2.addItem(spacerItem2, 1, 0, 1, 1)

        self.retranslateUi(Dialog)
        self.buttonBox.accepted.connect(Dialog.accept)
        self.buttonBox.rejected.connect(Dialog.reject)
        QtCore.QMetaObject.connectSlotsByName(Dialog)

    def retranslateUi(self, Dialog):
        _translate = QtCore.QCoreApplication.translate
        Dialog.setWindowTitle(_translate("Dialog", "Mail Settings"))
        self.groupBox.setTitle(_translate("Dialog", "SMTP Settings"))
        self.label_8.setText(_translate("Dialog", "Email address:"))
        self.label_2.setText(_translate("Dialog", "User name:"))
        self.label.setText(_translate("Dialog", "SMTP server:"))
        self.label_3.setText(_translate("Dialog", "Password:"))
        self.checkBox.setText(_translate("Dialog", "Save password "))
        self.label_7.setText(_translate("Dialog", "To use email functionality, please enter your email (SMTP) settings below. These are the same settings used in Outlook or any other email program."))
        self.pushButton.setText(_translate("Dialog", "Test Mail Settings"))
