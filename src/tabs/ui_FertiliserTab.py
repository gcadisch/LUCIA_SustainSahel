# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/tabs/FertiliserTab.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_FertiliserTab(object):
    def setupUi(self, FertiliserTab):
        FertiliserTab.setObjectName("FertiliserTab")
        FertiliserTab.resize(726, 635)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(FertiliserTab.sizePolicy().hasHeightForWidth())
        FertiliserTab.setSizePolicy(sizePolicy)
        self.gridLayout_2 = QtWidgets.QGridLayout(FertiliserTab)
        self.gridLayout_2.setObjectName("gridLayout_2")
        self.splitter_3 = QtWidgets.QSplitter(FertiliserTab)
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
        spacerItem = QtWidgets.QSpacerItem(13, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout.addItem(spacerItem, 1, 3, 1, 1)
        self.label_2 = QtWidgets.QLabel(self.layoutWidget)
        self.label_2.setObjectName("label_2")
        self.gridLayout.addWidget(self.label_2, 1, 2, 1, 1)
        self.pushButtonDelFertil = QtWidgets.QPushButton(self.layoutWidget)
        self.pushButtonDelFertil.setObjectName("pushButtonDelFertil")
        self.gridLayout.addWidget(self.pushButtonDelFertil, 1, 1, 1, 1)
        self.pushButtonAddFertil = QtWidgets.QPushButton(self.layoutWidget)
        self.pushButtonAddFertil.setObjectName("pushButtonAddFertil")
        self.gridLayout.addWidget(self.pushButtonAddFertil, 1, 0, 1, 1)
        self.tableWidgetFertil = QtWidgets.QTableWidget(self.layoutWidget)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.tableWidgetFertil.sizePolicy().hasHeightForWidth())
        self.tableWidgetFertil.setSizePolicy(sizePolicy)
        self.tableWidgetFertil.setObjectName("tableWidgetFertil")
        self.tableWidgetFertil.setColumnCount(0)
        self.tableWidgetFertil.setRowCount(0)
        self.gridLayout.addWidget(self.tableWidgetFertil, 0, 0, 1, 4)
        self.pushButtonImport = QtWidgets.QPushButton(self.layoutWidget)
        self.pushButtonImport.setObjectName("pushButtonImport")
        self.gridLayout.addWidget(self.pushButtonImport, 2, 0, 1, 1)
        self.pushButtonExport = QtWidgets.QPushButton(self.layoutWidget)
        self.pushButtonExport.setObjectName("pushButtonExport")
        self.gridLayout.addWidget(self.pushButtonExport, 2, 1, 1, 1)
        self.splitter = QtWidgets.QSplitter(self.splitter_2)
        self.splitter.setOrientation(QtCore.Qt.Vertical)
        self.splitter.setObjectName("splitter")
        self.tableViewFertiliser = QtWidgets.QTableView(self.splitter)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.tableViewFertiliser.sizePolicy().hasHeightForWidth())
        self.tableViewFertiliser.setSizePolicy(sizePolicy)
        self.tableViewFertiliser.setObjectName("tableViewFertiliser")
        self.gridLayout_2.addWidget(self.splitter_3, 0, 0, 1, 1)

        self.retranslateUi(FertiliserTab)
        QtCore.QMetaObject.connectSlotsByName(FertiliserTab)
        FertiliserTab.setTabOrder(self.tableWidgetFertil, self.pushButtonAddFertil)
        FertiliserTab.setTabOrder(self.pushButtonAddFertil, self.pushButtonDelFertil)
        FertiliserTab.setTabOrder(self.pushButtonDelFertil, self.tableViewFertiliser)

    def retranslateUi(self, FertiliserTab):
        _translate = QtCore.QCoreApplication.translate
        FertiliserTab.setWindowTitle(_translate("FertiliserTab", "Form"))
        self.groupBox.setTitle(_translate("FertiliserTab", "Fertiliser application"))
        self.label.setText(_translate("FertiliserTab", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"</style></head><body style=\" font-family:\'MS Shell Dlg 2\'; font-size:8.25pt; font-weight:400; font-style:normal;\">\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:11pt; color:#00aa00;\">Only land uses ticked in the management tab are shown here.</span></p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:11pt; color:#00aa00;\">On the left tab side, please specify name, N, P and K contents of the fertiliser(s) available.</span></p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:11pt; color:#00aa00;\">On the right tab side, up to 3 dates of application, the respective fertiliser type and amounts are entered.</span></p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:11pt; color:#00aa00;\">Elemental contents are calculated automatically.</span></p>\n"
"<p style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; font-size:11pt; color:#00aa00;\"></p></body></html>"))
        self.label_2.setText(_translate("FertiliserTab", "Add fertiliser type"))
        self.pushButtonDelFertil.setText(_translate("FertiliserTab", "-"))
        self.pushButtonAddFertil.setText(_translate("FertiliserTab", "+"))
        self.pushButtonImport.setText(_translate("FertiliserTab", "Import"))
        self.pushButtonExport.setText(_translate("FertiliserTab", "Export"))
