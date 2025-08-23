'''
Created on 22.02.2010

@author: jequit
'''
from __future__ import unicode_literals

from pathlib import Path

from PyQt5.QtWidgets import QDialog, QApplication, QDialogButtonBox, QInputDialog, QLineEdit, QFileDialog, QMessageBox, QWidget
from PyQt5.QtCore import QDir, QFile, pyqtSlot
from src.core.utils import qt_to_bool, qt_to_str

from src.core.Profil import Profil
from src.configuration.SaveSettings import Settings
from src.core.DebugOutput import DebugAndLog 
import src.globals as GLOBAL_VAR

import os
from src.wizards.CreateProfileWizard import CreateProfileWizard
from . import ui_ProfileDialog

class ProfileDialog(QDialog, ui_ProfileDialog.Ui_Dialog):
    '''
    classdocs
    '''
    def __init__(self, profil, parent = None):
        '''
        Constructor
        '''
        super(ProfileDialog, self).__init__(parent)
        self.setupUi(self)
        self._profil = profil
        self.projectPath.setDisabled(True)
        self.pushButtonOk.setEnabled(False)
        self.setWindowTitle(QApplication.translate("Select Project Directory", "Select Project Directory"))
        self.setModal(True)
        self.pushButtonSelect.released.connect(self.selectDir)
        self.pushButtonCreate.released.connect(self.createNewProfile)
        self.pushButtonCancel.released.connect(self.reject)
        self.pushButtonOk.released.connect(self.accept)
        checkState = 0
             
        if qt_to_bool(Settings().read("show_select_profile", "True")):
            checkState = 2
        
        self.checkBox.setCheckState(checkState)
        self.checkBox.clicked.connect(self.dontShow)
        
        if not self.checkPath(qt_to_str(Settings().read("profile_path", ""))):
            Settings().write("show_select_profile", "True")
    
    def dontShow(self, value):
        if value:
            Settings().write("show_select_profile", "True")
        else:
            Settings().write("show_select_profile", "False")

    def createNewProfile(self):
        wizard = CreateProfileWizard(self._profil, self)
        if not wizard.exec_():
            return self.done(2)
        
    ### Profile path
        ok, error = self._profil.createNewProfile(wizard.lineEditProjectName.text().strip(), wizard.lineEditInputFolder.text())
        for scenario in wizard.scenarioLElist:
            if len(scenario.text()) > 0:
                self._profil.createNewScenario(scenario.text().strip())
        if ok:
            self._profil.isNew = True
            self.accept()
            
        else:
            QMessageBox().warning(self, "Error", str(error))
            self.reject()
            
    def checkPath(self, path):
        self.projectPath.setText(path)
        if self._profil.checkCurrentPath(path):
            self.pushButtonOk.setEnabled(True)
            self.pushButtonOk.setDefault(True)
            return True

        else:
            self.pushButtonOk.setEnabled(False)
            self.pushButtonSelect.setAutoDefault(True)
            self.pushButtonSelect.setDefault(True)
            return False 

    @pyqtSlot()
    def selectDir(self):
        last_dir = self.projectPath.text()
        if len(last_dir) > 0:
            path = Path(last_dir)
            last_dir = str(path.parent)
        else:
            path = str(Path.home())

        path = QFileDialog.getExistingDirectory(self,
                                                QApplication.translate("Open Directory", "Open Directory"),
                                                last_dir,
                                                QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks)
        if len(path) > 0:
            self.checkPath(path)
