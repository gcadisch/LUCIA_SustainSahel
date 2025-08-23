'''
Created on 04.05.2010

@author: jequit
'''
from __future__ import unicode_literals
from PyQt5.QtGui import QColor

class MyColors(object):
    '''
    classdocs
    '''

    def __init__(self):
        '''
        Constructor
        '''
        self.rootBrown = QColor(214,99, 33, 170 )
        self.leafGreen = QColor(148, 214, 57, 170)
        self.harvestRed = QColor(255, 204, 51, 170) 
        self.assimilatesRest = QColor(255, 255, 204, 150)
        self.natrium = QColor(247, 255,206, 170)  #F7FFCE = 
        self.phosphor = QColor(255, 231, 198, 170) #FFE7C6
        self.kalium = QColor(198, 239, 247, 170)   #C6EFF7
        