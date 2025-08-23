'''
Created on 07.10.2010

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtWidgets import QWidget

from . import ui_StartTab
class StartTab(QWidget, ui_StartTab.Ui_StartTab):
    '''
    classdocs
    '''


    def __init__(self, parent = None):
        super(StartTab, self).__init__(parent)
        self.setupUi(self)
        '''
        Constructor
        '''
        