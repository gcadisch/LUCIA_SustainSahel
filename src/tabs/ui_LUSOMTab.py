# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/tabs/LUSOMTab.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_LU_SOMinitTab(object):
    def setupUi(self, LU_SOMinitTab):
        LU_SOMinitTab.setObjectName("LU_SOMinitTab")
        LU_SOMinitTab.resize(1531, 195)
        self.gridLayout_2 = QtWidgets.QGridLayout(LU_SOMinitTab)
        self.gridLayout_2.setObjectName("gridLayout_2")
        self.verticalLayout = QtWidgets.QVBoxLayout()
        self.verticalLayout.setObjectName("verticalLayout")
        self.groupBox = QtWidgets.QGroupBox(LU_SOMinitTab)
        self.groupBox.setObjectName("groupBox")
        self.gridLayout = QtWidgets.QGridLayout(self.groupBox)
        self.gridLayout.setObjectName("gridLayout")
        self.label = QtWidgets.QLabel(self.groupBox)
        self.label.setObjectName("label")
        self.gridLayout.addWidget(self.label, 0, 0, 1, 1)
        self.verticalLayout.addWidget(self.groupBox)
        self.tableView = QtWidgets.QTableView(LU_SOMinitTab)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.tableView.sizePolicy().hasHeightForWidth())
        self.tableView.setSizePolicy(sizePolicy)
        self.tableView.setObjectName("tableView")
        self.verticalLayout.addWidget(self.tableView)
        self.gridLayout_2.addLayout(self.verticalLayout, 0, 0, 1, 1)

        self.retranslateUi(LU_SOMinitTab)
        QtCore.QMetaObject.connectSlotsByName(LU_SOMinitTab)

    def retranslateUi(self, LU_SOMinitTab):
        _translate = QtCore.QCoreApplication.translate
        LU_SOMinitTab.setWindowTitle(_translate("LU_SOMinitTab", "Litter Quality"))
        self.groupBox.setTitle(_translate("LU_SOMinitTab", "LU dependent SOM parameters"))
        self.label.setText(_translate("LU_SOMinitTab", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"</style></head><body style=\" font-family:\'MS Shell Dlg 2\'; font-size:8.25pt; font-weight:400; font-style:normal;\">\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:8pt;\">Soil organic matter (SOM) characteristics determined or modified by land use history include proportions of active, slow and passive SOM fractions (which differ in turnover times). The land use-specific modifier for soil carbon and nitrogen as parameterised</span></p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:8pt;\">in the soil tab (e.g. an Acrisol under forest is expected to contain higher C and N concentrations than an Acrisol under annual crops) is not yet active.</span></p></body></html>"))
