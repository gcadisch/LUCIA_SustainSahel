'''
Created on 28 Aug 2012

@author: jesko
'''

import src.globals as GLOBAL_VAR
from src.configuration.SaveSettings import Settings
from PyQt5.QtCore import QByteArray, QThread, pyqtSignal, pyqtSlot, QObject, QFileInfo, QSettings
from PyQt5.QtWidgets import QDialog, QMainWindow, QMessageBox, QProgressBar, QLabel
from PyQt5.QtGui import QColor
from PyQt5.Qt import Qt
from src.core.utils import qt_to_bool, qt_to_str

from smtplib import SMTPException
#from Qt import QObject
#from core.MainWindow import MainWindow
import shutil
import time
import uuid
import os
import sys
import smtplib
import base64
import socket
# For guessing MIME type based on file name extension
import mimetypes
from time import localtime 
from email import encoders
from email.message import Message
from email.mime.audio import MIMEAudio
from email.mime.base import MIMEBase
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email import utils
from email import iterators
from email import generator
import logging

import threading

from threading import Thread

import random

def initLogger():
#    rootLogger = logging.getLogger('')

    d = u"{0}".format(QFileInfo(QSettings(QSettings.IniFormat, QSettings.UserScope,GLOBAL_VAR.USER_SCOPER_NAME_FOR_SETTINGS, "LUCIA").fileName()).canonicalPath())
    LOG_FILENAME = u"{0}".format(os.path.join(d, u"lucia_gui.log"))

    logging.basicConfig(level=logging.DEBUG,
                    format='%(asctime)s %(name)-12s %(levelname)-8s %(message)s',
                    datefmt='%d-%m-%Y %H:%M:%S',
                    filename=LOG_FILENAME,
                    filemode='a')

    logging.getLogger('ROOT_LOG')


def sendMailInExtraThread(args):
    if len(args) == 6:
        logging.getLogger('ROOT_LOG').info("in sendMailInExtraThread {0}".format(len(args)))
        userAdress =            args[0]
        newUuid =               args[1]
        attachmentFileName =    args[2]
        userName =              args[3]
        userPassword =          args[4]
        smtpServer =            args[5]
    else:
        logging.getLogger('ROOT_LOG').info("in sendMailInExtraThread return ... {0}".format(len(args)))
        return
    
    outer = MIMEMultipart()
    outer['Subject'] = "Lucia UI - from {0}-{1}".format(userAdress, newUuid)
    outer['To'] =  GLOBAL_VAR.MAILING_ADDRESS_FOR_PCRASTER_SERVICE
    outer['From'] = userAdress
    outer['Date'] = utils.formatdate() 
    outer.preamble = 'You will not see this in a MIME-aware mail reader.\n'


    file = attachmentFileName
    try:
        finalZipFolderName = "{0}{1}.{2}".format(newUuid, userAdress, GLOBAL_VAR.SCENARIO_FILE_NAME_EXTENSION)
        finalZipFolderName = os.path.join(os.path.dirname(u"{0}".format(file)), finalZipFolderName)
        logging.getLogger('ROOT_LOG').info(u"copy from {0} -- to -- {1}".format(file,finalZipFolderName ))
        shutil.move(u"{0}".format(file),u"{0}".format(finalZipFolderName) )
        
        logging.getLogger('ROOT_LOG').info(u"finished copying from {0} -- to -- {1}".format(file,finalZipFolderName ))
        
    except(WindowsError, IOError, shutil.Error) as why:
        logging.getLogger('ROOT_LOG').info(u"exception {0}".format(str(why)))
        
        return
    filename = os.path.basename(u"{0}".format(finalZipFolderName) )
    path = u"{0}".format(finalZipFolderName) 
    
    if not u"{0}".format(finalZipFolderName).endswith(GLOBAL_VAR.SCENARIO_FILE_NAME_EXTENSION) or not os.path.isfile(path):
        logging.getLogger('ROOT_LOG').info("ERROR IN Scenario Mailing")
        
    # Guess the content type based on the file's extension.  Encoding
    # will be ignored, although we should check for simple things like
    # gzip'd or compressed files.
    ctype, encoding = mimetypes.guess_type(path)
    if ctype is None or encoding is not None:
        # No guess could be made, or the file is encoded (compressed), so
        # use a generic bag-of-bits type.
        ctype = 'application/octet-stream'
    maintype, subtype = ctype.split('/', 1)
    if maintype == 'text':
        fp = open(path)
        # Note: we should handle calculating the charset
        msg = MIMEText(fp.read(), _subtype=subtype)
        fp.close()
    elif maintype == 'image':
        fp = open(path, 'rb')
        msg = MIMEImage(fp.read(), _subtype=subtype)
        fp.close()
    elif maintype == 'audio':
        fp = open(path, 'rb')
        msg = MIMEAudio(fp.read(), _subtype=subtype)
        fp.close()
    else:
        fp = open(path, 'rb')
        msg = MIMEBase(maintype, subtype)
        msg.set_payload(fp.read())
        fp.close()
        # Encode the payload using Base64
        encoders.encode_base64(msg)
    # Set the filename parameter
    msg.add_header('Content-Disposition', 'attachment', filename=os.path.basename(str(filename)))
    outer.attach(msg)
        
    # Now send or store the message
    try:
        composed = outer.as_string()
        server = smtplib.SMTP_SSL(smtpServer)
        server.login(userName, userPassword)   #MTP.login(user, password)
#        server.set_debuglevel(1)
        logging.getLogger('ROOT_LOG').info("Now send or store the message to: {0} -- {1}".format(userAdress, str(GLOBAL_VAR.MAILING_ADDRESS_FOR_PCRASTER_SERVICE)))
        server.sendmail(userAdress, str(GLOBAL_VAR.MAILING_ADDRESS_FOR_PCRASTER_SERVICE), composed)
        logging.getLogger('ROOT_LOG').info("server.quit()")
        returnFromServer =  server.quit()
        logging.getLogger('ROOT_LOG').info("in returnFromServer: {0}".format(returnFromServer))
        logging.getLogger('ROOT_LOG').info("try to remove file {0}".format(finalZipFolderName))
        os.remove(finalZipFolderName)
    except() as why:
        logging.getLogger('ROOT_LOG').info("exception {0}".format(str(why)))
        
    logging.getLogger('ROOT_LOG').info("done")

    


#class SeparateThread(threading.Thread):
#    def __init__(self, command):
#        threading.Thread.__init__(self)
#        self.command = command
#
#    def run(self):
#        self.command()
        
        
class SendMailThread(QThread):

    def __init__(self, arguments):
        super(SendMailThread, self).__init__()
        self.arguments = arguments

    def run(self):
        sendMailInExtraThread(self.arguments)
    
        
class ScenarioMailing(object):
    '''
    classdocs
    '''


    def __init__(self):
        '''
        Constructor
        '''
        initLogger()
        logging.getLogger('ROOT_LOG').info("def __init__(self):")
        self.flagSavePassword = False
        self.sendMailJobsAndProgressBars = {}
        self.myLabel = QLabel()
        self.myLabel.setText("Outgoing scenario mail(s):")
        
        
        self.restore()
    
    def restore(self):
        # TODO for python3
        self.password = ''
        #self.password = QByteArray().fromBase64(Settings().read("user_password:").toByteArray())
        self.setUserPassword(qt_to_str(self.password))
        self.setUserPasswordFlag(qt_to_bool(Settings().read("save_user_password:")))
        self.setUserName(qt_to_str(Settings().read("user_name:")))
        self.setUsersSmtpServer(qt_to_str(Settings().read("smtp_server:")))
        self.setUserEmailAddress(qt_to_str(Settings().read("user_address:")))
     
    # smtp server
    def setUsersSmtpServer(self, smtpServer):
        self.usersSmtpServer = smtpServer

    def getUsersSmtpServer(self):
        return self.usersSmtpServer

    # user name
    def setUserName(self, userName):
        self.userName = userName
        
    def getUserName(self):
        return self.userName

    # password
    def setUserPassword(self, password):
        self.password = password
    
    def getUserPassword(self):
        return self.password
    
    # save password flag 
    def setUserPasswordFlag(self, flag):
        self.flagSavePassword = flag
        
    def getUserPasswordFlag(self):
        return self.flagSavePassword
    
    def clearEmailPasswordBeforeClosingLucia(self):
        if (not self.flagSavePassword):
            Settings().write("user_password:", "")
            
    
    # user email
    def getUserEmailAdress(self):
        return self.userEmailAdress
      
    def setUserEmailAddress(self, emailAdress):
        self.userEmailAdress = emailAdress

    def checkMailSettings(self):
        returnVal = True
        try:
            server = smtplib.SMTP_SSL(str(self.usersSmtpServer))
            server.login(str(self.userName), str(self.password))   #MTP.login(user, password)
            logging.getLogger('ROOT_LOG').info("checkMailSettings")
        except (socket.error, socket.gaierror, smtplib.SMTPAuthenticationError, smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError, smtplib.SMTPException) as e:
            logging.getLogger('ROOT_LOG').exception(e)
            returnVal = False
        return returnVal
   
    def get_a_Uuid(self):
        return str(uuid.uuid4().hex)
    
    #send mail finished
    @pyqtSlot()
    def emailSend(self):
        jobList = []
        for job in self.sendMailJobsAndProgressBars.iterkeys():
            if not job.isRunning ():
                self.sendMailJobsAndProgressBars[job][0].hide()
                self.sendMailJobsAndProgressBars[job][1].hide()
                jobList.append(job)
        
        for j in jobList:
            self.sendMailJobsAndProgressBars.pop(j)
        if len(self.sendMailJobsAndProgressBars) == 0:
            self.myLabel.hide()
                    
        
    def sendMailToServer(self, attachmentList, parent, scenario_name):
        logging.getLogger('ROOT_LOG').info("def sendMail(self, attachmentList):")
        returnVal = False
        if(self.checkMailSettings() and (len(attachmentList) > 0)):
            userAdress = str(self.userEmailAdress)
            newUuid = self.get_a_Uuid()
            attachmentFileName = attachmentList[0]
            userName = str(self.userName)
            password = str(self.password)
            smtpServer = str(self.getUsersSmtpServer())
            logging.getLogger('ROOT_LOG').info("send now")
            _sendMailThread = SendMailThread((userAdress,newUuid,attachmentFileName,userName,password,smtpServer))   
#            _sendMailThread.finished.connect(parent.emailSend)
            _sendMailThread.finished.connect(self.emailSend)
#            _sendMailThread.finished.connect(self.hideProgressbar)
            self.sendMailJobsAndProgressBars[_sendMailThread] = self.createProgressbar(parent, scenario_name)
            _sendMailThread.start()

            returnVal = True
        return returnVal
        
    #save mail settings
    def saveMailSettings(self):
        Settings().write("user_address:", self.userEmailAdress)
        Settings().write("save_user_password:", self.flagSavePassword)
        if (self.flagSavePassword):
            Settings().write("user_password:", self.password.toAscii().toBase64())
        Settings().write("user_name:", self.userName)
        
        Settings().write("smtp_server:", self.usersSmtpServer)
    
#    @pyqtSlot()    
#    def hideProgressbar(self):
#        pass
#        print("ASDDASDASDASDAS")
##        self.mailProgressBar.hide()
        
        
    def createProgressbar(self, parent, scenario_name="Mail"):
        
        color = QColor(random.randrange(0, 256,1), random.randrange(0, 256,1), random.randrange(0, 256,1));
        colorName = color.name()
        bar = QProgressBar(parent)
        ##FF8C00
        st =  "QProgressBar::chunk {{ background-color: {0} ; }};".format(str(colorName))
#                       "QProgressBar {"
#                       "border: 1px solid grey;"
#                       "border-radius: 2px;"
#                       "text-align: center;"
#                       "background: #eeeeee;"
#                       "};")
                     
        bar.setStyleSheet(st)
        bar.setAlignment(Qt.AlignHCenter)
        
        bar.setRange(0, 0)
        bar.show()
        
        x = parent.pos().x()
        x = random.randrange(0, 256,1)
        bar.move((x + (parent.size().width () / 2)), (parent.pos().y() + (parent.size().height() / 2)))
        
        row = len(self.sendMailJobsAndProgressBars)
        if row == 0:
            parent.statusBarLayout.addWidget(self.myLabel,row, 4)
            self.myLabel.show()
        row +=1
        label = QLabel(parent)
        label.setText("Sending scenario: {0}".format(scenario_name))
        parent.statusBarLayout.addWidget(label,row, 4)
        parent.statusBarLayout.addWidget(bar,row, 5)
        
        return [bar, label]
        
    