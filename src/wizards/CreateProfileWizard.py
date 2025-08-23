# -*- coding: UTF-8 -*-
'''
Created on 09.03.2010

@author: jequit
'''
from __future__ import unicode_literals

from PyQt5.QtWidgets import QWizard, QApplication, QFileDialog, QPushButton, QLineEdit
from PyQt5.QtCore import QFileInfo, QDir, QFile, QProcess, QRegExp
from PyQt5.QtGui import QRegExpValidator
from PyQt5.Qt import Qt

import os

from src.configuration.SaveSettings import Settings
from src.styles.TabStyle import Styles
from src.core.utils import qt_to_str, get_builtin_pcraster_path

from . import ui_CreateProfileWizard
class CreateProfileWizard(QWizard, ui_CreateProfileWizard.Ui_Wizard):
    '''
    classdocs
    '''
    def __init__(self, profil, parent=None):
        super(CreateProfileWizard, self).__init__(parent)
        self.setupUi(self)
        self._profil = profil
        self.setOption(QWizard.NoBackButtonOnStartPage)
        self.setOption(QWizard.IndependentPages)

        self.scenarioLElist = [self.lineEditScenario_1,
                               self.lineEditScenario_2,
                               self.lineEditScenario_3]
        
        pcraster_folder_path = qt_to_str(Settings().read("pcraster_folder_path", ""))
        if pcraster_folder_path == '':
            pcraster_folder_path = get_builtin_pcraster_path()
        
        self.lineEditPCRaster.setText(pcraster_folder_path)

        if os.name == 'nt':
            self.label_12.setText("aguila.exe")
            self.label_13.setText("mapedit.exe")
        elif os.name == 'posix':
            self.label_12.setText("aguila")
            self.label_13.setText("mapedit")
        else:
            raise OSError('Lucia not configured to run on os:', os.name)

        for lineEdit in (self.lineEditScenario_2, self.lineEditScenario_3):
            lineEdit.setDisabled(True) 
        
        self.fillPPath_PNameLineEdit(self._profil.getCurrentProfilePath())        
        self.wizardPageInput.registerField("input*", self.lineEditInputFolder)
        self.wizardPagePCRaster.registerField(u"pcraster", self.lineEditPCRaster)
        self.wizardPagePCRaster.registerField(u"aguila*", self.lineEditAguila)
        self.wizardPagePCRaster.registerField(u"mapedit*", self.lineEditMapEdit)
        
        self.wizardPageScenario.registerField(u"scenario1*", self.lineEditScenario_1)
        self.wizardPageScenario.registerField(u"scenario2", self.lineEditScenario_2)

        # pcrasterToolsDict is an dict with a list as value. The first item in the list is
        # the responding lineedit.

        self.pcrasterToolsDict = {"aguila": [self.lineEditAguila],
                                  "mapedit": [self.lineEditMapEdit]}        

        for name in self.pcrasterToolsDict:
            path = qt_to_str(Settings().read(str(name + "_path"), "NO_PATH_NO"))
            if os.path.exists(str(path)):
                self.pcrasterToolsDict[name][0].setText(path)
            else:
                self.pcrasterToolsDict[name][0].setPlaceholderText("please select {0} executable".format(name))
        
        validPName = QRegExpValidator(QRegExp("([A-Za-z0-9 _-])+"), self.lineEditProjectPath)
        self.lineEditProjectName.setValidator(validPName)
        self.lineEditProjectPath.setEnabled(False)
        for lineEdit in self.scenarioLElist:
            validScenario = QRegExpValidator(QRegExp("([A-Za-z0-9 _-])+"),
                                    self.wizardPageScenario)
            lineEdit.setValidator(validScenario)
            lineEdit.textEdited.connect(self.updateScenarioLineEdits)
            lineEdit.textEdited.connect(self.compareScenarioNames)
            
        self.lineEditProjectName.textEdited.connect(self.changeProjectFolderName)

        self.pushButtonChange.clicked.connect(self.projectFolderChanged)
        self.pushButtonBrowsInput.clicked.connect(self.browseInputFolder)
        self.pushButtonPCRaster.clicked.connect(self.browsePCRaster)
        self.pushButtonAguila.clicked.connect(self.browseAguila)
        self.pushButtonMapEdit.clicked.connect(self.browseMapedit)
        self.button(QWizard.FinishButton).clicked.connect(self.beforeFinish)
        
        self.currentIdChanged.connect(self.checkId)
        '''
        Constructor
        '''
     
    def beforeFinish(self):
        self._profil.setToolPaths(self.pcrasterToolsDict)
        
        Settings().write("pcraster_folder_path", self.lineEditPCRaster.text())
        
        for name in self.pcrasterToolsDict:
            Settings().write(str(name + "_path"), self.pcrasterToolsDict[name][0].text())
        
        self.accept()
         
    def fillPPath_PNameLineEdit(self, path):
        self.lineEditProjectPath.setText(path)
        if len(QDir(path).entryInfoList(QDir.NoSymLinks | QDir.NoDotAndDotDot)) == 0:
            self.lineEditProjectName.setText(QFileInfo(path).baseName())
        else:
            self.lineEditProjectName.setText("New Project")
            self.lineEditProjectName.selectAll()        
            self.lineEditProjectName.setFocus()
            
        self.lineEditProjectPath.setEnabled(False)
        self.lineEditInputFolder.setEnabled(False)
        
    def searchPCRaster(self):
        # check settings first
        saved_path = qt_to_str(Settings().read("pcraster_folder_path", "NO_PATH_NO"))
        self.fillPCRasterUtilityPaths(saved_path)
        foundFlag = False
        pcrasterPath = None
        for s in QProcess().systemEnvironment():
            s = qt_to_str(s)
            if s.startswith("PATH"):
                path_dirs = s.split(";")
                for path in path_dirs:
                    if "pcraster" in path.lower():
                        if QDir(path).exists():
                            pcrasterPath = path
                            pcrasterPath = pcrasterPath.replace("/bin", "")
                            pcrasterPath = pcrasterPath.replace("\\bin", "")
                            self.lineEditPCRaster.setText(pcrasterPath)
                            foundFlag = True
                            break
                break
            
        if foundFlag:
            self.fillPCRasterUtilityPaths(pcrasterPath)
            
    def browsePCRaster(self):
        path = self.browseFolderDialog("/")
        self.lineEditPCRaster.setText(path)
        self.fillPCRasterUtilityPaths(path)
    
    def fillPCRasterUtilityPaths(self, path):

        for name in self.pcrasterToolsDict:
            tool_path = qt_to_str(Settings().read(str(name + "_path"), "NO_PATH_NO"))
            if QFile(tool_path).exists():
                self.pcrasterToolsDict[name][0].setText(tool_path)
            else:
                exe = name
                if os.name == 'nt':
                    exe += '.exe'
                full_exe = os.path.normpath(os.path.join(str(path), 'bin', exe))

                if os.path.exists(path) and os.path.exists(full_exe):
                    self.pcrasterToolsDict[name][0].setText("{0}".format(full_exe))
                else:
                    self.pcrasterToolsDict[name][0].setPlaceholderText("please select: {0} executable".format(name))


    def checkId(self, id):
        if id == 3:
            self.searchPCRaster()
            
    def browseAguila(self):
        filter = "aguila"
        path = self.browseFile(filter + ('.exe' if os.name=='nt' else ''))
        if len(path) > 0:
            self.lineEditAguila.setText(path)
            self.pcrasterToolsDict[filter][0].setText(path)
    
    def browseMapedit(self):
        filter = "mapedit"
        path = self.browseFile(filter + ('.exe' if os.name=='nt' else ''))
        if len(path) > 0:
            self.lineEditMapEdit.setText(path)
            self.pcrasterToolsDict[filter][0].setText(path)
            
    def browseFile(self, filter, startPath = "/"):
        path = ""
        if os.name == 'nt':
            filter_string = 'Executable Files (*.exe)'
        else:
            filter_string = "Executable Files (*)"
        path = QFileDialog.getOpenFileName(self,
                                        "Select %s executable" % filter, 
                                        startPath,
                                        filter_string)
        return path[0]
        
    def compareScenarioNames(self, text):
        textList = []
        for lineEdit in self.scenarioLElist:
            if len(lineEdit.text()) > 0:
                textList.append(lineEdit.text())
            lineEdit.setStyleSheet(QLineEdit().styleSheet())
            
        if len(textList) != len(set(textList)):
            self.sender().setStyleSheet(Styles().lineEditRed)
            self.button(QWizard.NextButton).setEnabled(False)
        else:
            self.sender().setStyleSheet(QLineEdit().styleSheet())
            self.button(QWizard.NextButton).setEnabled(True)
    
    def updateScenarioLineEdits(self, text):
        index = self.scenarioLElist.index(self.sender())
        if index + 1 < len(self.scenarioLElist):
            if len(text) > 0:
                self.scenarioLElist[index + 1].setEnabled(True)
            else:
                self.scenarioLElist[index + 1].setEnabled(False)
                                    
    def browseInputFolder(self):
        path = self.browseFolderDialog(self.lineEditProjectPath.text())
        self.lineEditInputFolder.setText(path)

    def browseFolderDialog(self, startPath="/home"):
        options = QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        newPath = QFileDialog.getExistingDirectory(self,
                                                   QApplication.translate("Open Directory", "Open Directory"),
                                                   startPath,
                                                 options=options);
        
        return newPath

    def extractProjectName(self):
        self.lineEditProjectName.setText(QFileInfo(self.lineEditProjectPath.text()).baseName())
         
    def changeProjectFolderName(self, newBaseName):
        if self.currentId() == 0:
            path = QFileInfo(self.lineEditProjectPath.text()).absolutePath()
            if len(self.lineEditProjectName.text()) > 0:
                self.button(QWizard.NextButton).setEnabled(True)
                self.lineEditProjectPath.setText(path + "/" + newBaseName)
                self._profil.setCurrentProfilePath(path + "/" + newBaseName)
            else:
                self.button(QWizard.NextButton).setEnabled(False)
                self.lineEditProjectPath.setText(path + "/")
                self._profil.setCurrentProfilePath(path + "/")
                self.lineEditProjectName.setText("New Project")
                self.lineEditProjectName.selectAll()        
                self.lineEditProjectName.setFocus()

    def projectFolderChanged(self):
        newPath = QFileDialog.getExistingDirectory(self,
                                                   QApplication.translate("Open Directory", "Open Directory"),
                                                   "/home",
                                                   QFileDialog.ShowDirsOnly |QFileDialog.DontResolveSymlinks)
        if len(newPath) > 0:
            self.lineEditProjectPath.setText(newPath + "/")
            self._profil.setCurrentProfilePath(newPath + "/")
            self.lineEditProjectName.setText("New Project")
            self.lineEditProjectName.selectAll()        
            self.lineEditProjectName.setFocus()
            self.button(QWizard.NextButton).setEnabled(False)