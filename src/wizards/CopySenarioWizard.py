from __future__ import unicode_literals
'''
Created on 07.11.2010

@author: jequit
'''
from PyQt5.QtWidgets import QWizard, QFileDialog, QApplication, QLineEdit
from PyQt5.QtCore import QRegExp, QDir, QFile
from PyQt5.QtGui import QRegExpValidator
from PyQt5.Qt import Qt

import src.globals as GLOBAL_VAR
from src.styles.TabStyle import Styles

from . import ui_CopySenarioWizard

class CopySenarioWizard(QWizard, ui_CopySenarioWizard.Ui_CopySenarioWizard):
    '''
    classdocs
    '''


    def __init__(self, profil, currentProfilePath, parent=None):
        '''
        Constructor
        '''
        super(CopySenarioWizard, self).__init__()
        self.setupUi(self)
        self.startPath = currentProfilePath
        self.lineEditSourcePath.setEnabled(False)
        
        self.wizardPageSource.registerField(u"source*", self.lineEditSourcePath)
        self.wizardPageNewName.registerField(u"newName*", self.lineEditNewName)
        
        validName = QRegExpValidator(QRegExp("([A-Za-z0-9 _-])+"), self.lineEditNewName)
        self.lineEditNewName.setValidator(validName)
        self.pushButtonBrowse.clicked.connect(self.browsePath)
        
    def browsePath(self):
        self.lineEditSourcePath.setStyleSheet(QLineEdit().styleSheet())
        self.labelError.setText("")
        path, ok = self.browseFolderDialog()
        self.lineEditSourcePath.setText(path)
        if not ok:
            self.lineEditSourcePath.setStyleSheet(Styles().lineEditRed)
            self.labelError.setText("""This path doesn't contain a scenario folder.
The folder must contain:
settings.xml
maps, and defaults
""")
            self.button(QWizard.NextButton).setEnabled(False)
        else:
            self.button(QWizard.NextButton).setEnabled(True)
                
    
    def browseFolderDialog(self):
        newPath =""
        options = QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        newPath = QFileDialog.getExistingDirectory(self,
                                                   QApplication.translate("Open Directory", "Open Directory"),
                                                   self.startPath,
                                                   options=options);
        
#         fileDialog = QFileDialog(self, Qt.Dialog)
#         fileDialog.setFileMode(QFileDialog.Directory)
#         newPath = fileDialog.getExistingDirectory(self,
#                                         QApplication.translate("Open Directory", "Open Directory", None, QApplication.UnicodeUTF8),
#                                         self.startPath,
#                                         QFileDialog.DontResolveSymlinks)
        
        # check if newPath == ScenarioDir
        
        ok = self.checkPath(newPath)
        return (newPath, ok)  
    
    def checkPath(self, newPath):
        if QDir(newPath + "/" + GLOBAL_VAR.SCENARIO_MAP_FOLDER).exists() and QFile(newPath + "/" + GLOBAL_VAR.SCENARIO_SETTING_FILE):
            if len(QDir(newPath + "/" + GLOBAL_VAR.SCENARIO_MAP_FOLDER).entryInfoList(["*.map", "*land", "*soil"])) > 0:
                return True
        else:
            return False
