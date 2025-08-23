# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/tabs/AssimilatesTab.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_AssimilatesTab(object):
    def setupUi(self, AssimilatesTab):
        AssimilatesTab.setObjectName("AssimilatesTab")
        AssimilatesTab.resize(370, 175)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(AssimilatesTab.sizePolicy().hasHeightForWidth())
        AssimilatesTab.setSizePolicy(sizePolicy)
        self.gridLayout_3 = QtWidgets.QGridLayout(AssimilatesTab)
        self.gridLayout_3.setObjectName("gridLayout_3")
        self.gridLayout = QtWidgets.QGridLayout()
        self.gridLayout.setObjectName("gridLayout")
        self.tableViewAssimilates = QtWidgets.QTableView(AssimilatesTab)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.tableViewAssimilates.sizePolicy().hasHeightForWidth())
        self.tableViewAssimilates.setSizePolicy(sizePolicy)
        self.tableViewAssimilates.setObjectName("tableViewAssimilates")
        self.gridLayout.addWidget(self.tableViewAssimilates, 1, 0, 1, 2)
        self.groupBox = QtWidgets.QGroupBox(AssimilatesTab)
        self.groupBox.setObjectName("groupBox")
        self.gridLayout_2 = QtWidgets.QGridLayout(self.groupBox)
        self.gridLayout_2.setObjectName("gridLayout_2")
        self.label = QtWidgets.QLabel(self.groupBox)
        self.label.setObjectName("label")
        self.gridLayout_2.addWidget(self.label, 0, 0, 1, 1)
        self.gridLayout.addWidget(self.groupBox, 0, 0, 1, 2)
        self.gridLayout_3.addLayout(self.gridLayout, 0, 0, 1, 1)

        self.retranslateUi(AssimilatesTab)
        QtCore.QMetaObject.connectSlotsByName(AssimilatesTab)

    def retranslateUi(self, AssimilatesTab):
        _translate = QtCore.QCoreApplication.translate
        AssimilatesTab.setWindowTitle(_translate("AssimilatesTab", "Form"))
        self.groupBox.setTitle(_translate("AssimilatesTab", "GroupBox"))
        self.label.setText(_translate("AssimilatesTab", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"</style></head><body style=\" font-family:\'MS Shell Dlg 2\'; font-size:8.25pt; font-weight:400; font-style:normal;\">\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:8pt;\">AssimilatesTab.ui</span></p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:8pt;\">im Verzeichnis src/tabs/</span></p>\n"
"<p style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; font-size:8pt;\"></p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:8pt;\">asdasd</span></p></body></html>"))
