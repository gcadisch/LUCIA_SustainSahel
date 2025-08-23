'''
Created on 11.11.2009

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtWidgets import QDoubleSpinBox
from PyQt5.Qt import Qt

from src.styles.TabStyle import Styles
class MyDoubleSpinBox(QDoubleSpinBox):
    '''
    classdocs
    '''


    def __init__(self, parent = None):
        '''
        Constructor
        '''
        super(MyDoubleSpinBox, self).__init__(parent)
        self.setContextMenuPolicy(Qt.CustomContextMenu)

        self.valueChanged.connect(self.changeGreen)
        self.customContextMenuRequested.connect(self.contextMenu)
        
    def changeGreen(self):
        if self.value() % 2.0 == 0.0:
            self.setStyleSheet(QDoubleSpinBox().styleSheet())
        else:
            self.changeDefault()
        
    def changeDefault(self):
        self.setStyleSheet(QDoubleSpinBox().styleSheet())    
        
    def contextMenu(self, point):
        print(point)