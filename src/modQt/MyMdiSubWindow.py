'''
Created on 23.04.2010

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtWidgets import QMdiSubWindow
class MyMdiSubWindow(QMdiSubWindow):
    '''
    classdocs
    '''


    def __init__(self, parent=None, windowFlags=0):
        super(MyMdiSubWindow, self).__init__(parent)
        '''
        Constructor
        '''
    def closeEvent(self, event):
        self.showMinimized()
        event.ignore()