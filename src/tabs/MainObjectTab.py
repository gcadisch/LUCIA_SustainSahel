'''
Created on 21.12.2009

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtWidgets import QWidget, QTableView
from PyQt5.QtCore import QModelIndex

from . import ui_MainObjectTab

class MainObjectTab(QWidget, ui_MainObjectTab.Ui_MainObjectTab):
    '''
    classdocs
    '''
    def __init__(self, mainWindow,parent = None):
        '''
        Constructor
        '''
        super(MainObjectTab, self).__init__(parent)
        self.setupUi(self)
        self.parent = mainWindow
        self.dirty = False
#        self.pushButtonDelete.hide()
        
        self.pushButtonDelete.clicked.connect(self.delete)
        self.pushButtonLoadDefault.clicked.connect(self.loadDefault)
        self.pushButtonNew.clicked.connect(self.new)
        self.pushButtonSaveDefault.clicked.connect(self.saveDefault)
########## SCROLLING AND SELECT
        self.tableViewParaList.verticalScrollBar().valueChanged.connect(self.syncScrollBar)
        self.tableViewObjectList.verticalScrollBar().valueChanged.connect(self.syncScrollBar)
        
        self.tableViewObjectList.verticalHeader().sectionClicked.connect(self.selectParaRow)
        self.tableViewParaList.verticalHeader().sectionClicked.connect(self.selectObjectRow)
        
        self.tableViewObjectList.clicked.connect(self.selectParaRow)
        self.tableViewParaList.clicked.connect(self.selectObjectRow)
        
        
#         style_sheet = "QTableView::item:focus  { selection-background-color: yellow; }"
#        
#         self.tableViewObjectList.setStyleSheet(style_sheet)
#         self.tableViewParaList.setStyleSheet(style_sheet)
########## SCROLLING AND SELECT
        self.setButtonStatus()

    def syncScrollBar(self, i):
        self.tableViewParaList.verticalScrollBar().setValue(i)
        self.tableViewObjectList.verticalScrollBar().setValue(i)
    
    def selectParaRow(self, m):
        if isinstance(m, QModelIndex):
            i = m.row()
        elif isinstance(m, int):
            i = m
        self.tableViewParaList.selectRow(i)

    def selectObjectRow(self, m):
        if isinstance(m, QModelIndex):
            i = m.row()
        elif isinstance(m, int):
            i = m
        self.tableViewObjectList.selectRow(i)


    def isDirty(self):
        return self.dirty
            
    def setButtonStatus(self):
        self.pushButtonNew.setDefault(True)
        self.pushButtonDelete.setDisabled(True)     
    
    def save(self):
        raise NotImplementedError("MainObject.save()")
    def delete(self):
        raise NotImplementedError("MainObject.delete()")
    def loadDefault(self):
        raise NotImplementedError("MainObject.loadDefault()")
    def saveDefault(self):
        raise NotImplementedError("MainObject.saveDefault()")
    def new(self):
        raise NotImplementedError("MainObject.new()")