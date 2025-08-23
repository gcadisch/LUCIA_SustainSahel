'''
Created on 29.01.2013

@author: Carsten
'''
from __future__ import unicode_literals

from PyQt5.QtWidgets import QWidget, QHeaderView, QMessageBox
from PyQt5.QtCore import QDir, QFile, QIODevice, QTextStream, QDate
from PyQt5.Qt import Qt

from src.configuration.SaveSettings import Settings
from src.core.DebugOutput import DebugAndLog
import src.globals.landuse as LC
import src.globals as GLOBAL_VAR
import numpy
from src.core.LookUpTable import generateAndManipulate_LUT

from . import ui_ModulesTab
class ModulesTab(QWidget, ui_ModulesTab.Ui_ModulesTab):
    '''
    classdocs
    '''


    def __init__(self, mainWindow, parent = None):
        '''
        Constructor
        '''
        super(ModulesTab, self).__init__(parent)
        self.setupUi(self)
        self.lut = "weeds.lut"
        self.parent = mainWindow
        self.mainwindow = mainWindow
        self.dirty = False
        self.landuseModel = None

        self.grasslandCheckbox.clicked.connect(self.checkbox_changed)
        self.erosionCheckbox.clicked.connect(self.checkbox_changed)

    def checkbox_changed(self, int):
        self.dirty = True



    def mySetEnabled(self, bool):
        self.setEnabled(bool)

    def resizeColumns(self):
        pass

    def isDirty(self):
        return self.dirty

    def saveMe(self):
        _saved = self.save()
        self.dirty = False
        return _saved

    def setModelAndDelegate(self, landuseModel, landuseDelegate):
        pass

    def hideUncheckedRows(self):
        pass

    # returns list containing modules activated
    def get_active_modules(self):
        l = []
        if self.grasslandCheckbox.isChecked():
            l.append('grassland')
        if self.erosionCheckbox.isChecked():
            l.append('erosion')
        return l

    def save(self):

        save_successful = None
        self.tabName = 'modules'
        Settings.clearTabData(self.tabName, self.mainwindow.getScenarioSettingsFile())
        listElementStrings = []

        saveString = ''

        saveString += "<" + self.tabName + " "

        name = "Grassland"
        value = str('1' if self.grasslandCheckbox.isChecked() else '0')
        saveString += name + "=\"" + value + "\" "

        name = "Erosion"
        value = str('1' if self.erosionCheckbox.isChecked() else '0')
        saveString += name + "=\"" + value + "\" "

        saveString += " />" #close objects

        listElementStrings.append(saveString)
        
        save_successful = Settings.saveTabData(self.tabName, self.mainwindow.getScenarioSettingsFile(), listElementStrings)
        if save_successful:
            self.dirty = False

        return save_successful

    def restore(self):
        self.tabName = 'modules'
        grassland_checked = False
        erosion_checked = False

        try:
            a_list = Settings.readTabData(self.tabName, self.mainwindow.getScenarioSettingsFile())
            if len(a_list) > 0:
                data = a_list[0]
                grassland_checked = True if 'Grassland' in data and int(data['Grassland']) != 0 else False
                erosion_checked = True if 'Erosion' in data and int(data['Erosion']) != 0 else False
           
        except (KeyError) as e:
            DebugAndLog.writeLog("restore {0} error: {1}".format(self.tabName, str(e)))

        self.grasslandCheckbox.setChecked(grassland_checked)
        self.erosionCheckbox.setChecked(erosion_checked)
        
        self.dirty = False
        return
        