from __future__ import unicode_literals
'''
Created on 25.10.2010

@author: jequit
'''
from PyQt5.QtWidgets import QDialog
from PyQt5.QtCore import QStringListModel
from PyQt5.Qt import Qt

from . import ui_SelectParameterDialog
from src.core.utils import qt_to_str

class SelectParameterDialog(QDialog, ui_SelectParameterDialog.Ui_SelectParameterDialog):
    '''
    classdocs
    '''


    def __init__(self, outputTab, parent=None):
        '''
        Constructor
        '''
        super(SelectParameterDialog, self).__init__(parent)
        self.setupUi(self)
        self.parent = parent
        self.outputTab = outputTab
        self.reportList = self.outputTab.generateReportVarList()
        self.model = MyStringListModel()
        self.filterList(True)
        self.listView.setModel(self.model)
        self.sortList(False)
        self.checkBoxHydro.setObjectName("hydro")
        self.checkBoxPlant.setObjectName("plant")
        self.checkBoxSoil.setObjectName("soil")
        self.checkBoxSom.setObjectName("som")
        self.checkBoxChoice.setObjectName("choice")
        self.checkBoxHydro.clicked.connect(self.filterList)
        self.checkBoxPlant.clicked.connect(self.filterList)
        self.checkBoxSoil.clicked.connect(self.filterList)
        self.checkBoxSom.clicked.connect(self.filterList)
        self.checkBoxChoice.clicked.connect(self.filterList)
        self.pushButtonSort.toggled.connect(self.sortList)
        self.listView.clicked.connect(self.parent.configSelectetParameter)
        self.lineEditText.textChanged.connect(self.filterFromLineEdit)

    def filterFromLineEdit(self, text):
        ''' filter the ACTUAL list in the model.
        Filter is given by user entered in the lineedit'''
        self.filterList(True)
        if len(text) > 0:
            lst = []
            for item in self.model.stringList():
                if item.upper().startswith(text.upper()):
                    lst.append(item)
            self.model.setStringList(lst)

    def filterList(self, bool):
        lst = []
        oneIsChecked = False
        for checkBox in (self.checkBoxHydro,
                         self.checkBoxPlant,
                         self.checkBoxSoil,
                         self.checkBoxSom,
                         self.checkBoxChoice):
            if checkBox.isChecked():
                oneIsChecked = True
                for item in self.reportList:
                    if item[self.outputTab.OUTPUT_TRIVIAL_NAME] in self.outputTab.getAlreadySelectedParameters():
                        continue
                    groupName = qt_to_str(item[self.outputTab.GROUP])
                    checkBoxObjName = qt_to_str(checkBox.objectName())
                    if groupName.upper().endswith(checkBoxObjName.upper()):
                        lst.append( item[self.outputTab.OUTPUT_TRIVIAL_NAME] )
        if oneIsChecked:
            self.model.setStringList(lst)
        else:
            for item in self.reportList:
                if item[self.outputTab.OUTPUT_TRIVIAL_NAME] in self.outputTab.getAlreadySelectedParameters():
                        continue
                else:
                    lst.append(item[self.outputTab.OUTPUT_TRIVIAL_NAME])
            self.model.setStringList(lst)

#            self.model.setStringList(self.outputTab.getTrivialNames())

    def sortList(self, bool):
        row = 0
        if bool:
            self.pushButtonSort.setText("Sort alphabetically descending")
        else:
            self.pushButtonSort.setText("Sort alphabetically ascending")
        self.model.sort(row, bool)


class MyStringListModel(QStringListModel):
    def __init__(self, parent=None):
        QStringListModel.__init__(self, parent)

    def flags(self, index):
        if not index.isValid():
            return Qt.ItemIsEnabled
        else:
            return Qt.ItemIsSelectable | Qt.ItemIsEnabled
        return QStringListModel.flags(self, index)

