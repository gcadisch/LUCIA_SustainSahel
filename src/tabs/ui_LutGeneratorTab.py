# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/tabs/LutGeneratorTab.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_LutGeneratorTab(object):
    def setupUi(self, LutGeneratorTab):
        LutGeneratorTab.setObjectName("LutGeneratorTab")
        LutGeneratorTab.resize(756, 470)
        self.gridLayout_2 = QtWidgets.QGridLayout(LutGeneratorTab)
        self.gridLayout_2.setObjectName("gridLayout_2")
        self.gridLayout = QtWidgets.QGridLayout()
        self.gridLayout.setObjectName("gridLayout")
        self.gridLayout_2.addLayout(self.gridLayout, 1, 0, 1, 1)
        spacerItem = QtWidgets.QSpacerItem(363, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_2.addItem(spacerItem, 1, 1, 1, 1)
        spacerItem1 = QtWidgets.QSpacerItem(20, 314, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.gridLayout_2.addItem(spacerItem1, 2, 0, 1, 1)
        self.groupBox = QtWidgets.QGroupBox(LutGeneratorTab)
        self.groupBox.setObjectName("groupBox")
        self.verticalLayout = QtWidgets.QVBoxLayout(self.groupBox)
        self.verticalLayout.setObjectName("verticalLayout")
        self.label = QtWidgets.QLabel(self.groupBox)
        self.label.setObjectName("label")
        self.verticalLayout.addWidget(self.label)
        self.gridLayout_2.addWidget(self.groupBox, 0, 0, 1, 2)

        self.retranslateUi(LutGeneratorTab)
        QtCore.QMetaObject.connectSlotsByName(LutGeneratorTab)

    def retranslateUi(self, LutGeneratorTab):
        _translate = QtCore.QCoreApplication.translate
        LutGeneratorTab.setWindowTitle(_translate("LutGeneratorTab", "Form"))
        self.groupBox.setTitle(_translate("LutGeneratorTab", "text"))
        self.label.setText(_translate("LutGeneratorTab", "auch text"))
