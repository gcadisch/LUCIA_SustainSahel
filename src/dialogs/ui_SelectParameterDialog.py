# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/dialogs/SelectParameterDialog.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_SelectParameterDialog(object):
    def setupUi(self, SelectParameterDialog):
        SelectParameterDialog.setObjectName("SelectParameterDialog")
        SelectParameterDialog.setWindowModality(QtCore.Qt.NonModal)
        SelectParameterDialog.resize(431, 436)
        SelectParameterDialog.setModal(True)
        self.gridLayout = QtWidgets.QGridLayout(SelectParameterDialog)
        self.gridLayout.setObjectName("gridLayout")
        self.formLayout = QtWidgets.QFormLayout()
        self.formLayout.setFieldGrowthPolicy(QtWidgets.QFormLayout.AllNonFixedFieldsGrow)
        self.formLayout.setObjectName("formLayout")
        self.label_2 = QtWidgets.QLabel(SelectParameterDialog)
        self.label_2.setObjectName("label_2")
        self.formLayout.setWidget(0, QtWidgets.QFormLayout.SpanningRole, self.label_2)
        self.checkBoxHydro = QtWidgets.QCheckBox(SelectParameterDialog)
        self.checkBoxHydro.setObjectName("checkBoxHydro")
        self.formLayout.setWidget(1, QtWidgets.QFormLayout.LabelRole, self.checkBoxHydro)
        self.checkBoxPlant = QtWidgets.QCheckBox(SelectParameterDialog)
        self.checkBoxPlant.setObjectName("checkBoxPlant")
        self.formLayout.setWidget(1, QtWidgets.QFormLayout.FieldRole, self.checkBoxPlant)
        self.checkBoxSoil = QtWidgets.QCheckBox(SelectParameterDialog)
        self.checkBoxSoil.setObjectName("checkBoxSoil")
        self.formLayout.setWidget(2, QtWidgets.QFormLayout.LabelRole, self.checkBoxSoil)
        self.checkBoxSom = QtWidgets.QCheckBox(SelectParameterDialog)
        self.checkBoxSom.setObjectName("checkBoxSom")
        self.formLayout.setWidget(2, QtWidgets.QFormLayout.FieldRole, self.checkBoxSom)
        self.checkBoxChoice = QtWidgets.QCheckBox(SelectParameterDialog)
        self.checkBoxChoice.setObjectName("checkBoxChoice")
        self.formLayout.setWidget(3, QtWidgets.QFormLayout.LabelRole, self.checkBoxChoice)
        self.gridLayout.addLayout(self.formLayout, 0, 0, 1, 1)
        self.verticalLayout = QtWidgets.QVBoxLayout()
        self.verticalLayout.setObjectName("verticalLayout")
        self.label = QtWidgets.QLabel(SelectParameterDialog)
        self.label.setObjectName("label")
        self.verticalLayout.addWidget(self.label)
        self.lineEditText = QtWidgets.QLineEdit(SelectParameterDialog)
        self.lineEditText.setObjectName("lineEditText")
        self.verticalLayout.addWidget(self.lineEditText)
        self.gridLayout.addLayout(self.verticalLayout, 1, 0, 1, 1)
        self.horizontalLayout = QtWidgets.QHBoxLayout()
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.pushButtonSort = QtWidgets.QPushButton(SelectParameterDialog)
        self.pushButtonSort.setCheckable(True)
        self.pushButtonSort.setObjectName("pushButtonSort")
        self.horizontalLayout.addWidget(self.pushButtonSort)
        spacerItem = QtWidgets.QSpacerItem(291, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout.addItem(spacerItem)
        self.gridLayout.addLayout(self.horizontalLayout, 2, 0, 1, 1)
        self.listView = QtWidgets.QListView(SelectParameterDialog)
        self.listView.setObjectName("listView")
        self.gridLayout.addWidget(self.listView, 3, 0, 1, 1)
        self.buttonBox = QtWidgets.QDialogButtonBox(SelectParameterDialog)
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Cancel|QtWidgets.QDialogButtonBox.Ok)
        self.buttonBox.setObjectName("buttonBox")
        self.gridLayout.addWidget(self.buttonBox, 4, 0, 1, 1)

        self.retranslateUi(SelectParameterDialog)
        self.buttonBox.accepted.connect(SelectParameterDialog.accept)
        self.buttonBox.rejected.connect(SelectParameterDialog.reject)
        QtCore.QMetaObject.connectSlotsByName(SelectParameterDialog)
        SelectParameterDialog.setTabOrder(self.checkBoxHydro, self.checkBoxPlant)
        SelectParameterDialog.setTabOrder(self.checkBoxPlant, self.checkBoxSoil)
        SelectParameterDialog.setTabOrder(self.checkBoxSoil, self.checkBoxSom)
        SelectParameterDialog.setTabOrder(self.checkBoxSom, self.lineEditText)
        SelectParameterDialog.setTabOrder(self.lineEditText, self.listView)
        SelectParameterDialog.setTabOrder(self.listView, self.buttonBox)

    def retranslateUi(self, SelectParameterDialog):
        _translate = QtCore.QCoreApplication.translate
        SelectParameterDialog.setWindowTitle(_translate("SelectParameterDialog", "Select Parameter "))
        self.label_2.setText(_translate("SelectParameterDialog", "Filter groups:"))
        self.checkBoxHydro.setText(_translate("SelectParameterDialog", "Hydrology"))
        self.checkBoxPlant.setText(_translate("SelectParameterDialog", "Plant"))
        self.checkBoxSoil.setText(_translate("SelectParameterDialog", "Soil fertility"))
        self.checkBoxSom.setText(_translate("SelectParameterDialog", "SOM"))
        self.checkBoxChoice.setText(_translate("SelectParameterDialog", "Choice"))
        self.label.setText(_translate("SelectParameterDialog", "Filter text:"))
        self.pushButtonSort.setText(_translate("SelectParameterDialog", "Sort alphabetically ascending"))
