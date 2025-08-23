'''
Created on 29 Aug 2012

@author: jesko
'''

from PyQt5.QtWidgets import QDialog
from PyQt5.QtGui import QCloseEvent
import smtplib
import base64
import socket
from . import ui_MailSettingsDialog
from src.core.utils import qt_to_bool

class MailSettingsDialog(QDialog, ui_MailSettingsDialog.Ui_Dialog):
    '''
    classdocs
    '''


    def __init__(self, scenarioMailing, parent=None):
        '''
        Constructor
        '''
        super(MailSettingsDialog, self).__init__(parent)
        self.setupUi(self)
        self.scenarioMailing = scenarioMailing
        self.insertValues()
        self.lineEditSMTPServer.editingFinished.connect(self.setValues)
        self.lineEditUserName.editingFinished.connect(self.setValues)
        self.lineEditUserPassword.editingFinished.connect(self.setValues)
        self.lineEditUserEmailAddress.editingFinished.connect(self.setValues)
        self.checkBox.clicked.connect(self.setValues)
        self.pushButton.clicked.connect(self.checkMailSettings)
    
    def insertValues(self):
        self.lineEditUserName.setText(self.scenarioMailing.getUserName())
        self.lineEditUserPassword.setText(self.scenarioMailing.getUserPassword())
        self.lineEditSMTPServer.setText(self.scenarioMailing.getUsersSmtpServer())
        self.lineEditUserEmailAddress.setText(self.scenarioMailing.getUserEmailAdress())
        self.checkBox.setChecked(qt_to_bool(self.scenarioMailing.getUserPasswordFlag()))
        
    def setValues(self):
        self.scenarioMailing.setUserName(self.lineEditUserName.text())            
        self.scenarioMailing.setUserPassword(self.lineEditUserPassword.text())
        self.scenarioMailing.setUserPasswordFlag(self.checkBox.isChecked())
        self.scenarioMailing.setUsersSmtpServer(self.lineEditSMTPServer.text())
        self.scenarioMailing.setUserEmailAddress(self.lineEditUserEmailAddress.text())

        
    def checkMailSettings(self):
        try:
            server = smtplib.SMTP_SSL(str(self.lineEditSMTPServer.text()))
            server.login(str(self.lineEditUserName.text()), str(self.lineEditUserPassword.text()))   #MTP.login(user, password)
            output = "<font color='green'>{0}</font>".format(server.quit())
        except (socket.error, smtplib.SMTPAuthenticationError, socket.gaierror) as e:
            output = "<font color='red'>{0} {1}</font>".format("Failed!", str(e))
        self.labelTestServer.setText(str(output))

    def closeEvent(self, event):
        self.setValues()
        self.scenarioMailing.saveMailSettings()
        event.accept()

    def done(self, i):
#         print("it is done..")
        self.setValues()
        self.scenarioMailing.saveMailSettings()
        self.close()        



        
