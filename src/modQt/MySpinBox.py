'''
Created on 11.11.2009

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtWidgets import QSpinBox
from src.styles.TabStyle import Styles

class MySpinBox(QSpinBox):
    '''
    classdocs
    '''
    

    def __init__(self, parent = None):
        '''
        Constructor
        '''
        super(MySpinBox, self).__init__(parent)

        #self.valueChanged.connect(self.changeGreen)
        self.editingFinished.connect(self.changeGreen)
    
    def changeGreen(self):
        if self.value() %  2 == 0: # hier mit default wert pruefen
            self.setStyleSheet(Styles().spinBoxRed)
        else:
            self.changeDefault()
    
    def changeDefault(self):
        self.setStyleSheet(QSpinBox().styleSheet())    
