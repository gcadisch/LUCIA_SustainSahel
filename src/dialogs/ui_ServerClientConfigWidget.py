# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/dialogs/ServerClientConfigWidget.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_Form(object):
    def setupUi(self, Form):
        Form.setObjectName("Form")
        Form.resize(607, 118)
        self.horizontalLayout = QtWidgets.QHBoxLayout(Form)
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.groupBoxServer = QtWidgets.QGroupBox(Form)
        self.groupBoxServer.setObjectName("groupBoxServer")
        self.gridLayout_2 = QtWidgets.QGridLayout(self.groupBoxServer)
        self.gridLayout_2.setObjectName("gridLayout_2")
        self.labelServer = QtWidgets.QLabel(self.groupBoxServer)
        self.labelServer.setObjectName("labelServer")
        self.gridLayout_2.addWidget(self.labelServer, 0, 0, 1, 1)
        self.labelServerPort = QtWidgets.QLabel(self.groupBoxServer)
        self.labelServerPort.setObjectName("labelServerPort")
        self.gridLayout_2.addWidget(self.labelServerPort, 0, 1, 1, 1)
        self.lineEdit = QtWidgets.QLineEdit(self.groupBoxServer)
        self.lineEdit.setObjectName("lineEdit")
        self.gridLayout_2.addWidget(self.lineEdit, 1, 0, 1, 1)
        self.spinBoxServerPort = QtWidgets.QSpinBox(self.groupBoxServer)
        self.spinBoxServerPort.setMinimum(1024)
        self.spinBoxServerPort.setMaximum(65535)
        self.spinBoxServerPort.setProperty("value", 7777)
        self.spinBoxServerPort.setObjectName("spinBoxServerPort")
        self.gridLayout_2.addWidget(self.spinBoxServerPort, 1, 1, 1, 1)
        self.lineEdit.raise_()
        self.labelServer.raise_()
        self.spinBoxServerPort.raise_()
        self.labelServerPort.raise_()
        self.horizontalLayout.addWidget(self.groupBoxServer)
        self.groupBoxClient = QtWidgets.QGroupBox(Form)
        self.groupBoxClient.setObjectName("groupBoxClient")
        self.gridLayout = QtWidgets.QGridLayout(self.groupBoxClient)
        self.gridLayout.setObjectName("gridLayout")
        self.labelClientPort = QtWidgets.QLabel(self.groupBoxClient)
        self.labelClientPort.setObjectName("labelClientPort")
        self.gridLayout.addWidget(self.labelClientPort, 0, 0, 1, 1)
        self.spinBoxClientPort = QtWidgets.QSpinBox(self.groupBoxClient)
        self.spinBoxClientPort.setMinimum(1024)
        self.spinBoxClientPort.setMaximum(65535)
        self.spinBoxClientPort.setProperty("value", 7777)
        self.spinBoxClientPort.setObjectName("spinBoxClientPort")
        self.gridLayout.addWidget(self.spinBoxClientPort, 1, 0, 1, 1)
        self.horizontalLayout.addWidget(self.groupBoxClient)

        self.retranslateUi(Form)
        QtCore.QMetaObject.connectSlotsByName(Form)

    def retranslateUi(self, Form):
        _translate = QtCore.QCoreApplication.translate
        Form.setWindowTitle(_translate("Form", "Form"))
        self.groupBoxServer.setTitle(_translate("Form", "The Server you want to connect to: "))
        self.labelServer.setText(_translate("Form", "Hostname or IP"))
        self.labelServerPort.setText(_translate("Form", "Port"))
        self.spinBoxServerPort.setToolTip(_translate("Form", "You can select the official dynamic port range: \n"
"https://en.wikipedia.org/wiki/List_of_TCP_and_UDP_port_numbers"))
        self.groupBoxClient.setTitle(_translate("Form", "Clients connect to this port "))
        self.labelClientPort.setText(_translate("Form", "Port"))
        self.spinBoxClientPort.setToolTip(_translate("Form", "You can select the official dynamic port range: \n"
"https://en.wikipedia.org/wiki/List_of_TCP_and_UDP_port_numbers"))
