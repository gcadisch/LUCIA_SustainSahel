# -*- coding: utf-8 -*- 
from __future__ import unicode_literals

from PyQt5.QtCore import Qt as qt_c
from PyQt5 import QtCore
from PyQt5.QtWidgets import QWidget, QFileDialog, QTableWidgetItem
from PyQt5.Qt import Qt

import math
from pandas import DataFrame
import numpy as np

from src.core.utils import qt_to_str
from . import FitCDFTab_genui as ui_FitCDFTab


class FitCDFTab(QWidget, ui_FitCDFTab.Ui_FitCDFTab):
    
    def __init__(self, mainWindow,  parent=None):
        super(FitCDFTab, self).__init__(parent)
        self.setupUi(self)
        
        # specify button click connections
        self.browseInFileB.clicked.connect(lambda: self.get_dir(str("in")))
        self.browseOutFileB.clicked.connect(lambda: self.get_dir(str("out")))
        self.browseOutFigB.clicked.connect(lambda: self.get_dir(str("fig")))
        self.plotEmpiricalB.clicked.connect(lambda: self.plotECDF())
        self.fitCDFB.clicked.connect(lambda: self.fitCDF())
        self.clrFigB.clicked.connect(lambda: self.clrFig())
        self.saveOutB.clicked.connect(lambda: self.saveOutput())
        self.inValsTable.cellChanged.connect(lambda: self.row_entry())
        self.canvas.draw()        
        self.tableB.clicked.connect(lambda: self.tableB_clicked())
        self.manuB.clicked.connect(lambda: self.manuB_clicked())
        self.clrTabB.clicked.connect(lambda: self.clear_tab())
        
        # used avoid some false exceptions
        self.row_entry_flag = True
        
    def manuB_clicked(self):
        self.browseInFileB.setDisabled(True)
    
    
    def tableB_clicked(self):
        self.browseInFileB.setDisabled(False)
        
    def isDirty(self):
        return
    
    def row_entry(self):
        '''
        Add a row to the table if the last cell has a value
        '''
        try:
            if not self.row_entry_flag:
                return
            press_item = self.inValsTable.currentItem()
            row_pos = self.inValsTable.rowCount()
            if press_item.row() + 1 == row_pos:
                if len(qt_to_str(press_item.data(Qt.DisplayRole))) > 0:
                    self.inValsTable.setRowCount(row_pos + 1)
                    self.inValsTable.setCurrentCell(row_pos, 0)
            else:
                'last element not clicked'
        except Exception as msg:
            print('error in row_entry function in fit_cdf_tab:', msg)
        
        
    def get_dir(self, tag):
        
        '''
        read input table specify output table and figure
        '''
        if tag == str("in"):
            dlg = QFileDialog()
            dlg.setFileMode(QFileDialog.FileMode())
            if dlg.exec_():
                self.inLoc.setText(dlg.selectedFiles()[0])
                try:
                    self.in_sample = np.loadtxt(str(self.inLoc.text()))
                except IOError:
                    print('Could not read the input values file!')
                except Exception as msg:
                    print( 'An error other than IOError (%s) occurred while trying to read input values file!' % msg)
                try:
                    self.row_entry_flag = False
                    self.inValsTable.setRowCount(self.in_sample.shape[0])
                    for row, value in enumerate(self.in_sample):
                        item = QTableWidgetItem(str(("%0.3f" % value)))
                        self.inValsTable.setItem(row - 1, 1, item)
                    self.row_entry_flag = True
                except Exception as msg:
                    print('Could not fill the table with input values:', msg)
                    self.row_entry_flag = True
                

        elif tag == str("out"):
            dlg = QFileDialog()
            dlg.setFileMode(QFileDialog.FileMode())
            if dlg.exec_():
                self.outLoc.setText(dlg.selectedFiles()[0])

        elif tag == str("fig"):
            dlg = QFileDialog()
            dlg.setFileMode(QFileDialog.FileMode())
            if dlg.exec_():
                    self.outFigLoc.setText(dlg.selectedFiles()[0])
                    

    def gaussian_kern(self, u):
        '''
        A gaussian kernel
        '''
        ku = math.exp(-0.5 * (u**2)) / (math.sqrt(2 * math.pi))
        return ku
      

    def get_data_from_table(self):
        '''
        read all values from the table in case of manual input
        '''
        in_sample_list = []
        print('row_count is:', self.inValsTable.rowCount())

        for row in range(self.inValsTable.rowCount()):
            try:
                item_str = qt_to_str(self.inValsTable.item(row, 0).data(Qt.DisplayRole))
                if len(item_str) > 0:
                    in_sample_list.append(float(item_str))
            except:
                print('empty cell')
        try:
            self.in_sample = np.array(in_sample_list, dtype='float64')
        except Exception as msg:
            print('Incorrect values in input table:', msg)
        return
    
    
    def plotECDF(self):
        '''
        Plot the empirical CDF
        '''
        try:
            if self.manuB.isChecked():
                self.get_data_from_table()
                
            self.sorted_sample = self.in_sample[np.argsort(self.in_sample)]
            self.N = self.sorted_sample.shape[0]
            probs = (np.arange(0, self.N, 1) + 0.5) / (self.N + 1)
            self.plot = self.cdf_figure.add_subplot(111)
            self.plot.plot(self.sorted_sample, probs, 'r-.', label=str("Empirical CDF"), lw=5)
            self.plot.grid(True)
            self.plot.set_xlabel(str(self.prmNameBox.text()))
            self.plot.set_ylabel(str("Probability"))
            self.plot.set_ylim(0, 1)
            self.canvas.draw()
            print('plotted ecdf')
            return
        except Exception as msg:
            print('Exception in plotECDF function:', msg)
    
    
    def fitCDF(self):
        '''
        Fit a CDF using kernel density estimation
            Initial width of the kernel is Gaussian.
            Different widths are used to get the area under 
            the curve. The one that equals one is used.
            For very few points, area might be way less than one.
        '''
        try:
            self.clrFig()
            self.plotECDF()
            self.intervs = np.linspace(self.sorted_sample.min(), self.sorted_sample.max(), int(self.outNPtsBox.text()))
            width = self.intervs[1] - self.intervs[0]
            h_ini = 1.06 * np.std(self.sorted_sample) * (self.N**(-1/5.))
            print('h_ini:', h_ini)

            min_err = np.inf
            h_arr = np.linspace(h_ini - 3*h_ini, h_ini + 3*h_ini, 30)
            for h in h_arr:
                sum_area = 0.0
                ps = np.zeros(self.intervs.shape[0])
                for ni, i in enumerate(self.intervs):
                    pi = 0
                    for j in self.sorted_sample:
                        pi += self.gaussian_kern((i - j) / h)
                    pi /= (self.N * h)
            
                    if pi == 0.0:
                        ps[ni] = 1e-150
                    else:
                        ps[ni] = pi
            
                    sum_area += ps[ni] * width
                print('Sum area is:', sum_area)
                
                if abs(sum_area - 1) < min_err:
                    fin_h = h
                    min_err = abs(sum_area - 1)

            ps = np.zeros(self.intervs.shape[0])
            self.cdfs = ps.copy()
            sum_area = 0.0
            for ni, i in enumerate(self.intervs):
                pi = 0.0
                for j in self.sorted_sample:
                    pi += self.gaussian_kern((i - j) / fin_h)
                pi /= (self.N * fin_h)
        
                if pi == 0.0:
                    ps[ni] = 1e-150
                else:
                    ps[ni] = pi
                
                sum_area += ps[ni] * width
                self.cdfs[ni] = sum_area
                                
            print("fin_h:", fin_h, "and min_err", min_err)
            self.cdfs[self.cdfs < 0] = 0.0
            self.cdfs[self.cdfs > 1] = 1.0
                    
            self.plot.plot(self.intervs, self.cdfs, 'b-', label=str("Fitted CDF,\nKernel width=%0.4f" % fin_h))
            self.plot.legend(loc=4)
            self.canvas.draw()           
            print('plotted cdf')
            return
        except Exception as msg:
            print('Exception in plotCDF function:', msg)   
    
    
    def clrFig(self):
        self.plot.clear()
        self.canvas.draw()
        print('clear fig')
        return
    
    def saveOutput(self):
        '''
        Save the output table and figure
        '''
        try:
            cdf_df = DataFrame(index=self.cdfs, data=self.intervs, columns=[str(self.prmNameBox.text())])
            cdf_df.sort_index(inplace=True)
            cdf_df.to_csv(str(self.outLoc.text()), sep=str(';'), index_name=str('cdf'))
        except Exception as msg:
            print('Error while saving the CDF output table:', msg)
        
        try:
            out_fig_str = str(self.outFigLoc.text())
            if len(out_fig_str):
                self.cdf_figure.savefig(out_fig_str, dpi=300, bbox=str('tight_layout'))
            else:
                print('no path to output figure!')
        except Exception as msg:
            print('Error while saving output figure:', msg)
            
        print('saved output')
            
        return
    
    def clear_tab(self):
        '''
        Clear table
        '''
        self.inValsTable.clear()
        self.inValsTable.setRowCount(1)
        self.inValsTable.setColumnCount(1)
        try:
            del self.in_sample
            del self.sorted_sample
        except:
            pass
        return
    
    def saveMe(self):
        return True 
