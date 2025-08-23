# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/tabs/LutGenBase.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_LutGenBase(object):
    def setupUi(self, LutGenBase):
        LutGenBase.setObjectName("LutGenBase")
        LutGenBase.resize(603, 426)
        self.gridLayout = QtWidgets.QGridLayout(LutGenBase)
        self.gridLayout.setObjectName("gridLayout")
        self.groupBox = QtWidgets.QGroupBox(LutGenBase)
        self.groupBox.setObjectName("groupBox")
        self.verticalLayout = QtWidgets.QVBoxLayout(self.groupBox)
        self.verticalLayout.setObjectName("verticalLayout")
        self.label = QtWidgets.QLabel(self.groupBox)
        self.label.setObjectName("label")
        self.verticalLayout.addWidget(self.label)
        self.gridLayout.addWidget(self.groupBox, 0, 0, 1, 5)
        self.labelHouseHold = QtWidgets.QLabel(LutGenBase)
        self.labelHouseHold.setObjectName("labelHouseHold")
        self.gridLayout.addWidget(self.labelHouseHold, 1, 0, 1, 1)
        self.spinBoxHouseHold = QtWidgets.QSpinBox(LutGenBase)
        self.spinBoxHouseHold.setObjectName("spinBoxHouseHold")
        self.gridLayout.addWidget(self.spinBoxHouseHold, 1, 1, 1, 1)
        self.tableWidget = QtWidgets.QTableWidget(LutGenBase)
        self.tableWidget.setAlternatingRowColors(True)
        self.tableWidget.setGridStyle(QtCore.Qt.SolidLine)
        self.tableWidget.setObjectName("tableWidget")
        self.tableWidget.setColumnCount(0)
        self.tableWidget.setRowCount(0)
        self.tableWidget.horizontalHeader().setCascadingSectionResizes(False)
        self.gridLayout.addWidget(self.tableWidget, 2, 0, 1, 5)
        self.pushButtonClipboard = QtWidgets.QPushButton(LutGenBase)
        self.pushButtonClipboard.setObjectName("pushButtonClipboard")
        self.gridLayout.addWidget(self.pushButtonClipboard, 3, 0, 1, 3)
        self.pushButtonLoadLUT = QtWidgets.QPushButton(LutGenBase)
        self.pushButtonLoadLUT.setObjectName("pushButtonLoadLUT")
        self.gridLayout.addWidget(self.pushButtonLoadLUT, 3, 3, 1, 1)
        self.pushButtonUndo = QtWidgets.QPushButton(LutGenBase)
        self.pushButtonUndo.setObjectName("pushButtonUndo")
        self.gridLayout.addWidget(self.pushButtonUndo, 3, 4, 1, 1)
        spacerItem = QtWidgets.QSpacerItem(378, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout.addItem(spacerItem, 1, 3, 1, 2)

        self.retranslateUi(LutGenBase)
        QtCore.QMetaObject.connectSlotsByName(LutGenBase)

    def retranslateUi(self, LutGenBase):
        _translate = QtCore.QCoreApplication.translate
        LutGenBase.setWindowTitle(_translate("LutGenBase", "Form"))
        self.groupBox.setTitle(_translate("LutGenBase", "GroupBox"))
        self.label.setText(_translate("LutGenBase", "TextLabel"))
        self.labelHouseHold.setText(_translate("LutGenBase", "Number of households:"))
        self.tableWidget.setSortingEnabled(False)
        self.pushButtonClipboard.setText(_translate("LutGenBase", "Insert Clipboard "))
        self.pushButtonLoadLUT.setText(_translate("LutGenBase", "Load from file"))
        self.pushButtonUndo.setText(_translate("LutGenBase", "Undo"))
