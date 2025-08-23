# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/tabs/NPKTab.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_NPKTab(object):
    def setupUi(self, NPKTab):
        NPKTab.setObjectName("NPKTab")
        NPKTab.resize(657, 164)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(NPKTab.sizePolicy().hasHeightForWidth())
        NPKTab.setSizePolicy(sizePolicy)
        self.gridLayout_2 = QtWidgets.QGridLayout(NPKTab)
        self.gridLayout_2.setObjectName("gridLayout_2")
        self.verticalLayout = QtWidgets.QVBoxLayout()
        self.verticalLayout.setObjectName("verticalLayout")
        self.groupBox = QtWidgets.QGroupBox(NPKTab)
        self.groupBox.setObjectName("groupBox")
        self.gridLayout = QtWidgets.QGridLayout(self.groupBox)
        self.gridLayout.setObjectName("gridLayout")
        self.label = QtWidgets.QLabel(self.groupBox)
        self.label.setObjectName("label")
        self.gridLayout.addWidget(self.label, 0, 0, 1, 1)
        self.verticalLayout.addWidget(self.groupBox)
        self.tableViewNPK = QtWidgets.QTableView(NPKTab)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.tableViewNPK.sizePolicy().hasHeightForWidth())
        self.tableViewNPK.setSizePolicy(sizePolicy)
        self.tableViewNPK.setObjectName("tableViewNPK")
        self.verticalLayout.addWidget(self.tableViewNPK)
        self.gridLayout_2.addLayout(self.verticalLayout, 0, 0, 1, 1)

        self.retranslateUi(NPKTab)
        QtCore.QMetaObject.connectSlotsByName(NPKTab)

    def retranslateUi(self, NPKTab):
        _translate = QtCore.QCoreApplication.translate
        NPKTab.setWindowTitle(_translate("NPKTab", "Form"))
        self.groupBox.setTitle(_translate("NPKTab", "NPK concentrations in plants"))
        self.label.setText(_translate("NPKTab", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"</style></head><body style=\" font-family:\'MS Shell Dlg 2\'; font-size:8pt; font-weight:400; font-style:normal;\">\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\">Please give concentrations of N, P and K in fine roots (coarse roots=stem), leaves, stems and harvestables that are needed for optimal growth (demand).</p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\">As these depend on development stages, values are interpolated from two cardinal points, as in the assimilates tab.</p></body></html>"))
