# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/dialogs/CoupledModelWidget.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_Form(object):
    def setupUi(self, Form):
        Form.setObjectName("Form")
        Form.resize(874, 86)
        self.horizontalLayout_3 = QtWidgets.QHBoxLayout(Form)
        self.horizontalLayout_3.setObjectName("horizontalLayout_3")
        self.radioButtonSelected = QtWidgets.QRadioButton(Form)
        self.radioButtonSelected.setMinimumSize(QtCore.QSize(80, 20))
        self.radioButtonSelected.setObjectName("radioButtonSelected")
        self.horizontalLayout_3.addWidget(self.radioButtonSelected)
        self.groupBoxServerClient = QtWidgets.QGroupBox(Form)
        self.groupBoxServerClient.setObjectName("groupBoxServerClient")
        self.horizontalLayout = QtWidgets.QHBoxLayout(self.groupBoxServerClient)
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.radioButtonServer = QtWidgets.QRadioButton(self.groupBoxServerClient)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.radioButtonServer.sizePolicy().hasHeightForWidth())
        self.radioButtonServer.setSizePolicy(sizePolicy)
        self.radioButtonServer.setMinimumSize(QtCore.QSize(80, 20))
        self.radioButtonServer.setObjectName("radioButtonServer")
        self.horizontalLayout.addWidget(self.radioButtonServer)
        self.radioButtonClient = QtWidgets.QRadioButton(self.groupBoxServerClient)
        self.radioButtonClient.setObjectName("radioButtonClient")
        self.horizontalLayout.addWidget(self.radioButtonClient)
        self.horizontalLayout_3.addWidget(self.groupBoxServerClient)
        self.groupBox = QtWidgets.QGroupBox(Form)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(8)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.groupBox.sizePolicy().hasHeightForWidth())
        self.groupBox.setSizePolicy(sizePolicy)
        self.groupBox.setMinimumSize(QtCore.QSize(350, 62))
        self.groupBox.setObjectName("groupBox")
        self.horizontalLayout_2 = QtWidgets.QHBoxLayout(self.groupBox)
        self.horizontalLayout_2.setObjectName("horizontalLayout_2")
        self.radioButtonSetting1 = QtWidgets.QRadioButton(self.groupBox)
        self.radioButtonSetting1.setLayoutDirection(QtCore.Qt.LeftToRight)
        self.radioButtonSetting1.setObjectName("radioButtonSetting1")
        self.horizontalLayout_2.addWidget(self.radioButtonSetting1)
        self.line = QtWidgets.QFrame(self.groupBox)
        self.line.setFrameShape(QtWidgets.QFrame.VLine)
        self.line.setFrameShadow(QtWidgets.QFrame.Sunken)
        self.line.setObjectName("line")
        self.horizontalLayout_2.addWidget(self.line)
        self.radioButtonSetting2 = QtWidgets.QRadioButton(self.groupBox)
        self.radioButtonSetting2.setLayoutDirection(QtCore.Qt.LeftToRight)
        self.radioButtonSetting2.setObjectName("radioButtonSetting2")
        self.horizontalLayout_2.addWidget(self.radioButtonSetting2)
        self.line_2 = QtWidgets.QFrame(self.groupBox)
        self.line_2.setFrameShape(QtWidgets.QFrame.VLine)
        self.line_2.setFrameShadow(QtWidgets.QFrame.Sunken)
        self.line_2.setObjectName("line_2")
        self.horizontalLayout_2.addWidget(self.line_2)
        self.radioButtonSetting3 = QtWidgets.QRadioButton(self.groupBox)
        self.radioButtonSetting3.setLayoutDirection(QtCore.Qt.LeftToRight)
        self.radioButtonSetting3.setObjectName("radioButtonSetting3")
        self.horizontalLayout_2.addWidget(self.radioButtonSetting3)
        self.spinBoxManual = QtWidgets.QSpinBox(self.groupBox)
        self.spinBoxManual.setObjectName("spinBoxManual")
        self.horizontalLayout_2.addWidget(self.spinBoxManual)
        self.label = QtWidgets.QLabel(self.groupBox)
        self.label.setObjectName("label")
        self.horizontalLayout_2.addWidget(self.label)
        self.horizontalLayout_3.addWidget(self.groupBox)

        self.retranslateUi(Form)
        QtCore.QMetaObject.connectSlotsByName(Form)

    def retranslateUi(self, Form):
        _translate = QtCore.QCoreApplication.translate
        Form.setWindowTitle(_translate("Form", "Form"))
        self.radioButtonSelected.setText(_translate("Form", "Lucia"))
        self.groupBoxServerClient.setTitle(_translate("Form", "Server Client select"))
        self.radioButtonServer.setText(_translate("Form", "Server"))
        self.radioButtonClient.setText(_translate("Form", "Client"))
        self.groupBox.setTitle(_translate("Form", "Settings"))
        self.radioButtonSetting1.setText(_translate("Form", "AFRC"))
        self.radioButtonSetting2.setText(_translate("Form", "GFE"))
        self.radioButtonSetting3.setText(_translate("Form", "Yearly but every"))
        self.label.setText(_translate("Form", "day"))
