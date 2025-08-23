'''
Created on 09.12.2009

@author: jequit
'''
from __future__ import unicode_literals

from PyQt4.QtGui import QWidget
from . import ui_FunktionTab

class FunktionTab(QWidget, ui_FunktionTab.Ui_FunktionTab):
    '''
    classdocs
    '''


    def __init__(self, mainWindow, parent = None):
        super(FunktionTab, self).__init__(parent)
        self.setupUi(self)
        self.parent = mainWindow
        self.dirty = False
        '''
        Constructor
        '''

    def isDirty(self):
        return self.dirty
 
    def saveMe(self):
        self.dirty = False     
        return True      