'''
Created on 20.10.2010

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtWidgets import QDialog
from . import ui_NewScenarioDialog

class NewScenarioDialog(QDialog, ui_NewScenarioDialog.Ui_Dialog):
    '''
    classdocs
    '''


    def __init__(self, parent=None):
        '''
        Constructor
        '''
        super(NewScenarioDialog, self).__init__(parent)
        self.setupUi(self)
        
    def setLabelText(self, text):
        self.label.setText(text)