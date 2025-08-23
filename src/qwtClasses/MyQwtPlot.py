'''
Created on 17.04.2010

@author: jequit
'''
from __future__ import unicode_literals

import os
os.environ['QT_API'] = 'pyqt5'

import sys
from PyQt5 import Qt
import qwt as Qwt


class MyXYPlot(Qwt.QwtPlot):
    '''
    classdocs
    '''

    def __init__(self, titel="", xAxisTitel="",yAxisTitel="", days=[], listValues=[], parent=None):
        super(MyXYPlot, self).__init__(parent)
        '''
        Constructor
        '''
        self.setCanvasBackground(Qt.Qt.white)

        self.setTitle(titel)
        self.insertLegend(Qwt.QwtLegend(), Qwt.QwtPlot.BottomLegend)
        self.setAxisTitle(Qwt.QwtPlot.xBottom, xAxisTitel)
        self.setAxisTitle(Qwt.QwtPlot.yLeft, yAxisTitel)

    def getCurve(self):
        return self._curve

    def newCurve(self, titel):
        self._curve = Qwt.QwtPlotCurve(titel)
        self._curve.attach(self)
        
    def setYAxisTitle(self, yAxisTitel):
        self.setAxisTitle(Qwt.QwtPlot.yLeft, yAxisTitel)
        
    def setXAxisTitle(self, xAxisTitel):
        self.setAxisTitle(Qwt.QwtPlot.xBottom, xAxisTitel)
