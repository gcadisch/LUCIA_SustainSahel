# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file './src/dialogs/AttachmentListDialog.ui'
#
# Created by: PyQt5 UI code generator 5.12.3
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_AttachmentListDialog(object):
    def setupUi(self, AttachmentListDialog):
        AttachmentListDialog.setObjectName("AttachmentListDialog")
        AttachmentListDialog.resize(400, 300)
        self.gridLayout = QtWidgets.QGridLayout(AttachmentListDialog)
        self.gridLayout.setObjectName("gridLayout")
        self.listWidget = QtWidgets.QListWidget(AttachmentListDialog)
        self.listWidget.setObjectName("listWidget")
        self.gridLayout.addWidget(self.listWidget, 0, 0, 1, 1)
        self.buttonBox = QtWidgets.QDialogButtonBox(AttachmentListDialog)
        self.buttonBox.setOrientation(QtCore.Qt.Horizontal)
        self.buttonBox.setStandardButtons(QtWidgets.QDialogButtonBox.Cancel|QtWidgets.QDialogButtonBox.Ok)
        self.buttonBox.setObjectName("buttonBox")
        self.gridLayout.addWidget(self.buttonBox, 1, 0, 1, 1)

        self.retranslateUi(AttachmentListDialog)
        self.buttonBox.accepted.connect(AttachmentListDialog.accept)
        self.buttonBox.rejected.connect(AttachmentListDialog.reject)
        QtCore.QMetaObject.connectSlotsByName(AttachmentListDialog)

    def retranslateUi(self, AttachmentListDialog):
        _translate = QtCore.QCoreApplication.translate
        AttachmentListDialog.setWindowTitle(_translate("AttachmentListDialog", "Select or delete attachments"))
