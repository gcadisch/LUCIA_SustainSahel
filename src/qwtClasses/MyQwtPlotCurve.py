'''
Created on 23.04.2010

@author: jequit
'''
from __future__ import unicode_literals

import os
os.environ['QT_API'] = 'pyqt5'

import sys
import qwt as Qwt

class MyQwtPlotCurve(Qwt.QwtPlotCurve):
    '''
    classdocs
    '''

    def __init__(self, titel):
        super(MyQwtPlotCurve, self).__init__(titel)
