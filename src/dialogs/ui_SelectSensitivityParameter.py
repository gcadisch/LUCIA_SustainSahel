# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/dialogs/SelectSensitivityParameter.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_Dialog(object):
    def setupUi(self, Dialog):
        Dialog.setObjectName("Dialog")
        Dialog.resize(583, 300)
        self.gridLayout_3 = QtWidgets.QGridLayout(Dialog)
        self.gridLayout_3.setObjectName("gridLayout_3")
        self.gridLayout_2 = QtWidgets.QGridLayout()
        self.gridLayout_2.setObjectName("gridLayout_2")
        self.groupBox = QtWidgets.QGroupBox(Dialog)
        font = QtGui.QFont()
        font.setPointSize(12)
        self.groupBox.setFont(font)
        self.groupBox.setObjectName("groupBox")
        self.gridLayout = QtWidgets.QGridLayout(self.groupBox)
        self.gridLayout.setObjectName("gridLayout")
        self.radioButton_PlantTiming = QtWidgets.QRadioButton(self.groupBox)
        font = QtGui.QFont()
        font.setPointSize(12)
        self.radioButton_PlantTiming.setFont(font)
        self.radioButton_PlantTiming.setObjectName("radioButton_PlantTiming")
        self.gridLayout.addWidget(self.radioButton_PlantTiming, 0, 0, 1, 1)
        self.radioButton_Burn = QtWidgets.QRadioButton(self.groupBox)
        font = QtGui.QFont()
        font.setPointSize(12)
        self.radioButton_Burn.setFont(font)
        self.radioButton_Burn.setObjectName("radioButton_Burn")
        self.gridLayout.addWidget(self.radioButton_Burn, 1, 0, 1, 1)
        self.radioButton_Plough = QtWidgets.QRadioButton(self.groupBox)
        font = QtGui.QFont()
        font.setPointSize(12)
        self.radioButton_Plough.setFont(font)
        self.radioButton_Plough.setObjectName("radioButton_Plough")
        self.gridLayout.addWidget(self.radioButton_Plough, 2, 0, 1, 1)
        self.radioButton_Fertilizer = QtWidgets.QRadioButton(self.groupBox)
        font = QtGui.QFont()
        font.setPointSize(12)
        self.radioButton_Fertilizer.setFont(font)
        self.radioButton_Fertilizer.setObjectName("radioButton_Fertilizer")
        self.gridLayout.addWidget(self.radioButton_Fertilizer, 3, 0, 1, 1)
        self.gridLayout_2.addWidget(self.groupBox, 0, 0, 1, 1)
        spacerItem = QtWidgets.QSpacerItem(157, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_2.addItem(spacerItem, 0, 1, 1, 1)
        spacerItem1 = QtWidgets.QSpacerItem(508, 88, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.gridLayout_2.addItem(spacerItem1, 1, 0, 1, 2)
        self.buttonBox = QtWidgets.QDialogButtonBox(Dialog)
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Cancel|QtWidgets.QDialogButtonBox.Ok)
        self.buttonBox.setObjectName("buttonBox")
        self.gridLayout_2.addWidget(self.buttonBox, 2, 1, 1, 1)
        self.gridLayout_3.addLayout(self.gridLayout_2, 0, 0, 1, 1)

        self.retranslateUi(Dialog)
        self.buttonBox.accepted.connect(Dialog.accept)
        self.buttonBox.rejected.connect(Dialog.reject)
        QtCore.QMetaObject.connectSlotsByName(Dialog)

    def retranslateUi(self, Dialog):
        _translate = QtCore.QCoreApplication.translate
        Dialog.setWindowTitle(_translate("Dialog", "Dialog for selecting the sensitive parameter"))
        self.groupBox.setTitle(_translate("Dialog", "Please select the category for your Sensitivity analysis"))
        self.radioButton_PlantTiming.setToolTip(_translate("Dialog", "Test the sensitivity of different planting dates"))
        self.radioButton_PlantTiming.setText(_translate("Dialog", "Different planting dates"))
        self.radioButton_Burn.setToolTip(_translate("Dialog", "Test the sensitivity of burned and non-burned fields"))
        self.radioButton_Burn.setText(_translate("Dialog", "Burn vs. Non Burn"))
        self.radioButton_Plough.setToolTip(_translate("Dialog", "Test the sensitivity of ploughed and non-ploughed fields"))
        self.radioButton_Plough.setText(_translate("Dialog", "Plough vs. Non-Plough"))
        self.radioButton_Fertilizer.setToolTip(_translate("Dialog", "Test the sensitivity of different fertilizer rates"))
        self.radioButton_Fertilizer.setText(_translate("Dialog", "Different fertilizer levels"))
