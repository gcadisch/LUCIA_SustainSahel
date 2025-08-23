from __future__ import unicode_literals

from PyQt5.QtWidgets import QWidget, QHeaderView, QGroupBox, QVBoxLayout, QLabel, QCheckBox
from PyQt5.QtCore import QIODevice, QTextStream, QFile, QDir
from PyQt5.Qt import Qt
import src.globals.landuse as LC
import src.globals as GLOBAL_VAR
import numpy
from src.core.LookUpTable import generateAndManipulate_LUT
from src.core.DebugOutput import DebugAndLog
from src.configuration.SaveSettings import Settings
from src.core.utils import qt_to_unicode
import math
from . import ui_RunSpecificTab
import sys

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str



class RunSpecificTab(QWidget, ui_RunSpecificTab.Ui_RunSpecificTab):

# InitTab ist now called Management
    def __init__(self, mainWindow,parent = None):
        super(RunSpecificTab, self).__init__(parent)
        self.setupUi(self)
        
        try:
            self.npk_comments_box = QGroupBox(self.layoutWidget)
            self.npk_comments_box.setTitle(str('NPK dynamics'))
            self.npk_com_layout = QVBoxLayout(self.npk_comments_box)
            
            self.dummy_label = QLabel(self.npk_comments_box)
            self.dummy_label.setText(str("N, P, K dynamics can be switched off\n\nto save run time and memory.\n\n\
            See tick boxes on the right."))
            self.npk_com_layout.addWidget(self.dummy_label)
            self.horizontalLayout.addWidget(self.npk_comments_box)
            
            self.npk_box = QGroupBox(self.layoutWidget)
            self.npk_box.setTitle('Turn N, P and K on or off')
            self.ticks_layout = QVBoxLayout(self.npk_box)
            self.chbo_n = QCheckBox()
            self.chbo_p = QCheckBox()
            self.chbo_k = QCheckBox()
             
            self.chbo_n.setText('N on')
            self.chbo_p.setText('P on')
            self.chbo_k.setText('K on')

            self.chbo_n.setChecked(True)
            self.chbo_p.setChecked(True)
            self.chbo_k.setChecked(True)
             
            self.ticks_layout.addWidget(self.chbo_n)
            self.ticks_layout.addWidget(self.chbo_p)
            self.ticks_layout.addWidget(self.chbo_k)
            self.npk_box.setLayout(self.ticks_layout)
            self.horizontalLayout.addWidget(self.npk_box)
            
        except Exception as msg:
            print('Error while adding a checkbox:', msg)
                
        self.lut = "plantstress.lut"
        self.dirty = False
        self.parent = mainWindow

    def setDirty(self):
        self.dirty = True
        
    def createLookUpTable(self, sensitivity_dict):
        lookUpTablesCreated = True
        DebugAndLog().writeLog(__name__, "createLookUpTable")
        sensi_list = []
        if self.lut == sensitivity_dict["lut"]:
            sensi_list = sensitivity_dict["list_range"]

			
        model = self.tableView.model()
        rowRange = range(model.rowCount())

        a_list = []
        a_list.extend(list(range(LC.RUNSPEC_STRESS_START, LC.RUNSPEC_STRESS_STOP + 1)))

        columnRange = range(len(a_list))
        
        header_list = []
        header_with_name = []
        value_list = []
        format_count = 1
        
        fileName = str(self.parent.getScenarioPath()) + "/" + GLOBAL_VAR.SCENARIO_MAP_FOLDER + "/" + self.lut
        
        objectList = model.getObjectList()
        if len(objectList) > 0:
            dictModelAttr = objectList[0].getAllModelAttributes()
              
            # generate a list with all parameter Names
            # this is for debug output inside the lut 
            if self.parent.lookUpFlag():   
                header_with_name.append(unicode("None"))
                for cIndex, column in enumerate(columnRange):
                    header_with_name.append(unicode(dictModelAttr[a_list[column]][1]))
                value_list.append(header_with_name)
                
                for i in header_with_name:
                    if len(i) > format_count:
                        format_count = len(i)
            
                
            # write column number
            header_list.append(unicode("-9"))
            for cIndex, column in enumerate(columnRange):
                header_list.append(unicode(cIndex + 1))
                
            value_list.append(header_list)
            for i in header_list:
                    if len(i) > format_count:
                        format_count = len(i)
                        
                        
            # write values 
            for rIndex, row in enumerate(rowRange):
                new_row_list = []
                new_row_list.append(unicode(rIndex + 1))

                for column in columnRange:
                    new_row_list.append(qt_to_unicode(objectList[row].getAllModelAttributes()[a_list[column]][2]))

                for i in new_row_list:
                    if len(i) > format_count:
                        format_count = len(i)
                value_list.append(new_row_list)
                
                
        try:
            num_array = numpy.array(value_list, dtype=unicode)
            fmt_str = str('%{0}s'.format(format_count))    
            
            if len(sensi_list) > 0:
                for cIndex, column in enumerate(columnRange):
                    if unicode(dictModelAttr[a_list[column]][1]) == sensitivity_dict["parameter_identifier"]:
                        sensitivity_dict["column"] = cIndex + 1

                lookUpTablesCreated = generateAndManipulate_LUT(fileName, num_array, sensi_list, format_count, sensitivity_dict, fmt_str)
            else:   
                numpy.savetxt(fileName, num_array, fmt=fmt_str)

        except (TypeError, ValueError, AttributeError, IndexError, NotImplementedError, IOError, KeyError) as why:
            DebugAndLog().writeLog(str(why), "createLookUpTable")
            lookUpTablesCreated = False
        
        return lookUpTablesCreated
    
    def isDirty(self):
        return self.dirty

    def resizeColumns(self):
        self.tableView.resizeColumnsToContents()

    def setModelAndDelegate(self, model, delegate):
        self.tableView.setModel(model)
        self.tableView.setItemDelegate(delegate)
        for i in range(LC.WHOLE_COUNT):
            if i < LC.RUNSPEC_STRESS_START or i > LC.RUNSPEC_STRESS_STOP:
                self.tableView.hideColumn(i)
        self.tableView.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
            
    def saveMe(self):
        DebugAndLog().dBug( "saveMe", __name__)        
        return True
