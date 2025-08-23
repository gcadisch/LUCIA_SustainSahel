'''
Created on 29 Aug 2012

@author: jesko
'''

import os
from PyQt5.Qt import Qt
from PyQt5.QtWidgets import QDialog, QMenu, QAction, QWidgetItem, QListWidgetItem
from PyQt5.QtGui import QCursor
from src.core.utils import list_remove_duplicates
from . import ui_AttachmentListDialog

class AttachmentListDialog(QDialog, ui_AttachmentListDialog.Ui_AttachmentListDialog):
    '''
    classdocs
    '''


    def __init__(self,parent=None):
        '''
        Constructor
        '''
        super(AttachmentListDialog, self).__init__(parent)
        self.setupUi(self)
        self.listWidget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.listWidget.customContextMenuRequested.connect(self.showCustomContextMenu)
        self.actionDelete = QAction("Remove Attachment", self);
        self.actionDelete.triggered.connect(self.deleteEntry)
        self.deleteThisItem = None
         
    def addAttachmentToList(self, item):
        a_list = self.getAttachmentList()
        a_list.append(item)

        # remove duplicates
        a_list = list_remove_duplicates(a_list)

        self.listWidget.clear()
        
#        listWidgetItem = QListWidgetItem("saadasa", self.listWidget)
#        listWidgetItem.setFlags(Qt.ItemIsUserCheckable)
#        self.listWidget.addItem(listWidgetItem)
#        self.listWidget.setEnabled(True)
        self.listWidget.addItems(a_list)
        
    def getAttachmentList(self):
        a_list = []
        for itemIndex in range(self.listWidget.count()):
            a_list.append(self.listWidget.item(itemIndex).text())

        a_list = list_remove_duplicates(a_list)
        return a_list
    
    def showCustomContextMenu(self, pos):
        self.deleteThisItem = self.listWidget.itemAt(pos)
        if not self.deleteThisItem.isSelected ():
            return
        menu = QMenu(self)
        menu.addAction(self.actionDelete)
        menu.popup(QCursor.pos()) 
     
    def clearAndRemoveAttachments(self):
        self.listWidget.clear()
          
    def deleteEntry(self):
        if os.path.isfile(str(self.deleteThisItem.text())):
            os.remove(str(self.deleteThisItem.text()))
        self.listWidget.takeItem(self.listWidget.row(self.deleteThisItem))  
        
