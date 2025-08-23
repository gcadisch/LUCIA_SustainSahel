# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/wizards/CopySenarioWizard.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_CopySenarioWizard(object):
    def setupUi(self, CopySenarioWizard):
        CopySenarioWizard.setObjectName("CopySenarioWizard")
        CopySenarioWizard.resize(550, 256)
        self.wizardPageSource = QtWidgets.QWizardPage()
        self.wizardPageSource.setSubTitle("")
        self.wizardPageSource.setObjectName("wizardPageSource")
        self.gridLayout = QtWidgets.QGridLayout(self.wizardPageSource)
        self.gridLayout.setObjectName("gridLayout")
        self.labelSourcePath = QtWidgets.QLabel(self.wizardPageSource)
        self.labelSourcePath.setObjectName("labelSourcePath")
        self.gridLayout.addWidget(self.labelSourcePath, 0, 0, 1, 1)
        self.lineEditSourcePath = QtWidgets.QLineEdit(self.wizardPageSource)
        self.lineEditSourcePath.setObjectName("lineEditSourcePath")
        self.gridLayout.addWidget(self.lineEditSourcePath, 1, 0, 1, 1)
        self.pushButtonBrowse = QtWidgets.QPushButton(self.wizardPageSource)
        self.pushButtonBrowse.setObjectName("pushButtonBrowse")
        self.gridLayout.addWidget(self.pushButtonBrowse, 1, 1, 1, 1)
        self.labelError = QtWidgets.QLabel(self.wizardPageSource)
        self.labelError.setText("")
        self.labelError.setObjectName("labelError")
        self.gridLayout.addWidget(self.labelError, 2, 0, 1, 1)
        CopySenarioWizard.addPage(self.wizardPageSource)
        self.wizardPageNewName = QtWidgets.QWizardPage()
        self.wizardPageNewName.setObjectName("wizardPageNewName")
        self.gridLayout_2 = QtWidgets.QGridLayout(self.wizardPageNewName)
        self.gridLayout_2.setObjectName("gridLayout_2")
        self.labelNewName = QtWidgets.QLabel(self.wizardPageNewName)
        self.labelNewName.setObjectName("labelNewName")
        self.gridLayout_2.addWidget(self.labelNewName, 0, 0, 1, 1)
        self.lineEditNewName = QtWidgets.QLineEdit(self.wizardPageNewName)
        self.lineEditNewName.setObjectName("lineEditNewName")
        self.gridLayout_2.addWidget(self.lineEditNewName, 1, 0, 1, 1)
        CopySenarioWizard.addPage(self.wizardPageNewName)

        self.retranslateUi(CopySenarioWizard)
        QtCore.QMetaObject.connectSlotsByName(CopySenarioWizard)

    def retranslateUi(self, CopySenarioWizard):
        _translate = QtCore.QCoreApplication.translate
        CopySenarioWizard.setWindowTitle(_translate("CopySenarioWizard", "Copy - Senario - Wizard"))
        self.wizardPageSource.setTitle(_translate("CopySenarioWizard", "Select folder containing the scenario you want to copy"))
        self.labelSourcePath.setText(_translate("CopySenarioWizard", "Source path:"))
        self.pushButtonBrowse.setText(_translate("CopySenarioWizard", "Browse"))
        self.wizardPageNewName.setTitle(_translate("CopySenarioWizard", "Give new name for scenario"))
        self.labelNewName.setText(_translate("CopySenarioWizard", "New name"))
