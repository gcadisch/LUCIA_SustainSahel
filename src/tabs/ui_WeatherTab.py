# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/tabs/WeatherTab.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_WeatherTab(object):
    def setupUi(self, WeatherTab):
        WeatherTab.setObjectName("WeatherTab")
        WeatherTab.resize(706, 664)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(WeatherTab.sizePolicy().hasHeightForWidth())
        WeatherTab.setSizePolicy(sizePolicy)
        self.gridLayout_2 = QtWidgets.QGridLayout(WeatherTab)
        self.gridLayout_2.setObjectName("gridLayout_2")
        self.groupBox = QtWidgets.QGroupBox(WeatherTab)
        self.groupBox.setObjectName("groupBox")
        self.gridLayout_3 = QtWidgets.QGridLayout(self.groupBox)
        self.gridLayout_3.setObjectName("gridLayout_3")
        self.labelDescribe = QtWidgets.QLabel(self.groupBox)
        self.labelDescribe.setObjectName("labelDescribe")
        self.gridLayout_3.addWidget(self.labelDescribe, 0, 0, 1, 1)
        self.gridLayout_2.addWidget(self.groupBox, 0, 4, 2, 1)
        self.splitter = QtWidgets.QSplitter(WeatherTab)
        self.splitter.setOrientation(QtCore.Qt.Horizontal)
        self.splitter.setObjectName("splitter")
        self.horizontalLayoutWidget = QtWidgets.QWidget(self.splitter)
        self.horizontalLayoutWidget.setObjectName("horizontalLayoutWidget")
        self.horizontalLayout = QtWidgets.QHBoxLayout(self.horizontalLayoutWidget)
        self.horizontalLayout.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.mdiArea = QtWidgets.QMdiArea(self.splitter)
        self.mdiArea.setObjectName("mdiArea")
        self.gridLayout_2.addWidget(self.splitter, 4, 0, 1, 6)
        self.gridLayout = QtWidgets.QGridLayout()
        self.gridLayout.setObjectName("gridLayout")
        spacerItem = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.gridLayout.addItem(spacerItem, 4, 1, 1, 1)
        self.label_2 = QtWidgets.QLabel(WeatherTab)
        self.label_2.setObjectName("label_2")
        self.gridLayout.addWidget(self.label_2, 1, 0, 1, 1)
        self.label_4 = QtWidgets.QLabel(WeatherTab)
        self.label_4.setObjectName("label_4")
        self.gridLayout.addWidget(self.label_4, 1, 2, 1, 1)
        self.spinBoxErosion = QtWidgets.QSpinBox(WeatherTab)
        self.spinBoxErosion.setObjectName("spinBoxErosion")
        self.gridLayout.addWidget(self.spinBoxErosion, 2, 1, 1, 1)
        self.label_5 = QtWidgets.QLabel(WeatherTab)
        self.label_5.setObjectName("label_5")
        self.gridLayout.addWidget(self.label_5, 2, 0, 1, 1)
        self.label_3 = QtWidgets.QLabel(WeatherTab)
        self.label_3.setText("")
        self.label_3.setObjectName("label_3")
        self.gridLayout.addWidget(self.label_3, 0, 2, 1, 1)
        self.spinBoxSeaLevel = QtWidgets.QSpinBox(WeatherTab)
        self.spinBoxSeaLevel.setObjectName("spinBoxSeaLevel")
        self.gridLayout.addWidget(self.spinBoxSeaLevel, 1, 1, 1, 1)
        self.spinBoxDays = QtWidgets.QSpinBox(WeatherTab)
        self.spinBoxDays.setMaximum(365000)
        self.spinBoxDays.setObjectName("spinBoxDays")
        self.gridLayout.addWidget(self.spinBoxDays, 0, 1, 1, 1)
        self.label_6 = QtWidgets.QLabel(WeatherTab)
        self.label_6.setObjectName("label_6")
        self.gridLayout.addWidget(self.label_6, 2, 2, 1, 1)
        self.label = QtWidgets.QLabel(WeatherTab)
        self.label.setObjectName("label")
        self.gridLayout.addWidget(self.label, 0, 0, 1, 1)
        self.gridLayout_2.addLayout(self.gridLayout, 0, 0, 3, 4)
        spacerItem1 = QtWidgets.QSpacerItem(345, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_2.addItem(spacerItem1, 0, 5, 1, 1)
        self.pushButtonAdd = QtWidgets.QPushButton(WeatherTab)
        self.pushButtonAdd.setObjectName("pushButtonAdd")
        self.gridLayout_2.addWidget(self.pushButtonAdd, 3, 0, 1, 1)
        self.pushButtonRemove = QtWidgets.QPushButton(WeatherTab)
        self.pushButtonRemove.setObjectName("pushButtonRemove")
        self.gridLayout_2.addWidget(self.pushButtonRemove, 3, 1, 1, 1)
        spacerItem2 = QtWidgets.QSpacerItem(345, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_2.addItem(spacerItem2, 2, 5, 1, 1)
        spacerItem3 = QtWidgets.QSpacerItem(345, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_2.addItem(spacerItem3, 1, 5, 1, 1)
        spacerItem4 = QtWidgets.QSpacerItem(345, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_2.addItem(spacerItem4, 3, 5, 1, 1)
        self.pushButtonLoad = QtWidgets.QPushButton(WeatherTab)
        self.pushButtonLoad.setObjectName("pushButtonLoad")
        self.gridLayout_2.addWidget(self.pushButtonLoad, 3, 3, 1, 1)
        self.checkBox = QtWidgets.QCheckBox(WeatherTab)
        self.checkBox.setLayoutDirection(QtCore.Qt.RightToLeft)
        self.checkBox.setObjectName("checkBox")
        self.gridLayout_2.addWidget(self.checkBox, 3, 2, 1, 1)

        self.retranslateUi(WeatherTab)
        QtCore.QMetaObject.connectSlotsByName(WeatherTab)

    def retranslateUi(self, WeatherTab):
        _translate = QtCore.QCoreApplication.translate
        WeatherTab.setWindowTitle(_translate("WeatherTab", "LUCIA ---***--- Weather"))
        self.groupBox.setTitle(_translate("WeatherTab", "Weather"))
        self.labelDescribe.setText(_translate("WeatherTab", "TextLabel"))
        self.label_2.setText(_translate("WeatherTab", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"</style></head><body style=\" font-family:\'MS Shell Dlg 2\'; font-size:8.25pt; font-weight:400; font-style:normal;\">\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:8pt;\">Elevation: </span></p></body></html>"))
        self.label_4.setText(_translate("WeatherTab", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"</style></head><body style=\" font-family:\'MS Shell Dlg 2\'; font-size:8.25pt; font-weight:400; font-style:normal;\">\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:8pt;\">[m asl]</span></p></body></html>"))
        self.label_5.setText(_translate("WeatherTab", "Erosion level"))
        self.label_6.setText(_translate("WeatherTab", "[mm]"))
        self.label.setText(_translate("WeatherTab", "No. of entries"))
        self.pushButtonAdd.setText(_translate("WeatherTab", "Add Station"))
        self.pushButtonRemove.setText(_translate("WeatherTab", "Delete Station"))
        self.pushButtonLoad.setText(_translate("WeatherTab", "Load weather data"))
        self.checkBox.setText(_translate("WeatherTab", "Soil temp. Auto"))
