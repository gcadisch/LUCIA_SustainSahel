'''
Created on 11.11.2009

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtWidgets import QLabel
from src.styles.TabStyle import Styles

class MyLabel(QLabel):
    '''
    classdocs
    '''


    def __init__(self, parent = None):
        '''
        Constructor
        '''
        super(MyLabel, self).__init__(parent)
        
        
    def changeColor(self):
        self.setStyleSheet(Styles().labelGreen)

    def changeDefault(self):
        self.setStyleSheet(QLabel().styleSheet())  