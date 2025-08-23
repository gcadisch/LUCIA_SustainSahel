'''
Created on 10.12.2009

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtCore import *
from PyQt5.QtWidgets import *


class MyPushButton(QPushButton):
    '''
    classdocs
    '''
    staticID = -1

    def __init__(self, parent = None):
        '''
        Constructor
        '''
        MyPushButton.staticID += 1
        self.__id = MyPushButton.staticID
        
        super(MyPushButton, self).__init__(parent)
        #QObject.connect(self, SIGNAL("clicked()"), self.emitID)
        self.clicked.connect(self.emitID)
  
    def __del__(self):
        MyPushButton.staticID -= 1
        
    def emitID(self):
        self.mainButtonID.emit(self.__id)
        
    def getId(self):
        return self.__id   