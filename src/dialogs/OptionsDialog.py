from __future__ import unicode_literals
'''
Created on 11 Dec 2018

@author: biwillia
'''
from PyQt5.QtWidgets import QWizard, QFileDialog, QApplication, QLineEdit, QDialog, QMessageBox
from PyQt5.QtCore import QRegExp, QDir, QFile
from PyQt5.Qt import Qt

import src.globals as GLOBAL_VAR
from src.configuration.SaveSettings import Settings
from src.styles.TabStyle import Styles
from src.core.utils import qt_to_str

from . ui_OptionsDialog import Ui_OptionsDialog

import os.path

class OptionsDialog(QDialog):

    def __init__(self):

        QDialog.__init__(self)
        self.ui = Ui_OptionsDialog()
        self.ui.setupUi(self)

        #self.ui.buttonBox.accepted.connect(self.accept)
        #self.ui.buttonBox.rejected.connect(self.reject)
        self.ui.pcraster_folder_path_browse.clicked.connect(self.handle_pcraster_folder_path_browse_clicked)
        self.ui.pcraster_folder_path.textChanged.connect(self.handle_pcraster_folder_path_text_changed)
        self.ui.aguila_path_browse.clicked.connect(self.handle_aguila_path_browse_clicked)
        self.ui.mapedit_path_browse.clicked.connect(self.handle_mapedit_path_browse_clicked)

        self.ui.mpmas_folder_path_browse.clicked.connect(self.handle_mpmas_folder_path_browse_clicked)
        self.ui.mpmas_run_command_browse.clicked.connect(self.handle_mpmas_run_command_browse_clicked)
        self.load_settings()


    # -- PCRaster page ----------------------------------------------

    def handle_pcraster_folder_path_browse_clicked(self):
        current_path = str(self.ui.pcraster_folder_path.text())
        parent_path = os.path.dirname(current_path)

        path = QFileDialog.getExistingDirectory(self,
                                                'PCRaster Folder Path',
                                                parent_path,
                                                QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks)
        if path == '':
            return

        self.ui.pcraster_folder_path.setText(path)

    def handle_pcraster_folder_path_text_changed(self):
        pcraster_path = str(self.ui.pcraster_folder_path.text())

        aguila = os.path.join(pcraster_path, 'bin', 'aguila.exe')
        if os.path.isfile(aguila):
            self.ui.aguila_path.setText(aguila)
        else:
            aguila = os.path.join(pcraster_path, 'aguila.exe')
            if os.path.isfile(aguila):
                self.ui.aguila_path.setText(aguila)
            else:
                self.ui.aguila_path.setText('')
                self.ui.aguila_path.setPlaceholderText('Please specify the location of aguila.exe')

        mapedit = os.path.join(pcraster_path, 'bin', 'mapedit.exe')
        if os.path.isfile(mapedit):
            self.ui.mapedit_path.setText(mapedit)
        else:
            mapedit = os.path.join(pcraster_path, 'mapedit.exe')
            if os.path.isfile(mapedit):
                self.ui.mapedit_path.setText(mapedit)
            else:
                self.ui.mapedit_path.setText('')
                self.ui.mapedit_path.setPlaceholderText('Please specify the location of mapedit.exe')

    def browseExe(self, title, start_path):
        path = QFileDialog.getOpenFileName(self,
                                            title, 
                                            start_path,
                                            "Executable Files (*.exe)")
        return path[0]

    def handle_aguila_path_browse_clicked(self):
        current_path = str(self.ui.aguila_path.text())
        parent_path = os.path.dirname(current_path)

        path = self.browseExe('Aguila.exe location', parent_path)
        if path == '':
            return

        self.ui.aguila_path.setText(path)

    def handle_mapedit_path_browse_clicked(self):
        current_path = str(self.ui.mapedit_path.text())
        parent_path = os.path.dirname(current_path)

        path = self.browseExe('Mapedit.exe location', parent_path)
        if path == '':
            return

        self.ui.mapedit_path.setText(path)
    
    def save_pcraster_settings(self):
        Settings().write('pcraster_folder_path', self.ui.pcraster_folder_path.text())
        Settings().write('aguila_path', self.ui.aguila_path.text())
        Settings().write('mapedit_path', self.ui.mapedit_path.text())

    def load_pcraster_settings(self):
        self.ui.pcraster_folder_path.setText(qt_to_str(Settings().read('pcraster_folder_path', '')))
        self.ui.aguila_path.setText(qt_to_str(Settings().read('aguila_path', '')))
        self.ui.mapedit_path.setText(qt_to_str(Settings().read('mapedit_path', '')))


    # -- MPMAS page -------------------------------------------------

    def handle_mpmas_folder_path_browse_clicked(self):
        current_path = str(self.ui.mpmas_folder_path.text())
        parent_path = os.path.dirname(current_path)

        path = QFileDialog.getExistingDirectory(self,
                                                'MPMAS Folder Path',
                                                parent_path,
                                                QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks)
        if path == '':
            return

        self.ui.mpmas_folder_path.setText(path)

    def handle_mpmas_run_command_browse_clicked(self):
        parent_path = str(self.ui.mpmas_folder_path.text())

        path = QFileDialog.getOpenFileName(self,
                                           'MPMAS Run Command', 
                                           parent_path,
                                           "Executable Files (*.exe *.bat *.sh)")
        if path[0] == '':
            return

        self.ui.mpmas_run_command.setText(path[0])

    def save_mpmas_settings(self):
        Settings().write('mpmas_folder_path', self.ui.mpmas_folder_path.text())
        Settings().write('mpmas_run_command', self.ui.mpmas_run_command.text())

    def load_mpmas_settings(self):
        self.ui.mpmas_folder_path.setText(qt_to_str(Settings().read('mpmas_folder_path', '')))
        self.ui.mpmas_run_command.setText(qt_to_str(Settings().read('mpmas_run_command', '')))

    def load_settings(self):
        self.load_pcraster_settings()
        self.load_mpmas_settings()

    def save_settings(self):
        self.save_pcraster_settings()
        self.save_mpmas_settings()
        
    def accept(self):
        self.save_settings()
        super(OptionsDialog, self).accept()

    def reject(self):
        super(OptionsDialog, self).reject()

