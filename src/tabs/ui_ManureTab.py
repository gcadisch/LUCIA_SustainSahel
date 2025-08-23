# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/tabs/ManureTab.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_ManureTab(object):
    def setupUi(self, ManureTab):
        ManureTab.setObjectName("ManureTab")
        ManureTab.resize(790, 635)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(ManureTab.sizePolicy().hasHeightForWidth())
        ManureTab.setSizePolicy(sizePolicy)
        self.gridLayout_2 = QtWidgets.QGridLayout(ManureTab)
        self.gridLayout_2.setObjectName("gridLayout_2")
        self.splitter_3 = QtWidgets.QSplitter(ManureTab)
        self.splitter_3.setOrientation(QtCore.Qt.Vertical)
        self.splitter_3.setObjectName("splitter_3")
        self.groupBox = QtWidgets.QGroupBox(self.splitter_3)
        self.groupBox.setObjectName("groupBox")
        self.horizontalLayout = QtWidgets.QHBoxLayout(self.groupBox)
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.label = QtWidgets.QLabel(self.groupBox)
        self.label.setObjectName("label")
        self.horizontalLayout.addWidget(self.label)
        self.splitter_2 = QtWidgets.QSplitter(self.splitter_3)
        self.splitter_2.setOrientation(QtCore.Qt.Horizontal)
        self.splitter_2.setObjectName("splitter_2")
        self.layoutWidget = QtWidgets.QWidget(self.splitter_2)
        self.layoutWidget.setObjectName("layoutWidget")
        self.gridLayout = QtWidgets.QGridLayout(self.layoutWidget)
        self.gridLayout.setContentsMargins(0, 0, 0, 0)
        self.gridLayout.setObjectName("gridLayout")
        self.label_3 = QtWidgets.QLabel(self.layoutWidget)
        self.label_3.setObjectName("label_3")
        self.gridLayout.addWidget(self.label_3, 1, 2, 1, 1)
        self.tableWidgetManu = QtWidgets.QTableWidget(self.layoutWidget)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.tableWidgetManu.sizePolicy().hasHeightForWidth())
        self.tableWidgetManu.setSizePolicy(sizePolicy)
        self.tableWidgetManu.setObjectName("tableWidgetManu")
        self.tableWidgetManu.setColumnCount(0)
        self.tableWidgetManu.setRowCount(0)
        self.gridLayout.addWidget(self.tableWidgetManu, 0, 0, 1, 4)
        spacerItem = QtWidgets.QSpacerItem(18, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout.addItem(spacerItem, 1, 3, 1, 1)
        self.pushButtonAddManu = QtWidgets.QPushButton(self.layoutWidget)
        self.pushButtonAddManu.setObjectName("pushButtonAddManu")
        self.gridLayout.addWidget(self.pushButtonAddManu, 1, 0, 1, 1)
        self.pushButtonDelManu = QtWidgets.QPushButton(self.layoutWidget)
        self.pushButtonDelManu.setObjectName("pushButtonDelManu")
        self.gridLayout.addWidget(self.pushButtonDelManu, 1, 1, 1, 1)
        self.pushButtonImport = QtWidgets.QPushButton(self.layoutWidget)
        self.pushButtonImport.setObjectName("pushButtonImport")
        self.gridLayout.addWidget(self.pushButtonImport, 2, 0, 1, 1)
        self.pushButtonExport = QtWidgets.QPushButton(self.layoutWidget)
        self.pushButtonExport.setObjectName("pushButtonExport")
        self.gridLayout.addWidget(self.pushButtonExport, 2, 1, 1, 1)
        self.splitter = QtWidgets.QSplitter(self.splitter_2)
        self.splitter.setOrientation(QtCore.Qt.Vertical)
        self.splitter.setObjectName("splitter")
        self.tableViewManu = QtWidgets.QTableView(self.splitter)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.tableViewManu.sizePolicy().hasHeightForWidth())
        self.tableViewManu.setSizePolicy(sizePolicy)
        self.tableViewManu.setObjectName("tableViewManu")
        self.gridLayout_2.addWidget(self.splitter_3, 0, 0, 1, 1)

        self.retranslateUi(ManureTab)
        QtCore.QMetaObject.connectSlotsByName(ManureTab)
        ManureTab.setTabOrder(self.tableWidgetManu, self.pushButtonAddManu)
        ManureTab.setTabOrder(self.pushButtonAddManu, self.pushButtonDelManu)
        ManureTab.setTabOrder(self.pushButtonDelManu, self.tableViewManu)

    def retranslateUi(self, ManureTab):
        _translate = QtCore.QCoreApplication.translate
        ManureTab.setWindowTitle(_translate("ManureTab", "Form"))
        self.groupBox.setTitle(_translate("ManureTab", "Manure application"))
        self.label.setText(_translate("ManureTab", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"</style></head><body style=\" font-family:\'MS Shell Dlg 2\'; font-size:8.25pt; font-weight:400; font-style:normal;\">\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:11pt; color:#00aa00;\">Only land uses ticked in the management tab are shown here.</span></p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:11pt; color:#00aa00;\">On the left tab side, please specify name,C, N, P,  K, Lignin and PP contents of the manure(s) available.</span></p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:11pt; color:#00aa00;\">On the right tab side, up to 3 dates of application, the respective manure type and amounts are entered.</span></p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:11pt; color:#00aa00;\">Elemental contents are calculated automatically.</span></p></body></html>"))
        self.label_3.setText(_translate("ManureTab", "Add manure type"))
        self.pushButtonAddManu.setText(_translate("ManureTab", "+"))
        self.pushButtonDelManu.setText(_translate("ManureTab", "-"))
        self.pushButtonImport.setText(_translate("ManureTab", "Import"))
        self.pushButtonExport.setText(_translate("ManureTab", "Export"))
