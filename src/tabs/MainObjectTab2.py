#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Jan 18 21:57:43 2022

@author: goerlitz
"""

from __future__ import unicode_literals

from PyQt5.QtWidgets import QWidget, QTableView
from PyQt5.QtCore import QModelIndex

from . import ui_MainObjectTab2

class MainObjectTab2(QWidget, ui_MainObjectTab2.Ui_MainObjectTab2):
    '''
    classdocs
    '''
    def __init__(self, mainWindow,parent = None):
        '''
        Constructor
        '''
        super(MainObjectTab2, self).__init__(parent)
        self.setupUi(self)
        self.parent = mainWindow
        self.dirty = False
#        self.pushButtonDelete.hide()
        