# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/tabs/LandcoverTab.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_LandcoverTab(object):
    def setupUi(self, LandcoverTab):
        LandcoverTab.setObjectName("LandcoverTab")
        LandcoverTab.resize(774, 419)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(LandcoverTab.sizePolicy().hasHeightForWidth())
        LandcoverTab.setSizePolicy(sizePolicy)
        self.gridLayout_3 = QtWidgets.QGridLayout(LandcoverTab)
        self.gridLayout_3.setObjectName("gridLayout_3")
        self.groupBox_2 = QtWidgets.QGroupBox(LandcoverTab)
        self.groupBox_2.setObjectName("groupBox_2")
        self.gridLayout_4 = QtWidgets.QGridLayout(self.groupBox_2)
        self.gridLayout_4.setObjectName("gridLayout_4")
        self.label = QtWidgets.QLabel(self.groupBox_2)
        self.label.setObjectName("label")
        self.gridLayout_4.addWidget(self.label, 0, 0, 1, 1)
        self.gridLayout_3.addWidget(self.groupBox_2, 0, 0, 1, 6)
        self.labelScenarioPath = QtWidgets.QLabel(LandcoverTab)
        self.labelScenarioPath.setObjectName("labelScenarioPath")
        self.gridLayout_3.addWidget(self.labelScenarioPath, 1, 0, 1, 1)
        self.pushButton = QtWidgets.QPushButton(LandcoverTab)
        self.pushButton.setObjectName("pushButton")
        self.gridLayout_3.addWidget(self.pushButton, 1, 2, 1, 1)
        self.label_2 = QtWidgets.QLabel(LandcoverTab)
        self.label_2.setText("")
        self.label_2.setObjectName("label_2")
        self.gridLayout_3.addWidget(self.label_2, 1, 3, 1, 1)
        spacerItem = QtWidgets.QSpacerItem(197, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_3.addItem(spacerItem, 1, 4, 1, 1)
        self.scrollArea = QtWidgets.QScrollArea(LandcoverTab)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.scrollArea.sizePolicy().hasHeightForWidth())
        self.scrollArea.setSizePolicy(sizePolicy)
        self.scrollArea.setWidgetResizable(True)
        self.scrollArea.setObjectName("scrollArea")
        self.scrollAreaWidgetContents_2 = QtWidgets.QWidget()
        self.scrollAreaWidgetContents_2.setGeometry(QtCore.QRect(0, 0, 754, 243))
        self.scrollAreaWidgetContents_2.setObjectName("scrollAreaWidgetContents_2")
        self.gridLayout_6 = QtWidgets.QGridLayout(self.scrollAreaWidgetContents_2)
        self.gridLayout_6.setObjectName("gridLayout_6")
        self.groupBox = QtWidgets.QGroupBox(self.scrollAreaWidgetContents_2)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.groupBox.sizePolicy().hasHeightForWidth())
        self.groupBox.setSizePolicy(sizePolicy)
        self.groupBox.setObjectName("groupBox")
        self.gridLayout_2 = QtWidgets.QGridLayout(self.groupBox)
        self.gridLayout_2.setObjectName("gridLayout_2")
        self.gridLayout = QtWidgets.QGridLayout()
        self.gridLayout.setObjectName("gridLayout")
        self.gridLayout_2.addLayout(self.gridLayout, 0, 0, 1, 1)
        spacerItem1 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_2.addItem(spacerItem1, 0, 1, 1, 1)
        self.gridLayout_6.addWidget(self.groupBox, 0, 0, 1, 1)
        self.scrollArea.setWidget(self.scrollAreaWidgetContents_2)
        self.gridLayout_3.addWidget(self.scrollArea, 2, 0, 1, 6)
        self.horizontalLayout = QtWidgets.QHBoxLayout()
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.pushButtonNew = QtWidgets.QPushButton(LandcoverTab)
        self.pushButtonNew.setObjectName("pushButtonNew")
        self.horizontalLayout.addWidget(self.pushButtonNew)
        self.pushButtonDelete = QtWidgets.QPushButton(LandcoverTab)
        self.pushButtonDelete.setObjectName("pushButtonDelete")
        self.horizontalLayout.addWidget(self.pushButtonDelete)
        spacerItem2 = QtWidgets.QSpacerItem(308, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout.addItem(spacerItem2)
        self._pushButtonCopySingleMap = QtWidgets.QPushButton(LandcoverTab)
        self._pushButtonCopySingleMap.setObjectName("_pushButtonCopySingleMap")
        self.horizontalLayout.addWidget(self._pushButtonCopySingleMap)
        self.pushButtonReload = QtWidgets.QPushButton(LandcoverTab)
        self.pushButtonReload.setObjectName("pushButtonReload")
        self.horizontalLayout.addWidget(self.pushButtonReload)
        self.gridLayout_3.addLayout(self.horizontalLayout, 3, 0, 1, 6)
        self.line = QtWidgets.QFrame(LandcoverTab)
        self.line.setFrameShape(QtWidgets.QFrame.VLine)
        self.line.setFrameShadow(QtWidgets.QFrame.Sunken)
        self.line.setObjectName("line")
        self.gridLayout_3.addWidget(self.line, 1, 1, 1, 1)

        self.retranslateUi(LandcoverTab)
        QtCore.QMetaObject.connectSlotsByName(LandcoverTab)

    def retranslateUi(self, LandcoverTab):
        _translate = QtCore.QCoreApplication.translate
        LandcoverTab.setWindowTitle(_translate("LandcoverTab", "--- Maps ---"))
        self.groupBox_2.setTitle(_translate("LandcoverTab", "Land use change"))
        self.label.setText(_translate("LandcoverTab", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"</style></head><body style=\" font-family:\'MS Shell Dlg 2\'; font-size:8.25pt; font-weight:400; font-style:normal;\">\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:8pt;\">Determine land use sequences over several years.</span></p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:8pt;\">If the number of maps is less than the years of simulation, the map sequence will be looped.</span></p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:8pt;\">Maps can be viewed and edited clicking the buttons on the right. Please refer to the LUCIA user manual to learn more about map editing.</span></p>\n"
"<p style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; font-size:8pt;\"></p></body></html>"))
        self.labelScenarioPath.setText(_translate("LandcoverTab", "Current path:"))
        self.pushButton.setText(_translate("LandcoverTab", "Open path in explorer"))
        self.groupBox.setTitle(_translate("LandcoverTab", "Select and Show Maps"))
        self.pushButtonNew.setText(_translate("LandcoverTab", "New Map"))
        self.pushButtonDelete.setText(_translate("LandcoverTab", "Delete Map"))
        self._pushButtonCopySingleMap.setText(_translate("LandcoverTab", "Copy single map"))
        self.pushButtonReload.setText(_translate("LandcoverTab", "Reload maps"))
