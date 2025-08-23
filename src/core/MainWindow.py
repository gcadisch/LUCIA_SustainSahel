# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import os
import subprocess
import shutil
import pickle
import sys

if sys.version_info < (3, 0):
    from urllib import urlopen
else:
    from urllib.request import urlopen

unicode = unicode if sys.version_info < (3, 0) else __import__("builtins").str

from PyQt5.QtCore import (QFile, QDir, QPoint, QSize, QTime, QTimer, QProcess)
from PyQt5.QtWidgets import (QApplication, QMainWindow, QLineEdit,
                         QAction, QMenu, QInputDialog,
                         QMessageBox, QTreeWidgetItem, QSplitter,
                         QTreeWidget, QWidget, QTabWidget, QLabel,
                         QSizePolicy, QProgressBar,
                         QGridLayout, QPushButton,
                         QDialog, QFrame)
from PyQt5.QtGui import QFont, QCursor
from PyQt5.Qt import Qt
from src.core.utils import qt_to_int, qt_to_str, qt_to_bool, open_explorer

import src.core.CopyDelete as CopyDirs
from src.configuration.SaveSettings import Settings
from src.tabs.ManagementTab import Management
from src.tabs.SoilTab import SoilTab
from src.tabs.SoilNewTab import SoilNewTab
from src.tabs.WeatherTab import WeatherTab
from src.tabs.LanduseTab import LanduseTab
from src.tabs.SuccessionTab import SuccessionTab
from src.tabs.LUSOMTab import LUSOMTab
from src.tabs.AssimilatesTab import AssimilatesTab
from src.tabs.NPKTab import NPKTab
from src.tabs.MapTab import MapTab
from src.tabs.LandcoverTab import LandcoverTab
from src.tabs.PriorityTab import PriorityTab
from src.tabs.BurnTab import BurnTab
from src.tabs.FertiliserTab import FertiliserTab
from src.tabs.ManureTab import ManureTab
from src.tabs.RubberTab import RubberTab
from src.tabs.SomTab import SomTab
from src.tabs.PlantQualityTab import PlantQualityTab
from src.tabs.PlantImpactTab import PlantImpactTab
from src.tabs.LitterInitTab import LitterInitTab
from src.tabs.IrrigationTab import IrrigationTab
from src.tabs.RunSpecificTab import RunSpecificTab
from src.tabs.OutputTab import OutputTab
from src.tabs.SensitivityTab import SensitivityTab
from src.tabs.McTab import McTab
from src.tabs.FitCDFTab import FitCDFTab
from src.tabs.IntercropTab import IntercropTab

from src.tabs.ModulesTab import ModulesTab

from src.tabs.LutGenExpansion import LutGenExpansion
from src.tabs.LutGenSoils import LutGenSoils
from src.tabs.LutGenCrops import LutGenCrops

from src.tabs.ChoiceHoushold import ChoiceHoushold
from src.tabs.ChoiceSuit import ChoiceSuit
from src.tabs.ChoiceWeighting import ChoiceWeighting
from src.tabs.ChoiceGeneral import ChoiceGeneral
from src.tabs.ChoiceChoice import ChoiceChoice

from src.tabs.ChoiceMain import ChoiceMain
from src.tabs.LutGeneratorTab import LutGeneratorTab
from src.tabs.HarvestResiduesTab import HarvestResiduesTab
from src.tabs.GrasslandTab import GrasslandTab
from src.tabs.WeedsTab import WeedsTab
from src.tabs.PlantationTab import PlantationTab
from src.tabs.CanopyTab import CanopyTab
from src.tabs.PruningTab import PruningTab

from src.core.DebugOutput import DebugAndLog
from src.runModel.LuciaPCRPyModel import RunLuPyModel

from src.dialogs.CouplingDialog import CouplingDialog

from src.dialogs.NewScenarioDialog import NewScenarioDialog
from src.wizards.CopySenarioWizard import CopySenarioWizard
from src.core.ZipScenarioFolder import ZipScenarioFolder
from src.dialogs.MailSettingsDialog import MailSettingsDialog
from src.dialogs.AttachmentListDialog import AttachmentListDialog
from src.dialogs.OptionsDialog import OptionsDialog
from src.wizards.CreateProfileWizard import CreateProfileWizard
from src.lupy.lucia import getLuciaVersionNumber
import src.globals as GLOBAL_VAR
from src.core.ScenarioMailing import ScenarioMailing

BUILD_LOOKUPTABLES_WITH_HEADER = False

from . import ui_MainWindow


class MainWindow(QMainWindow, ui_MainWindow.Ui_MainWindow):

    def __init__(self, profile, parent=None):
        super(MainWindow, self).__init__(parent)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.quitApplication = False
        self.setupUi(self)
        self.profile = profile
        #self.showMaximized()

    def my_mainWindow_init_(self, splash):
        self.version_about_dialog = GLOBAL_VAR.LUCIA_GUI_VERSION
        if len(self.version_about_dialog.split(".")) == 4:
            self.versionGUI = "{0}.{1}.{2}".format(self.version_about_dialog.split(
                ".")[0], self.version_about_dialog.split(".")[1], self.version_about_dialog.split(".")[3])
        else:
            self.versionGUI = self.version_about_dialog
        self.versionLuciaPCR = self.getLuciaMasterVersionString()
        DebugAndLog.setFile(self.profile.getCurrentProfilePath() + u"/lucia.log")
        DebugAndLog.writeLog("Start MainWindow", __name__)
        self.windowTitle()
        self.setWindowTitle(
            "{0}- v{1}".format(self.windowTitle(), self.versionGUI))
        self.dirty = False
        self.treeWidgetItem = None  # this is used to change the ScenarioName
        self.oldScenarioName = None  # ------------ " ------------------------
        statusBarWidget = QWidget(self)
        self.statusBarLayout = QGridLayout(statusBarWidget)
        self.labelStatusBar = QLabel(self)
        self.labelWarningStatusBar = QLabel(self)
        self.labelWarningStatusBar.setText("")
        self.pushButtonOpenPath = QPushButton("Open path in explorer", self)
        self.pushButtonOpenPath.clicked.connect(self.openExplorer)
        self.statusBarLayout.addWidget(
            QLabel("Current working dir:", self), 0, 0)
        self.statusBarLayout.addWidget(self.labelStatusBar, 0, 1)
        self.statusBarLayout.addWidget(self.labelWarningStatusBar, 0, 5)
        self.line = QFrame(self)
        self.line.setFrameShape(QFrame.VLine)
        self.line.setFrameShadow(QFrame.Sunken)
        self.statusBarLayout.addWidget(self.line, 0, 2)
        self.statusBarLayout.addWidget(self.pushButtonOpenPath, 0, 3)
        self.statusbar.addWidget(statusBarWidget)
        self.statusbar.show()
        self.runModelList = []
        self.tabList = []
        self.scenarioList = []
        # the current ID (Scenario) of the tree widget
        self.currentTreeWidgetId = 0
        ####
        self.actionChangeScenarioName = QAction(u"Change scenario name:", self)
        self.actionChangeScenarioName.setDisabled(True)
        self.actionChangeScenarioName.setVisible(False)
        #####
        self.updateAction = self.menuBar().addAction(u"Update !!!")
        self.updateAction.setDisabled(True)
        self.updateAction.setVisible(False)

#         self.actionBack = QAction(u"Jump Back", self)

        self.actionJump_Back.setDisabled(True)
        self.actionJump_Back.setVisible(False)
        self.actionJump_Back.triggered.connect(self.goBack)
#         self.toolBar.addAction(self.actionJump_Back)

        self.lastTabindex = 1

        self.couplingDialog = None

        self.updateAction.triggered.connect(self.activateUpdateAction)

        #self.checkOnlineVersion()

        self.actionAddScenarioToAttachmentList = QAction(
            u"Send this scenario to the Lucia server\n(You will need internet connection)", self)
        self.attachmentListDialog = AttachmentListDialog(self)
        self.actionSwitch_watershed.setEnabled(True)

        self.currentScenarioDir = QDir()
        self.currentProfilePath = self.profile.getCurrentProfilePath()
        self.currentMapsPath = QDir()
        self.currentScenarioSettingsFile = None
        self.currentScenarioName = None
        self.createMainWindow()
        self.createTreeWidget()
        self.createTabWidget()
        self.initMailConfig()


        self.splitter.setSizes([150,500])

        # load all saved scenarios
        last_active_scenario = qt_to_int(Settings().read("last_active_scenario", 0))
        last_opened_item = qt_to_int(Settings().read("last_opened_item", 1))

        if self.loadScenarios(splash, last_active_scenario, last_opened_item):
            # position of the main window etc ... no scenarios etc ...
            self.restore()
        else:
            # this will terminate the GUI
            self.quitApplication = True
            return

        self.tabWidget.tabBar().hide()
        self.actionAbout_LUCIA.triggered.connect(self.aboutDialog)

        self.actionEmail_Settings.triggered.connect(
            self.mailSettingsOpenDialog)
        self.actionSend_added_scenarios.triggered.connect(
            self.sendScenariosViaMail)
        self.actionShow_added_scenarios.triggered.connect(
            self.showMailAttachmentList)

        self.actionShow_profile_dialog_at_startup.triggered.connect(
            self.showStartupDialog)

        self.actionSave.triggered.connect(self.saveCalledByAction)
        self.treeWidget.currentItemChanged.connect(self.showTab)
        self.actionNewScenario.triggered.connect(self.createNewScenario)
        self.actionExit.triggered.connect(self.close)
        self.actionCreate.triggered.connect(self.createOutputFilesAndPickleFile)
#       self.actionRun_PCRPyModel.triggered.connect(self.runPCR_Py_Model)
        self.actionRun_Model.triggered.connect(self.create_without_lut_heads)

        self.actionRun_Choice.triggered.connect(self.runChoice)
        self.actionRun_Choice.setVisible(False)
        self.actionRun_Coupled_Models.triggered.connect(self.runCoupledDialog)

        self.treeWidget.customContextMenuRequested.connect(self.showCustomContextMenu)
        self.actionChangeScenarioName.triggered.connect(self.changeScenarioName)
        self.actionAddScenarioToAttachmentList.triggered.connect(self.handleScenarioMailing)
        self.actionSwitch_watershed.triggered.connect(self.switchProfile)
        self.actionCopyScenario.triggered.connect(self.copyScenario)
        self.actionDeleteScenario.triggered.connect(self.deleteScenario)
        self.actionOptions.triggered.connect(self.optionsDialog)
        #############
        # HACK
        ok = True
        self.actionEmail_Settings.setEnabled(ok)
        self.actionAddScenarioToAttachmentList.setEnabled(ok)
        self.actionSend_added_scenarios.setEnabled(False)
        self.actionSend_added_scenarios.setVisible(False)
        self.actionShow_added_scenarios.setEnabled(False)
        self.actionShow_added_scenarios.setVisible(False)
        # HACK ENDE
        ################

        self.raise_()
        self.activateWindow()
        self.showMaximized()

        self.shw_co_di_flg = True  # show the coupling window only once after clicking Run
        return

    def checkOnlineVersion(self):
        DebugAndLog.writeLog("checkOnlineVersion", __name__)
        return_flag = False
        url = "http://lucia-web.uni-hohenheim.de/downloads/current_lucia.version"
        html = version = ""
        try:
            html = urlopen(url).read()
        except (IOError, UnboundLocalError) as why:
            DebugAndLog.writeLog(
                "checkOnlineVersion ERROR ", str(why), "URL ", url)

        # Ich erwarte die Zeile LUCIA_GUI_VERSION="X.Y.Z"
        # rpartition mach daraus ("LUCIA_GUI_VERSION", "=","X.Y.Z")
        # oder ("", "=", "") im Fehler fall
        a_tuple = html.rpartition("=")

        if "LUCIA_GUI_VERSION" in a_tuple:
            version = str(a_tuple[2]).replace("\"", "")

            splitted_online = version.split(".")
            splitted_local = GLOBAL_VAR.LUCIA_GUI_VERSION.split(".")

            if (len(splitted_local) == 4) and (len(splitted_local) == len(splitted_online)):
                if int(splitted_local[0]) < int(splitted_online[0]):
                    if int(splitted_local[1]) < int(splitted_online[1]):
                        if int(splitted_local[2]) < int(splitted_online[2]):
                            if ('beta' in splitted_online) and ('beta' in splitted_local):
                                pass
                            elif ('beta' in splitted_online) and ('beta' not in splitted_local):
                                 return_flag = True
                                 self.updateAction.setDisabled(False)
                                 self.updateAction.setVisible(True)
                            elif ('beta' not in splitted_online) and ('beta' not in splitted_local):
                                 return_flag = True
                                 self.updateAction.setDisabled(False)
                                 self.updateAction.setVisible(True)

        return (return_flag, version)

    def activateUpdateAction(self):
        return_tuple = self.checkOnlineVersion()
        if return_tuple[0]:
            version = return_tuple[1]
            msgBox = QMessageBox()
    #                 msgBox.addButton("Exit Lucia", QMessageBox.RejectRole)
    #                 msgBox.addButton("Continue launching Lucia", QMessageBox.AcceptRole)
            msgBox.setWindowTitle("Update -- Available")
            msgBox.setTextFormat(Qt.RichText)
            msgBox.setText("Dear User<br>"
                           "There is a newer Lucia version available<br>"
                           "Your version: {0}<br>"
                           "Newer version: {1}<br>"
                           "Please visit:<br>"
                           "<a href='https://lucia-web.uni-hohenheim.de/downloads/setup_v{2}.exe'>Lucia Web Project</a>".format(GLOBAL_VAR.LUCIA_GUI_VERSION, version, version))
            msgBox.exec_()

    def showStartupDialog(self, value):
        if value:
            print("Set Flag True")
            Settings().write("show_select_profile", "True")
        else:
            print("Set Flag False")
            Settings().write("show_select_profile", "False")

    def startPingPong(self, count, message):
        self.pingPongCount = 1
        self.toggle = False
        self.pingPongXtimes = count
        self.labelWarningStatusBar.setText(message)

    def statusBarMessagePingPong(self):
        if self.pingPongCount > 0:
            self.pingPongCount += 1
            if self.toggle:
                self.labelWarningStatusBar.setStyleSheet("color: red;")
            else:
                self.labelWarningStatusBar.setStyleSheet("color: blue;")

            self.toggle = not self.toggle
            QTimer.singleShot(1 * 1000, self.statusBarMessagePingPong)
            if self.pingPongCount > self.pingPongXtimes:
                self.pingPongCount = -1
                self.labelWarningStatusBar.setText("")

    def quitApplicationFlag(self):
        return self.quitApplication

    def optionsDialog(self):

        dlg = OptionsDialog()
        if QDialog.Rejected == dlg.exec_():
            return
        else:
            pass
        return

        wizard = CreateProfileWizard(self.profile)
        wizard.setStartId(3)
        if QDialog.Rejected == wizard.exec_():
            return
        else:
            pass
        return

    def initMailConfig(self):
        self.scenarioMail = ScenarioMailing()

        self.mailSettingsDialog = MailSettingsDialog(self.scenarioMail, self)

    def handleScenarioMailing(self):
        self.attachmentListDialog.clearAndRemoveAttachments()
        if not self.scenarioMail.checkMailSettings():
            message = u"Please check your current mail settings!"
            QMessageBox.warning(self,
                                u"Wrong Mail Settings ",
                                message)
            return

        self.attachmentListDialog.addAttachmentToList(
            QDir().toNativeSeparators(self.currentScenarioDir.path()))
        reply = QMessageBox.information(self,
                                        'Are your sure?',
                                        'Are you really sure?',
                                        QMessageBox.Ok, QMessageBox.Abort)
        if reply == QMessageBox.Ok:
            self.createOutputFilesAndPickleFile()
            self.sendScenariosViaMail()

    def sendScenariosViaMail(self):
        zipAttachmentList = []
        for scenario in self.attachmentListDialog.getAttachmentList():
            zipFolderName = "{0}.{1}".format(
                self.currentScenarioName, GLOBAL_VAR.SCENARIO_FILE_NAME_EXTENSION)
            zipScenarioFolder = ZipScenarioFolder(QDir().toNativeSeparators(
                self.currentScenarioDir.path()), self.currentScenarioName, zipFolderName)
            zipScenarioFolder.letsZip()
            zipAttachmentList.append(
                zipScenarioFolder.getZippedScenarioFileName())
        if(self.scenarioMail.sendMailToServer(zipAttachmentList, self, self.currentScenarioName)):
                self.attachmentListDialog.clearAndRemoveAttachments()
        else:
            print("ERROR")

    def showMailAttachmentList(self):
        self.attachmentListDialog.open()

    def openExplorer(self, path=None):
        if not path:
            currentPath = self.currentScenarioDir.path()
        else:
            currentPath = path

        currentPath = str(QDir().toNativeSeparators(currentPath))
        open_explorer(currentPath)

    def mailSettingsOpenDialog(self):
        self.mailSettingsDialog.open()
        self.mailSettingsDialog.setValues()
        self.scenarioMail.saveMailSettings()

    def aboutDialog(self):
        user_manual_lucia = os.path.join(
            os.getcwd(), "doc", "user_manual_lucia.pdf")
        docu_manual_lucia_1_2 = os.path.join(
            os.getcwd(), "doc", "docu_manual_lucia_1.2.pdf")
        aboutDialog = QDialog(self)
        gl = QGridLayout()
        aboutDialog.setLayout(gl)

        labelGUIVersion = QLabel(aboutDialog)

        s = '''<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.0//EN" "http://www.w3.org/TR/REC-html40/strict.dtd">
<html><head><meta name="qrichtext" content="1" /><style type="text/css">
p, li { white-space: pre-wrap; }
</style></head><body style=" font-family:'MS Shell Dlg 2'; font-size:8.25pt; font-weight:400; font-style:normal;">
<p style=" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;">GUI Version: GUI_VERSION</p></body></html>'''
        s = s.replace("GUI_VERSION", self.version_about_dialog)
        labelGUIVersion.setText(QApplication.translate("Dialog", s))

        s = '''<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.0//EN" "http://www.w3.org/TR/REC-html40/strict.dtd">
<html><head><meta name="qrichtext" content="1" /><style type="text/css">
p, li { white-space: pre-wrap; }
</style></head><body style=" font-family:\'MS Shell Dlg 2\'; font-size:8.25pt; font-weight:400; font-style:normal;">
<p style=" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;">Lucia PCR Version: PCR_VERSION</p></body></html>'''
        s = s.replace("PCR_VERSION", self.versionLuciaPCR)
        
        labelLuciaPCR = QLabel(aboutDialog)
        labelLuciaPCR.setText(QApplication.translate("Dialog", s))

        labelHomePage = QLabel(aboutDialog)
        labelHomePage.setOpenExternalLinks(True)
        labelHomePage.setTextInteractionFlags(Qt.LinksAccessibleByMouse)
        labelHomePage.setText(QApplication.translate("Dialog",
                                                     "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
                                                     "<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
                                                     "p, li { white-space: pre-wrap; }\n"
                                                     "</style></head><body style=\" font-family:\'MS Shell Dlg 2\'; font-size:8.25pt; font-weight:400; font-style:normal;\">\n"
                                                     "<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\">SFB Project Page: <a href=\"https://lucia.uni-hohenheim.de/\"><span style=\" text-decoration: underline; color:#0000ff;\">Lucia</span></a></p></body></html>"))

        labelDocWeb = QLabel(aboutDialog)
        labelDocWeb.setOpenExternalLinks(True)
        labelDocWeb.setTextInteractionFlags(Qt.LinksAccessibleByMouse)
        labelDocWeb.setText(QApplication.translate("Dialog",
                                                   "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
                                                   "<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
                                                   "p, li { white-space: pre-wrap; }\n"
                                                   "</style></head><body style=\" font-family:\'MS Shell Dlg 2\'; font-size:8.25pt; font-weight:400; font-style:normal;\">\n"
                                                   "<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\">Download Online Help (PDF): <a href=\"https://lucia.uni-hohenheim.de/85437\"><span style=\" text-decoration: underline; color:#0000ff;\">Lucia Help Online</span></a></p></body></html>"))
        labelDocLocal = QLabel(aboutDialog)
        labelDocLocal.setOpenExternalLinks(True)
        labelDocLocal.setTextInteractionFlags(Qt.LinksAccessibleByMouse)
        labelDocLocal.setText(QApplication.translate("Dialog",
                                                     "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
                                                     "<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
                                                     "p, li { white-space: pre-wrap; }\n"
                                                     "</style></head><body style=\" font-family:\'MS Shell Dlg 2\'; font-size:8.25pt; font-weight:400; font-style:normal;\">\n"
                                                     "<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\">User Manual (local PDF): <a href=\"file:///%s\"><span style=\" text-decoration: underline; color:#0000ff;\">Lucia Help PDF</span></a></p></body></html>" % user_manual_lucia))

        labelDocu_manual_lucia = QLabel(aboutDialog)
        labelDocu_manual_lucia.setOpenExternalLinks(True)
        labelDocu_manual_lucia.setTextInteractionFlags(
            Qt.LinksAccessibleByMouse)
        labelDocu_manual_lucia.setText(QApplication.translate("Dialog",
                                                              "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
                                                              "<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
                                                              "p, li { white-space: pre-wrap; }\n"
                                                              "</style></head><body style=\" font-family:\'MS Shell Dlg 2\'; font-size:8.25pt; font-weight:400; font-style:normal;\">\n"
                                                              "<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\">Docu Manual Lucia 1.2 (local PDF): <a href=\"file:///%s\"><span style=\" text-decoration: underline; color:#0000ff;\">Lucia Help PDF</span></a></p></body></html>" % docu_manual_lucia_1_2))
        labelRapidTool = QLabel(aboutDialog)
        labelRapidTool.setOpenExternalLinks(True)
        labelRapidTool.setTextInteractionFlags(Qt.LinksAccessibleByMouse)
        labelRapidTool.setText(QApplication.translate("Dialog",
                                                      "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
                                                      "<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
                                                      "p, li { white-space: pre-wrap; }\n"
                                                      "</style></head><body style=\" font-family:\'MS Shell Dlg 2\'; font-size:8.25pt; font-weight:400; font-style:normal;\">\n"
                                                      "<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\">Download RapidDataTool: <a href=\"https://lucia.uni-hohenheim.de/87456\" text-decoration: underline; color:#0000ff;\">RapidDataTool</span></a></p></body></html>"))
        gl.addWidget(labelGUIVersion)
        gl.addWidget(labelLuciaPCR)
        gl.addWidget(labelHomePage)
        gl.addWidget(labelDocWeb)
        gl.addWidget(labelDocLocal)
        gl.addWidget(labelDocu_manual_lucia)
        gl.addWidget(labelRapidTool)
        aboutDialog.open()

    def getLuciaMasterVersionString(self):
        return getLuciaVersionNumber()

    def lookUpFlag(self):
        #return False
        return self.actionBuild_luts_with_header.isChecked()

    def runSensitivityAnalysis(self):
        listCurrentTreeWidgets = self.tabList[self.currentTreeWidgetId]
        for tab in listCurrentTreeWidgets:
            if tab.objectName() == self.sensitivityTab.objectName():
                sensitivity_dict = tab.getSensitivityParameter()
                break

        if sensitivity_dict["lut"] == "unknown":
            return False
        else:
            if self.createOutputFiles(sensitivity_dict=sensitivity_dict):
                print("run runSensitivityAnalysis")

            param_dict = {}
            param_dict = self.getExportDict()
            param_dict['SensitivityRun'] = True
            param_dict.update(sensitivity_dict)
            param_dict['run_days'] = self.getCurrentTabByName("managementTab")._spinBoxTimesteps.value()
            param_dict['modules'] = self.getCurrentTabByName("modulesTab").get_active_modules()
            self.pickleLuPyParameter(self.currentMapsPath.path(), self.currentScenarioName, param_dict)

            self.runModelList.append(RunLuPyModel(self, self.currentMapsPath.path(), self.currentScenarioName, **param_dict))

    def runMC(self):
        mc_dict = self.mcTab.getMCParams()
        if (len(mc_dict) == 0):
            QMessageBox.information(self, "Information",
                                    'No parameters selected for Monte Carlo Simulation!',
                                    QMessageBox.Ok)
            return

        if self.createOutputFiles(mc_dict=mc_dict):
            print("run MC simulation")

        param_dict = {}
        param_dict = self.getExportDict()
        param_dict['SensitivityRun'] = True
        #params_list = []

        for key in mc_dict.keys():
            d.update(mc_dict[key])
            #params_list.append(mc_dict[key]['parameter_identifier'])

        param_dict['run_days'] = self.getCurrentTabByName("managementTab")._spinBoxTimesteps.value()
        param_dict['modules'] = self.getCurrentTabByName("modulesTab").get_active_modules()
        #d['output_params'] = params_list

        self.pickleLuPyParameter(self.currentMapsPath.path(), self.currentScenarioName, param_dict)

        self.runModelList.append(RunLuPyModel(self, self.currentMapsPath.path(), self.currentScenarioName, **param_dict))
        return

    def pickleLuPyParameter(self, mapPath, scenarioName, the_parameter_dict):
        fileName = os.path.join(str(mapPath), 'lupy_parameter.pkl')
        output = open(fileName, 'wb')
        pickle.dump(mapPath, output)
        pickle.dump(scenarioName, output)
        pickle.dump(the_parameter_dict, output)
        output.close()

    def create_without_lut_heads(self):
        '''no headers on lut files in case of run model
        '''
        pre_lut_flag = self.lookUpFlag()
        self.actionBuild_luts_with_header.setChecked(False)
        self.runPCR_Py_Model()
        self.actionBuild_luts_with_header.setChecked(pre_lut_flag)
        return

    def createOutputFilesAndPickleFile(self):
        self.createOutputFiles()

        param_dict = {}
        param_dict = self.getExportDict()
        param_dict["run_days"] = self.getCurrentTabByName("managementTab")._spinBoxTimesteps.value()
        param_dict['SensitivityRun'] = False
        param_dict['modules'] = self.getCurrentTabByName("modulesTab").get_active_modules()
        self.pickleLuPyParameter(self.currentMapsPath.path(), self.currentScenarioName, param_dict)

    def createOutputFiles(self, sensitivity_dict=None, mc_dict=None, dontAskUser=True, showProgress=True):
        message = "Creating output files failed see tab(s)"

        # disabling the save function here and putting the createOutputFilesAndPickleFile
        # inside the save function
        _saved = self._save(dontAskUser, showProgress)
        if not sensitivity_dict:
            sensitivity_dict = {"lut": "unknown"}

        warning = False
        listCurrentTreeWidgets = self.tabList[self.currentTreeWidgetId]

        try:
            bar = QProgressBar(self)

            ssheet = "QProgressBar {\
                    border: 2px solid grey;\
                    border-radius: 5px;\
                    text-align: center;\
                    }\QProgressBar::chunk {\
                    background-color: #00A000;\
                    width: 10px;\
                    margin: 0.0px; }"

            bar.setStyleSheet(ssheet)
            bar.resize(200, 30)
            bar.setAlignment(Qt.AlignHCenter)

            x = ((self.size().width() / 2)) - bar.size().width() / 2
            y = ((self.size().height() / 2)) - bar.size().height() / 2
            bar.move(x, y)
            bar.setRange(0, len(listCurrentTreeWidgets))
            bar.show()

            for tab in listCurrentTreeWidgets:
                try:
                    i = bar.value() + 1
                    bar.setValue(i)
                    try:
                        # try to call the method; perhaps it is not implemented in this tab
                        # each tab should implement its own createLookUpTable if
                        # it needs that

                        if "ChoiceHoushold" in tab.objectName():
                            pass
                        if hasattr(tab, "createLookUpTable"):
                            if not tab.createLookUpTable(sensitivity_dict):
                                warning = True
                                message += u"\n{0}".format(
                                    str(tab.objectName()))
                            if mc_dict:
                                for key in mc_dict.keys():
                                    if not tab.createLookUpTable(mc_dict[key]):
                                        warning = True
                                        message += u"\nmc_{0}".format(
                                            str(tab.objectName()))
                    except AttributeError as e:
                        DebugAndLog().writeLog("expected error in ", __name__, str(e))

                except(AttributeError) as e:
                    DebugAndLog().writeLog("expected error in ", __name__, str(e))
            if warning:
                QMessageBox.warning(self,
                                    u"Creating output files failed",
                                    message)
                return False
        except IOError as e:
            DebugAndLog().writeLog("Error in ", __name__, str(e))

#         except Exception as msg:
#             print('Error in createOutputFiles:', msg)
        finally:
            bar.hide()

        return _saved

    def getMonthlyList(self, days):
        repmonthly = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
        monthlyList = ''
        index = 0
        k = 0
        while k <= days:
            k += repmonthly[index]
            index += 1
            if index >= len(repmonthly):
                index = 0
            if k >= days:
                # echo the last day in case the days are not hole years
                monthlyList += str(days)
                break
            monthlyList += str(k)
            monthlyList += u","
        return monthlyList

    def getExportDict(self):
        a_list = self.tabList[self.currentTreeWidgetId]
        if a_list:
            for tab in a_list:
                if tab.objectName() == self.weatherTab.objectName():
                    current_weatherTab = tab
                elif tab.objectName() == self.managementTab.objectName():
                    current_managementTab = tab
                elif tab.objectName() == self.somTab.objectName():
                    current_somTab = tab
                elif tab.objectName() == self.mapTab.objectName():
                    current_mapTab = tab
                elif tab.objectName() == self.landcoverTab.objectName():
                    current_landcoverTab = tab
                elif tab.objectName() == self.grazingPriorityTab.objectName():
                    current_grazingPriorityTab = tab
                elif tab.objectName() == self.runSpecificTab.objectName():
                    current_spec_tab = tab

        valueDict = {u"pcraster_folder_path=": "{}".format(qt_to_str(Settings().read("pcraster_folder_path", ''))),
                     u"mpmas_folder_path=": "{}".format(qt_to_str(Settings().read("mpmas_folder_path", ''))),
                     u"mpmas_run_command=": "{}".format(qt_to_str(Settings().read("mpmas_run_command", ''))),
                     u"mpmas_dummy_mode=": qt_to_bool(Settings().read("mpmas_dummy_mode", False)),
                     u"erosion=": unicode(current_weatherTab.getErosionList()),
                     u"repmonthly=": u"{0}".format(self.getMonthlyList(current_managementTab._spinBoxTimesteps.value())),
                     u"ElevationWeatherStation=": u"{0}".format(current_weatherTab.spinBoxSeaLevel.value()),
                     u"End=": u"{0}".format(current_managementTab._spinBoxTimesteps.value()),
                     u"SoilTmpAuto=": u"{0}".format(current_weatherTab.checkBox.isChecked()),

                     u"UseNitrogen=": u"{0}".format(current_spec_tab.chbo_n.isChecked()),
                     u"UsePhosphorus=": u"{0}".format(current_spec_tab.chbo_p.isChecked()),
                     u"UsePotassium=": u"{0}".format(current_spec_tab.chbo_k.isChecked()),

                     u"lat=": u"{0}".format(current_managementTab._doubleSpinBoxRadians.value()),
                     u"k_SurfLitterMetab=": unicode(current_somTab.kSurLitterMetabolic.getValueAsString()),
                     u"k_SurfLitterStruc=": unicode(current_somTab.kSurfaceLitterStructural.getValueAsString()),
                     u"k_SoilLitterMetabTop=": unicode(current_somTab.kSoilLitterMetabolicTop.getValueAsString()),
                     u"k_SoilLitterMetabSub=": unicode(current_somTab.kSoilLitterMetabolicSub.getValueAsString()),
                     u"k_SoilLitterStrucTop=": unicode(current_somTab.kSoilLitterStructuralTop.getValueAsString()),
                     u"k_SoilLitterStrucSub=": unicode(current_somTab.kSoilLitterStructuralSub.getValueAsString()),
                     u"k_ActiveTop=": unicode(current_somTab.kActiveTop.getValueAsString()),
                     u"k_ActiveSub=": unicode(current_somTab.kActiveSub.getValueAsString()),
                     u"k_SlowTop=": unicode(current_somTab.kSlowTop.getValueAsString()),
                     u"k_SlowSub=": unicode(current_somTab.kSlowSub.getValueAsString()),
                     u"k_PassiveTop=": unicode(current_somTab.kPassiveTop.getValueAsString()),
                     u"k_PassiveSub=": unicode(current_somTab.kPassiveSub.getValueAsString()),
                     u"CNtarget_Metab=": unicode(current_somTab.cnTargetMetabolic.getValueAsString()),
                     u"CN_Struc=": unicode(current_somTab.cnStructural.getValueAsString()),
                     u"CN_Active=": unicode(current_somTab.cnActive.getValueAsString()),
                     u"CN_Slow=": unicode(current_somTab.cnSlow.getValueAsString()),
                     u"CN_Passive=": unicode(current_somTab.cnPassive.getValueAsString()),
                     u"CP_Struc=": unicode(current_somTab.cpStructural.getValueAsString()),
                     u"CP_Active=": unicode(current_somTab.cpActive.getValueAsString()),
                     u"CP_Slow=": unicode(current_somTab.cpSlow.getValueAsString()),
                     u"CP_Passive=": unicode(current_somTab.cpPassive.getValueAsString()),
                     u"Lakes=": unicode(current_mapTab.getMapName("Lakes")),
                     u"LDD=": unicode(current_mapTab.getMapName("LDD")),
                     u"DEM=": unicode(current_mapTab.getMapName("DEM")),
                     u"TestPoints=": unicode(current_mapTab.getMapName("TestPoints")),
                     u"LandCover=": unicode(current_landcoverTab.getMapName("LandCover")),
                     u"SoilUnit=": unicode(current_mapTab.getMapName("SoilUnit")),
                     u"AreaMap=": unicode(current_mapTab.getMapName("AreaMap")),
                     u"RoadMap=": unicode(current_mapTab.getMapName("Road")),
                     u"PopMap=": unicode(current_mapTab.getMapName("PopMap")),
                     #                     u"OUTFLOW=": unicode("outflow.map"),
                     u"LandCoverMapList=": unicode(current_landcoverTab.getLanduseMapList()),
                     u"GrazingPriorityMapList=": unicode(current_grazingPriorityTab.getGrazingPriorityMapList()),
                     }
#         print("OUTFLOW_MAP is still hard-coded in ExportDict !!!")
        print(valueDict)
        return valueDict

    def runChoice(self, more_parameter):
        print("Choice.......... SERVER")
        more_parameter["server"] = "True"
        more_parameter["Choice_Model"] = "True"
        more_parameter["client"] = "False"
        for k, v in more_parameter.items():
            print(k, v)
        self.runLucia(more_parameter)

        print("Choice.......... CLIENT")
        del more_parameter["server"]
        del more_parameter["coupling"]
        more_parameter["client"] = "True"
        more_parameter["coupling_period"] = "daily"
        more_parameter["server"] = "False"
        for k, v in more_parameter.items():
            print(k, v)
        self.runLucia(more_parameter)

    def _runCoupledDialog(self):
        server = {}
        client = {}

        try:
            server.update(self.couplingDialog.getServerConfig())
            client.update(self.couplingDialog.getClientConfig())
        except:
            print("Error....")

        if "ModelName" in server:
            if server["ModelName"] == "Lucia":
                 self.runLucia({})

        print("Using client: ")
        print(client)
        
        if "ModelName" in client:
            if client["ModelName"] == "Choice":
                self.runChoice(client)
            elif client["ModelName"] == "Lucia":
                self.runLucia({})
            elif client["ModelName"] == "MPMAS":
                self.runLucia(client)
            elif client["ModelName"] == "LivSim":
                self.runLucia(client)
            elif client["ModelName"] == "MLL":
                self.runLucia(client)
            else:
                print('Incorrect ModelName:', client["ModelName"])

            self.shw_co_di_flg = False
        else:
            print("No Client")
            show_error('Coupling disabled or no model selected!',
                       QMessageBox.Critical)
            self.shw_co_di_flg = True  # in case nothing was checked the first time
        return

    def runCoupledDialog(self):
        if not self.couplingDialog:
            self.couplingDialog = CouplingDialog()

        return_val = self.couplingDialog.exec_()
        if return_val == QDialog.Rejected:
            return

        self._runCoupledDialog()
        return

    def runPCR_Py_Model(self):
        try:
            if self.shw_co_di_flg:
                self.runCoupledDialog()
            else:
                self._runCoupledDialog()
        except Exception as msg:
            print('Error in runPCR_Py_Model:', msg)
        return

    def runLucia(self, more_parameter):
        if self.createOutputFiles():
            param_dict = {}
            param_dict.update(more_parameter)
            param_dict.update(self.getExportDict())

            print(param_dict)

            param_dict["run_days"] = self.getCurrentTabByName("managementTab")._spinBoxTimesteps.value()
            param_dict['SensitivityRun'] = False
            param_dict['modules'] = self.getCurrentTabByName("modulesTab").get_active_modules()
            self.pickleLuPyParameter(self.currentMapsPath.path(), self.currentScenarioName, param_dict)
            try:
                # if you want to attache the windows to the MainWindow pass a valid parent
                # else pass None
                # also for debugging passing the parent helps, to step into the process
                # on the other hand without parent you can change the StartLupy
                # and the Lucia/Choice files without restarting the MainWindow

                 parent = self
#                  parent = None
#                self.runModelList.append(RunLuPyModel(parent, self.currentMapsPath.path(),self.currentScenarioName, **param_dict))
                 self.runModelList.append(RunLuPyModel(parent, self.currentMapsPath.path(), self.currentScenarioName, **param_dict))
            except Exception as msg:
                print('Error in runLucia in MainWindow.py:', msg)
        else:
            print('createOutputFiles returned False!')
            # http://stackoverflow.com/questions/6783194/background-thread-with-qthread-in-pyqt

    def getCurrentTabName(self):
        return self.tabList[self.currentTreeWidgetId][self.tabWidget.currentIndex()].objectName()

    def getCurrentTabByName(self, name):
        if len(self.tabList) == 0:
            return None
        for t in self.tabList[self.currentTreeWidgetId]:
            if t.objectName() == name:
                tab = t
                break
        return tab

    def loadScenarios(self, splash, last_active_scenario=0, last_opened_item=1):
        self.tabList = []

        # print(getframeinfo(currentframe()).filename,
        # getframeinfo(currentframe()).lineno, "last_opened_item: ",
        # str(last_opened_item), "last_active_scenario: ", str(last_active_scenario))
        self.first = False
        conversion_successful = True

        if not self.profile.getScenarioNodes("scenario") == None:
            if self.profile.getScenarioNodes("scenario").count() == 0:
                return False
        else:
            return False

        root = self.profile.getScenarioNodes("scenario")
        toggle_flag = True
        number_of_scenarios = root.count()

        for i in range(root.count()):
            n = root.item(i)
            scenarioAttribute = n.attributes()

            name = scenarioAttribute.namedItem("name")
            para1 = self.profile.path2CurrentProfileDir.path()
            para2 = str(name.nodeValue())
            para3 = GLOBAL_VAR.SCENARIO_SETTING_FILE
            para4 = "{0}/{1}/{2}".format(para1, para2, para3)
            xmlFileToCheckPath = para4

            print_splash = "LUCIA {0}\nProject: {1}\nScenario: {2} of {3}\nName: {4}".format(
                GLOBAL_VAR.LUCIA_GUI_VERSION, para1, i + 1, number_of_scenarios, para2)

            if splash:
                if toggle_flag:
                    splash.showMessage(
                        print_splash, (Qt.AlignRight | Qt.AlignBottom), Qt.black)
                    toggle_flag = False
                else:
                    splash.showMessage(
                        print_splash, (Qt.AlignRight | Qt.AlignBottom), Qt.black)
                    toggle_flag = True
            
            if QFile(xmlFileToCheckPath).exists():
                currentVersionFromFile = Settings().getXMLSettingsVersion(QFile(xmlFileToCheckPath))
                if currentVersionFromFile != GLOBAL_VAR.SCENARIO_SETTINGS_XML_VERSION:
                    mb = QMessageBox(self)
                    mb.addButton("Continue", QMessageBox.RejectRole)
                    mb.addButton("Backup", QMessageBox.AcceptRole)
                    mb.setInformativeText("Dear User !\nClick Continue to update, Backup for backup\n"
                                          "We will try to convert your profile from old (%s) to new versions (%s).\n"
                                          "We strongly advise to backup your current project which is located in:"
                                          "\n%s\nTo save the project:\nClick \"Backup\" to backup your project"
                                          % (currentVersionFromFile, GLOBAL_VAR.SCENARIO_SETTINGS_XML_VERSION, str(self.profile.path2CurrentProfileDir.path())))
                    reply = mb.exec_()
                    if (reply == QMessageBox.AcceptRole):
                        conversion_successful = Settings().convertXMLIntoNewVersionFormat(
                            QFile(xmlFileToCheckPath), currentVersionFromFile)
                        if conversion_successful:
                            QMessageBox.information(
                                self, "Update successful", "Finished Successfully")
                    elif (reply == QMessageBox.RejectRole):
                        self.openExplorer(
                            self.profile.path2CurrentProfileDir.path())
                        return False

            if not conversion_successful:
                QMessageBox.warning(self, "Update failed",
                                    "The update failed!")
                return False

            lastActiv = scenarioAttribute.namedItem("activ")
            if qt_to_str(lastActiv.nodeValue()).lower() == "yes":
                print("this should not be called ...")
                last_active_scenario = i
#            print("name und wert", name.nodeValue(), name.nodeName())
            tabList, scenarioName = self.initAndAddTabs(name.nodeValue())

            self.tabList.append(tabList)

            self.scenarioList.append(name.nodeValue())
            self.initTreeWidget(name.nodeValue(), i)
        if (last_active_scenario + 1) > len(self.tabList):
            last_active_scenario = 0

        self.currentTreeWidgetId = last_active_scenario
        self.loadTabWidget(self.currentTreeWidgetId)

        try:
            self.treeWidget.topLevelItem(last_active_scenario).setExpanded(True)
            item = QTreeWidgetItem
            item = self.treeWidget.topLevelItem(last_active_scenario)
            self.designTopLevelItem(item)

            if last_opened_item > self.tabWidget.count():
                last_opened_item = 1
            for i in range(self.tabWidget.count()):
                item.setExpanded(True)
                item = self.treeWidget.itemBelow(item)
                if i == last_opened_item:
                    break

            item.setSelected(True)
            self.actionCreate.setEnabled(True)
            self.actionRun_Model.setEnabled(True)

            if qt_to_str(item.data(0, 0)) == "Sensitivity":
                self.actionCreate.setEnabled(False)
                self.actionRun_Model.setEnabled(False)
            elif qt_to_str(item.data(0, 0)) == "Monte Carlo":
                self.actionCreate.setEnabled(False)
                self.actionRun_Model.setEnabled(False)

            self.tabWidget.setCurrentIndex(last_opened_item)

        except Exception as e:
            DebugAndLog().writeLog("Error in ", __name__, str(e))
        return True

    def getTabIndexFromName(self, name):
        the_index = 0
        for index, tab in enumerate(self.tabList[self.currentTreeWidgetId]):
            if tab.objectName() == name:
                the_index = index
                break
        return the_index

    def jumpDirectToTab(self, tabName):
        self.lastTabindex = self.tabWidget.currentIndex()
        index = self.getTabIndexFromName(tabName)
        currentTabName = self.getCurrentTabName()
        if index >= 0 and self.tabWidget.count() >= index:
            tab = self.getCurrentTabByName(tabName)
            self.tabWidget.setCurrentIndex(index)
            try:

                tab.addBackButton(self.actionJump_Back, currentTabName)
            except AttributeError:
                pass

            self.actionJump_Back.setDisabled(False)
            self.actionJump_Back.setVisible(True)

    def goBack(self):
        self.tabWidget.setCurrentIndex(self.lastTabindex)
        self.actionJump_Back.setDisabled(True)
        self.actionJump_Back.setVisible(False)

    def setDirty(self):
        self.dirty = True

    def isDirty(self):
        return self.dirty

    def copyScenario(self):
        self.save(True, True)
        wizard = CopySenarioWizard(self.profile, self.currentProfilePath, self)
        if not wizard.exec_():
            return
        else:
            error = False
            newName = wizard.lineEditNewName.text()
            newDir = self.currentProfilePath + u"/" + newName
            srcPath = wizard.lineEditSourcePath.text()
            try:
                DebugAndLog.writeLog(
                    "CopyScenario src: %s, dest: %s" % (srcPath, newDir))

                if not CopyDirs.copyDir(srcPath, newDir, False):
                    raise IOError("Copy Error")
#                shutil.copytree(str(srcPath), str(newDir))
                self.profile.createNewScenario(newName, False)
                self.profile.changeScenarioNameInXMLFile(newDir, newName)
            except (IOError, os.error, UnicodeEncodeError) as why:
                error = True
                DebugAndLog.writeLog(str(why), "source: ",
                                     srcPath, "dest: ", newDir)
                QMessageBox.warning(self, "Copy Scenario failed",
                                    "Copy scenario: \"%s\" to\n"
                                    "\"%s\"failed!\n"
                                    "Is this name already in use?\n"
                                    "Error: %s" % (srcPath, newName, str(why)))
            if not error:
                QMessageBox.information(self,
                                        "Restart Lucia",
                                        "Scenario: %s \n"
                                        "successfully copied to\n"
                                        "%s\n"
                                        "Please restart LUCIA, which will now exit." % (self.currentScenarioName, newName))
                # self.switchProfile()
                self.close()

    def createNewScenario(self, text="Name"):
        ok = False
        newScenarioDialog = NewScenarioDialog(self)
        if QDialog.Accepted == newScenarioDialog.exec_():
            ok = True
            name = newScenarioDialog.lineEdit.text()
        if not ok:
            return False
        if ok:
            if len(name) > 0:
                if name == text:
                    self.createNewScenario("please use a different name")
                else:
                    ok , error = self.profile.newScenario(name)
                    if ok:
                        mainDom = self.profile.getDom(self.profile.getMainXMLFile())
                        nodeList = mainDom.elementsByTagName(name)
                        nodeList = self.profile.getScenarioNodes("scenario")
                        for i in range(nodeList.count()):
                            #.toElement().tagName()
                            n = nodeList.item(i)
                            scenarioAttribute = n.attributes()
                            nameNode = scenarioAttribute.namedItem("name")
                            if nameNode.nodeValue() == name:
                                # if ne name is in use call it self again till the Name is ok
                                if not self.createNewScenario("%s :Name is already in use" % name):
                                    return
                                else: break

                        e = mainDom.createElement("scenario")

                        n = mainDom.createAttribute("name")
                        n.setValue(name)
                        p = mainDom.createAttribute("path")
                        p.setValue("../%s" %name)
                        a = mainDom.createAttribute("active")
                        a.setValue("no")
                        e.setAttributeNode(n)
                        e.setAttributeNode(p)
                        e.setAttributeNode(a)

                        nodeList = mainDom.elementsByTagName("project")

                        for node in range(nodeList.count()):
                            nodeList.item(node).appendChild(e)

                        self.profile.writeDom(self.profile.getMainXMLFile(), mainDom)

                        if not self.first:

                            tmp1 = self.currentScenarioName
                            tmp2 = self.currentScenarioDir
                            tmp3 = self.currentMapsPath

                            tabList, scenarioName = self.initAndAddTabs(name)

                            self.currentScenarioName = tmp1
                            self.currentScenarioDir = tmp2
                            self.currentMapsPath = tmp3

                            self.tabList.append(tabList)
                            self.scenarioList.append(scenarioName)
                            self.initTreeWidget(name, i + 1)
                        QMessageBox.information(self, "New Scenario",error)
                    else:
                        QMessageBox.warning(self, "New Scenario",error)

    def showCustomContextMenu(self, pos):
        index = self.treeWidget.indexAt(pos)

        if not index.isValid():
            return
        item = self.treeWidget.itemAt(pos)
        if item.type() % 1000 == 0:

            menu = QMenu(self)
            menu.addAction(self.actionChangeScenarioName)
            menu.addAction(self.actionAddScenarioToAttachmentList)
#            menu.addAction(self.actionMailSettings)
            menu.popup(QCursor.pos())
            self.treeWidgetItem = item
            self.oldScenarioName =  item.text(0)

    def addTreeWidgetItem(self, itemList, count, topLevelItem, font):
        new_topLevelItem = topLevelItem
        for item in itemList:
            if isinstance(item, list):
                self.addTreeWidgetItem(item, count, new_topLevelItem, font)
            else:
                self.toplevelItemId +=1
                new_topLevelItem = QTreeWidgetItem(self.toplevelItemId)
                new_topLevelItem.setFont(0, font)
                new_topLevelItem.setText(0,item)
                topLevelItem.addChild(new_topLevelItem)
                self.treeWidget.addTopLevelItem(new_topLevelItem)


    def initTreeWidget(self, scenarioName, id):
        # IDs must be >= 1000
        # first ID == 1000, second 2000 ....
        itemTyp = 1000 + (1000*id)
        self.toplevelItemId = itemTyp

        font = QFont()
        font.setPointSize(12)
        font.setWeight(QFont.Bold)
        font.setPointSize(QFont().pointSize())

        scenarioItem = QTreeWidgetItem(itemTyp)

        scenarioItem.setFont(0, font)
        scenarioItem.setText(0,scenarioName)
        scenarioItem.setForeground(0, Qt.darkBlue)
        self.treeWidget.addTopLevelItem(scenarioItem)
        # canopy tab  = plant morphology, succession tab = present vegetation
        tabList = [
                   ["Modules", "Maps",["Land use change", "Grazing priority", "LUC Generator", ["Land use criteria", "Soil scores", "Expansion rates"],
                            "Choice Main", ["General inputs","Household information", "Land use suitability", "Decision criteria", "Weighting of natural factors"]]] ,
                   ["Management",["Burning", "Fertiliser", "Manure", "Rubber","Planting design", ['Intercropping'], "Pruning", "Irrigation", "Physiological stress", "Harvest Residues"]],
                   ["Land cover",[ "Assimilates", "Plant NPK", "Plant Quality", "Plant morphology", "Present vegetation", "Weeds", "Soil under LU", "Plant Impact", "Reserve pool & Dormancy", "Litter initialisation"]],
                   ["Soil", "Soil New", "SOM" ],
                   ["Weather"],
                   ["Outputs"],
                   ["Sensitivity"], ['Monte Carlo', ['Fit CDF']]
                  ]

        self.addTreeWidgetItem(tabList, 0, scenarioItem, font)


    def showTab(self, currentItem,  previousItem):
        flagOK = True
        previousId = -1
        tmpCurrentID = 0
        newIndex = 0
        self.actionCreate.setEnabled(True)
        self.actionRun_Model.setEnabled(True)

        if  qt_to_str(currentItem.data(0,0)) == "Sensitivity":
            self.actionCreate.setEnabled(False)
            self.actionRun_Model.setEnabled(False)
        elif qt_to_str(currentItem.data(0,0)) == "Monte Carlo":
            self.actionCreate.setEnabled(False)
            self.actionRun_Model.setEnabled(False)

        try:
            if not (currentItem.type() % 1000) == 0:
                t = currentItem.type()
                newIndex = (t - 1) % 1000
            try:
                currentItemType = currentItem.type()
                tmpCurrentID = (currentItem.type() // 1000) - 1
                if previousItem:
                    previousId = (previousItem.type() // 1000) - 1
            except (AttributeError) as e:
                DebugAndLog().writeLog("Error in ", __name__, str(e))
                flagOK = False
#            print("current " +  str(tmpCurrentID) + "-- pre " +  str(previousId))
            self.designTopLevelItem(self.treeWidget.topLevelItem(tmpCurrentID))
            if tmpCurrentID != previousId:
                self.firstLevelItemInTreeWidget = None
                self.save(True, True)
                self.currentTreeWidgetId = tmpCurrentID
                if self.loadTabWidget(self.currentTreeWidgetId):
                    try:
                        currentItem.setExpanded(True)
                        self.tabWidget.setCurrentIndex(newIndex)
                        for itm in range(currentItem.childCount()):
                            for itmText in range(currentItem.child(itm).childCount()):
                                if currentItem.child(itm).text(itmText) == "Maps":
                                    self.firstLevelItemInTreeWidget = currentItem.child(itm)

                    except (AttributeError) as e:
                        DebugAndLog().writeLog("Error in ", __name__, str(e))
                        flagOK = False

                    # this will select the map tab as default if user switches the scenario
                    # if the user selects the first scenario the toplevelItem the user
                    # will see the start screen of LUCIA
                    if self.firstLevelItemInTreeWidget and not tmpCurrentID == 0:
                        self.treeWidget.setCurrentItem(self.firstLevelItemInTreeWidget)
                else:
                    flagOK = False
            else:
                try:
                    self.tabWidget.setCurrentIndex(newIndex)
                    if hasattr(self.tabWidget.widget(newIndex) , 'resizeColumns'):
                        self.tabWidget.widget(newIndex).resizeColumns()

                except (StandardError, AttributeError) as e:
                    DebugAndLog().writeLog("Error in ", __name__, str(e))
                    flagOK = False


        except (AttributeError) as e:
            DebugAndLog().writeLog("Error in ", __name__, str(e))
            flagOK = False

        if not flagOK:
            QMessageBox.warning(self,
                                         "ERROR in showTab",
                                         "ERROR in showTab",
                                         QMessageBox.Ok)

    def designTopLevelItem(self, item):
        font = QFont()
        font.setPointSize(QFont().pointSize())
        font.setWeight(QFont.Bold)
        for index in range(len(self.tabList)):
            self.treeWidget.topLevelItem(index).setForeground(0, Qt.black)
            self.treeWidget.topLevelItem(index).setBackground(0, Qt.white)
            self.treeWidget.topLevelItem(index).setFont(0, font)

        font.setPointSize(10)
        font.setWeight(QFont.Bold)

        item.setFont(0, font)
        item.setBackground(0, Qt.lightGray)

    def loadTabWidget(self, index):
        ''' there is a list of widgets for each scenario
            but only the current should be in the TabWidget
        '''
        flagOK = True
        a_list = None
        try:
            a_list = self.tabList[index]
            Settings().write("last_active_scenario", index)
            self.currentScenarioName = self.scenarioList[index]
            self.currentScenarioDir.setPath(self.currentProfilePath + "/" + self.currentScenarioName)
            self.currentMapsPath.setPath(self.currentScenarioDir.path() + "/maps")
            self.labelStatusBar.setText("\"" + self.currentScenarioDir.path() + "\" ")
        except (IndexError) as e:
            DebugAndLog().writeLog("Error in ", __name__, str(e))
            flagOK = False
        self.tabWidget.clear()
        if a_list:
            for i in a_list:
#                print(i.objectName())
                self.tabWidget.addTab(i, i.objectName())
        else:
            flagOK = False

        return flagOK

    def createMainWindow(self):
        self.splitter = QSplitter(self)
        self.splitter.setOrientation(Qt.Horizontal)
        self.splitter.setObjectName("splitter")
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.horizontalLayout.addWidget(self.splitter)
        self.gridLayout.addWidget(self.splitter)

    def createTreeWidget(self):
        self.firstLevelItemInTreeWidget = QTreeWidgetItem()
        self.treeWidget = QTreeWidget(self.splitter)
        self.treeWidget.setObjectName("treeWidget")
        self.treeWidget.setHeaderLabel("Lucia")
        self.treeWidget.setColumnCount(1)
        self.treeWidget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.treeWidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def createTabWidget(self):
        self.tabWidget = QTabWidget(self.splitter)
        self.tabWidget.setTabPosition(QTabWidget.West)
        self.tabWidget.setTabShape(QTabWidget.Rounded)
        self.tabWidget.setElideMode(Qt.ElideNone)
        self.tabWidget.setUsesScrollButtons(True)
        self.tabWidget.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
        self.tabWidget.setObjectName("tabWidget")

    def getScenarioPath(self):
        tmpDir = QDir(self.profile.getCurrentProfilePath())
        tmpDir.cd(self.currentScenarioName)
        return tmpDir.absolutePath()

    def getCurrentScenarioMapPath(self):
        return os.path.normpath(os.path.join(str(self.getScenarioPath()), GLOBAL_VAR.SCENARIO_MAP_FOLDER))

    def deleteScenario(self):
        scenarios = self.getAllScenarioNames()
        if len(scenarios) > 1:
            replay = QMessageBox.warning(self,
                                         "Delete scenario",
                                         "Do you really want to delete\n"
                                         "scenario: \"%s\"?\n" % self.currentScenarioName,
                                         QMessageBox.Ok, QMessageBox.Cancel)
            if replay == QMessageBox.Ok:
                try:
                    DebugAndLog.writeLog("Delete Scenario path: %s" % self.currentScenarioDir.path())
                    currentDir = QDir().current()
                    QDir().setCurrent(self.currentProfilePath)
                    shutil.rmtree(str(self.currentScenarioName))
                    scenarios = self.getAllScenarioNames()
                except (IOError, OSError) as why:
                    DebugAndLog.writeLog("Delete Scenario path: %s, Error: %s" % (self.currentScenarioDir.path(), str(why)))
                    QMessageBox.warning(self,
                                        "",
                                        "An error was encountered while deleting the folder:\n"
                                        " %s \n"
                                        "Error: %s\n"
                                        "Please restart LUCIA, which will now exit." %(self.currentScenarioDir.path(), str(why)))
                finally:
                    scenarios.remove(str(self.currentScenarioName))
                    self.profile.deleteScenarioNameFromXML(self.currentScenarioDir, scenarios)
                    QDir().setCurrent(currentDir.path())
                    QMessageBox.warning(self,
                                        "",
                                        "Please restart LUCIA, which will now exit.")
                    self.switchProfile(False)
        else:
            QMessageBox.warning(self,
                                "Last Scenario",
                                "It isn't possible to delete the last scenario")

    def getAllScenarioNames(self):
        scenarios = []
        for index in range(self.treeWidget.topLevelItemCount()):
            name = qt_to_str( self.treeWidget.topLevelItem(index).data(0, Qt.DisplayRole) )
            scenarios.append(name)
        return scenarios


    def getScenarioSettingsFile(self):
        path = self.currentScenarioDir.path() + "/settings.xml"
        return QFile(path)

    def initAndAddTabs(self, scenarioName):
        self.currentScenarioName = scenarioName
        # the scenarioName is also the name of the containing folder
        # in profile dir

        try:
            self.currentScenarioDir.setPath(self.currentProfilePath + "/" + scenarioName)
            self.currentMapsPath.setPath(self.currentScenarioDir.path() + "/maps")
        except (TypeError, OSError) as e:
            print(e)
        # in the future: check scenario - dir
        widgetList = []

        startTime = QTime()
        startTime.start()
        DebugAndLog().writeLog("QTimer.start()")
        #id 0 welcome

        self.modulesTab = ModulesTab(self)
        self.modulesTab.setObjectName("modulesTab")
        widgetList.append(self.modulesTab)
        self.modulesTab.restore()

        self.mapTab = MapTab(self.currentMapsPath, self)
        self.mapTab.setObjectName("mapTab")
        widgetList.append( self.mapTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "		", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        # id 2 land cover tab
        self.landcoverTab = LandcoverTab(self.currentMapsPath, self)
        self.landcoverTab.setObjectName("landcoverTab")
        widgetList.append(self.landcoverTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        # priority tab
        self.grazingPriorityTab = PriorityTab(self.currentMapsPath, self)
        self.grazingPriorityTab.setObjectName("grazingPriorityTab")
        widgetList.append(self.grazingPriorityTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()



        self.lutGeneratorTab = LutGeneratorTab(self, self.mapTab, self.landcoverTab, self.currentMapsPath)
        self.lutGeneratorTab.setObjectName("LUT_GEN")
        widgetList.append(self.lutGeneratorTab)

        self.InputCrops = LutGenCrops(self, str(self.currentMapsPath.absolutePath()) +  "/" + "luccrop.lut")
        self.InputCrops.setObjectName("InputCrops")
        widgetList.append(self.InputCrops)

        self.InputSoils = LutGenSoils(self, str(self.currentMapsPath.absolutePath()) +  "/" + "lucsoil.lut")
        self.InputSoils.setObjectName("InputSoils")
        widgetList.append(self.InputSoils)

        # self.InputNewSoils = LutGenSoils(self, str(self.currentMapsPath.absolutePath()) +  "/" + "lucNewsoil.lut")
        # self.InputNewSoils.setObjectName("InputNewSoils")
        # widgetList.append(self.InputNewSoils)

        self.InputExpansion = LutGenExpansion(self, str(self.currentMapsPath.absolutePath()) + "/" + "expansionRates.lut")
        self.InputExpansion.setObjectName("InputExpansion")
        widgetList.append(self.InputExpansion)

        ############################

        self.ChoiceMain = ChoiceMain(self)
        self.ChoiceMain.setObjectName("ChoiceMain")
        widgetList.append(self.ChoiceMain)

        self.ChoiceGeneral = ChoiceGeneral(self, str(self.currentMapsPath.absolutePath()) + "/" + "general.lut")
        self.ChoiceGeneral.setObjectName("ChoiceGeneral")
        widgetList.append(self.ChoiceGeneral)


        self.ChoiceHoushold = ChoiceHoushold(self, str(self.currentMapsPath.absolutePath()) + "/" + "households.lut")
        self.ChoiceHoushold.setObjectName("ChoiceHoushold")
        widgetList.append(self.ChoiceHoushold)


        self.ChoiceSuit = ChoiceSuit(self, str(self.currentMapsPath.absolutePath()) + "/" + "suit.lut")
        self.ChoiceSuit.setObjectName("ChoiceSuit")
        widgetList.append(self.ChoiceSuit)


        self.ChoiceChoice = ChoiceChoice(self, str(self.currentMapsPath.absolutePath()) + "/" + "choice.lut")
        self.ChoiceChoice.setObjectName("ChoiceChoice")
        widgetList.append(self.ChoiceChoice)


        self.ChoiceWeighting = ChoiceWeighting(self, str(self.currentMapsPath.absolutePath()) + "/" + "plotqweight.lut")
        self.ChoiceWeighting.setObjectName("ChoiceWeighting")
        widgetList.append(self.ChoiceWeighting)

        #id management
        self.managementTab = Management(self)
        self.managementTab.setObjectName("managementTab")
        widgetList.append(self.managementTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "		", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        # id Burn
        self.burnTab = BurnTab(self)
        self.burnTab.setObjectName("burnTab")
        widgetList.append( self.burnTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        # id Fertiliser
        self.fertiliserTab = FertiliserTab(self)
        self.fertiliserTab.setObjectName("fertiliserTab")
        widgetList.append( self.fertiliserTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "		", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        # id manure
        self.manureTab = ManureTab(self)
        self.manureTab.setObjectName("manureTab")
        widgetList.append(self.manureTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        # id Rubber
        self.rubberTab = RubberTab(self)
        self.rubberTab.setObjectName("rubberTab")
        widgetList.append(self.rubberTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()


        self.plantationTab = PlantationTab(self)
        self.plantationTab.setObjectName("plantationTab")
        widgetList.append(self.plantationTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        self.intercroppingTab = IntercropTab(self)
        self.intercroppingTab.setObjectName("intercroppingTab")
        widgetList.append(self.intercroppingTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        #id Pruning
        self.pruningTab = PruningTab(self)
        self.pruningTab.setObjectName("pruningTab")
        widgetList.append(self.pruningTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "		", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()


        #id Irrigation
        self.irrigationTab = IrrigationTab(self)
        self.irrigationTab.setObjectName("irrigationTab")
        widgetList.append( self.irrigationTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "		", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()


        #id Physiological stress
        self.runSpecificTab = RunSpecificTab(self)
        self.runSpecificTab.setObjectName("runSpecificTab")
        widgetList.append( self.runSpecificTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        self.harvestResiduesTab = HarvestResiduesTab(self)
        self.harvestResiduesTab.setObjectName("harvestResiduesTab")
        widgetList.append( self.harvestResiduesTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        #id Land cover
        try:
            self.landuseTab = LanduseTab(self.landcoverTab, self.fertiliserTab, self.manureTab, scenarioName, self)
            self.landuseTab.setObjectName("landuseTab")
            widgetList.append( self.landuseTab)

            DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "		", "elapsed time: ", str(startTime.elapsed()))
            startTime.restart()
        except (OSError) as e:
            QMessageBox.critical(self,
                                 "Critical Error",
                                 "Sorry for this error!\n"
                                 "One reason could be that your profile path is to deep.\n"
                                 "Please copy the folder:\n%s\n"
                                 "e.g. on your desktop, restart Lucia and select the new profile path.\n"
                                 "The application will close now !"
                                 "error message: %s" % (self.currentProfilePath, str(e)))
            DebugAndLog.writeLog(str(e))
            self.close()

        #id Assimilates
        self.assimilatesTab = AssimilatesTab(self.landuseTab.getLanduseModel(), self)
        self.assimilatesTab.setObjectName("assimilatesTab")
        widgetList.append( self.assimilatesTab)
        self.assimilatesTab.setDelegate(self.landuseTab.getLanduseDelegate())

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "		", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        #id Plant NPK
        self.npkTab = NPKTab(self.landuseTab.getLanduseModel(), self)
        self.npkTab.setObjectName("npkTab")
        widgetList.append( self.npkTab)
        self.npkTab.setDelegate(self.landuseTab.getLanduseDelegate())

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "		", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        #id Plant quality
        self.plantQualityTab = PlantQualityTab(self)
        self.plantQualityTab.setObjectName("plantQualityTab")
        widgetList.append( self.plantQualityTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()


        self.canopyTab = CanopyTab(self)
        self.canopyTab.setObjectName("canopyTab")
        widgetList.append( self.canopyTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()



        #id Present vegetation
        self.successionTab = SuccessionTab(self.landuseTab.getLanduseModel(), self)
        self.successionTab.setObjectName("successionTab")
        widgetList.append( self.successionTab)
        self.successionTab.setDelegate(self.landuseTab.getLanduseDelegate())

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "		", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        # id Weeds
        self.weedsTab = WeedsTab(self)
        self.weedsTab.setObjectName("weedsTab")
        widgetList.append(self.weedsTab)

        # id Soil as modified by land use
        self.LUSOMTab = LUSOMTab(self)
        self.LUSOMTab.setObjectName("LUSOMTab")
        widgetList.append( self.LUSOMTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        #id Plant impact
        self.plantImpactTab = PlantImpactTab(self)
        self.plantImpactTab.setObjectName("plantImpactTab") 
        widgetList.append( self.plantImpactTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        # id Grassland
        self.grasslandTab = GrasslandTab(self)
        self.grasslandTab.setObjectName("GrasslandTab")
        widgetList.append(self.grasslandTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        #id Litter initialisation
        self.litterInitialisationTab = LitterInitTab(self)
        self.litterInitialisationTab.setObjectName("litterInitialisationTab")
        widgetList.append( self.litterInitialisationTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "        ", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        #id Soil
        self.soilTab = SoilTab(self.mapTab, scenarioName, self)
        self.soilTab.setObjectName("soilTab")
        widgetList.append(self.soilTab) 

        #id SoilNew
        self.soilNewTab = SoilNewTab(self.mapTab, scenarioName, self)
        self.soilNewTab.setObjectName("soilNewTab")
        widgetList.append(self.soilNewTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "		", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        #id SOM
        self.somTab = SomTab(self, self.soilTab)
        self.somTab.setObjectName("somTab")
        widgetList.append( self.somTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "		", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()
        #id Weather
        self.weatherTab = WeatherTab(self)
        self.weatherTab.setObjectName("weatherTab")
        widgetList.append( self.weatherTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "		", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        self.plantQualityTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())
        self.managementTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())
        self.runSpecificTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())
        self.irrigationTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())
        self.LUSOMTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())
        self.burnTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())
        self.harvestResiduesTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())
        self.plantImpactTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())
        self.litterInitialisationTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())
        self.rubberTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())
        self.fertiliserTab.setModel(self.landuseTab.getLanduseModel())
        self.manureTab.setModel(self.landuseTab.getLanduseModel())

        self.lutGeneratorTab.setModels(self.landuseTab.getLanduseModel(), self.soilTab.getSoilModel())
###################### Arne
        # self.lutGeneratorTab.setModels(self.landuseTab.getLanduseModel(), self.soilNewTab.getSoilModel())
#########################################################################    

        self.lutGeneratorTab.spinBox.valueChanged.connect(self.InputExpansion.update_year_with_header)

        landcover_legend_list = self.landuseTab.getLanduseModel().getSortedLegendsAsList()


        self.InputExpansion.initColumns(landcover_legend_list)
        self.InputExpansion.initRows([str("Year {}".format(s + 1)) for s in range(self.lutGeneratorTab.spinBox.value())])
#         self.InputExpansion.setMyRowCount(self.lutGeneratorTab.spinBox.value(),[str("Year {}".format(s + 1)) for s in range(self.lutGeneratorTab.spinBox.value())])

        choice_year_count = self.managementTab._spinBoxTimesteps.value() // 365
        the_general_list = [str("Year {}".format(s + 1)) for s in range(choice_year_count)]
        self.ChoiceGeneral.initRows(the_general_list)
        self.ChoiceGeneral.initColumns(None)

        self.ChoiceHoushold.initRows(None)
        self.ChoiceHoushold.initColumns(None)

        self.InputCrops.initColumns(landcover_legend_list)
        self.InputCrops.initRows(landcover_legend_list)


        self.ChoiceChoice.initColumns(None)
        self.ChoiceChoice.initRows(landcover_legend_list)

        self.ChoiceSuit.initColumns(None)
        self.ChoiceSuit.initRows(landcover_legend_list)

        self.ChoiceWeighting.initColumns(None)

        self.InputSoils.initColumns([str("Score_{}".format(s)) for s in landcover_legend_list])
        self.InputSoils.initRows(self.soilTab.getSoilModel().getSortedLegendsAsList() )


        # ### ARNE
        # self.InputNewSoils.initColumns([str("Score_{}".format(s)) for s in landcover_legend_list])
        # self.InputNewSoils.initRows(self.soilNewTab.getSoilModel().getSortedLegendsAsList() )
        # ###
        
        ###Arne -------------------------------v
        for tab in [self.InputSoils, #self.InputNewSoils, 
                    self.InputExpansion, self.InputCrops,
                    self.ChoiceChoice,self.ChoiceGeneral, self.ChoiceHoushold,
                    self.ChoiceSuit, self.ChoiceWeighting]:

            tab.restore()
            tab.initUndo()

        self.managementTab._spinBoxTimesteps.valueChanged.connect(self.ChoiceGeneral.updateRows)


        self.lutGeneratorTab.runLUTGenerator.connect(self.InputSoils.generateLUT)
        
        ######
        # self.lutGeneratorTab.runLUTGenerator.connect(self.InputNewSoils.generateLUT)       
        ######
        self.lutGeneratorTab.runLUTGenerator.connect(self.InputCrops.generateLUT)
        self.lutGeneratorTab.runLUTGenerator.connect(self.InputExpansion.generateLUT)

        self.lutGeneratorTab.pushButtonLoadMaps.clicked.connect(self.landcoverTab.loadMapsFromLUCGen)

        self.grasslandTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())
        self.weedsTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())
        self.plantationTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())
        self.intercroppingTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())
        self.pruningTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())
        self.canopyTab.setModelAndDelegate(self.landuseTab.getLanduseModel(), self.landuseTab.getLanduseDelegate())

        # id 12 OutputTab
        self.outputTab = OutputTab(self.profile, "outputTab", self)
        widgetList.append( self.outputTab)

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "\t\t", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()

        #####################
#         self.sensitivityTab = SensitivityTab(self, self.landuseTab.getLanduseModel(), self.soilTab.getSoilModel())
        self.sensitivityTab = SensitivityTab(self, self.landuseTab.getLanduseModel(), self.soilTab.getSoilModel(), self.managementTab)
        # self.sensitivityTab = SensitivityTab(self, self.landuseTab.getLanduseModel(), self.soilNewTab.getSoilModel(), self.managementTab)
        widgetList.append( self.sensitivityTab)

        self.sensitivityTab.restore()

###################################################################
#McTab#
        self.mcTab = McTab(self, self.landuseTab.getLanduseModel(), self.soilTab.getSoilModel())
        # self.mcTab = McTab(self, self.landuseTab.getLanduseModel(), self.soilNewTab.getSoilModel())
        widgetList.append(self.mcTab)

        self.mcTab.restore()
###################################################################
###################################################################
#FitCDFTab#
        self.fitCDFTab = FitCDFTab(self)
        widgetList.append(self.fitCDFTab)
###################################################################

        DebugAndLog().writeLog(widgetList[len(widgetList) -1].objectName(), "\t\t", "elapsed time: ", str(startTime.elapsed()))
        startTime.restart()


        for tab in (self.irrigationTab,
                    self.burnTab,
                    self.fertiliserTab,
                    self.manureTab,
                    self.assimilatesTab,
                    self.successionTab,
                    self.LUSOMTab,
                    self.npkTab,
                    self.plantQualityTab,
                    self.plantImpactTab,
                    self.managementTab,
                    self.litterInitialisationTab):
            self.landcoverTab.landuseMapChanged.connect(tab.resizeColumns)


        self.landuseTab.getLanduseDelegate().estimationIndexChanged.connect(self.successionTab.disableEstimationRow)
        self.landuseTab.getLanduseDelegate().estimationValueChanged.connect(self.successionTab.calculateBioMass)

        self.landcoverTab.landuseMapChanged.connect(self.landuseTab.initialLoad)
        self.mapTab.soilMapChanged.connect(self.soilTab.initialLoad)

        self.landuseTab.getLanduseModel().dataChanged.connect(self.successionTab.hideUncheckedRows)
        self.landuseTab.getLanduseModel().dataChanged.connect(self.rubberTab.hideUncheckedRows)
        self.landuseTab.getLanduseModel().dataChanged.connect(self.weedsTab.hideUncheckedRows)
        self.landuseTab.getLanduseModel().dataChanged.connect(self.grasslandTab.hideUncheckedRows)
        self.landuseTab.getLanduseModel().dataChanged.connect(self.plantationTab.hideUncheckedRows)
        self.landuseTab.getLanduseModel().dataChanged.connect(self.intercroppingTab.hideUncheckedRows)
        self.landuseTab.getLanduseModel().dataChanged.connect(self.canopyTab.hideUncheckedRows)
        self.landuseTab.getLanduseModel().dataChanged.connect(self.irrigationTab.hideUncheckedRows)
        self.landuseTab.getLanduseModel().dataChanged.connect(self.fertiliserTab.hideUncheckedRows)
        self.landuseTab.getLanduseModel().dataChanged.connect(self.manureTab.hideUncheckedRows)
        self.landuseTab.getLanduseModel().dataChanged.connect(self.burnTab.hideUncheckedRows)
##       self.landuseTab.getLanduseModel().dataChanged.connect(self.harvestResiduesTab.hideUncheckedRows)
        self.landuseTab.getLanduseModel().dataChanged.connect(self.managementTab.validateSlashingDay)


        self.landuseTab.checkBoxTwo.toggled.connect(self.plantQualityTab.setEnabled)
        self.landuseTab.checkBoxOne.toggled.connect(self.litterInitialisationTab.setEnabled)
        # self.landuseTab.checkBoxOne.toggled.connect(self.litterInitialisationTab.testFunc)
        self.soilTab.checkBoxOne.toggled.connect(self.somTab.setEnabled)
        self.soilTab.checkBoxOne.toggled.connect(self.somTab.my_setEnabled)

        #this is to initialize fertiliserTab
        self.landuseTab.landuseModel.dataChanged.emit(self.landuseTab.landuseModel.index(0,0), self.landuseTab.landuseModel.index(0,0))
        # this connection should called late to prevent that the management tab will be set as "dirty" during initialisation...
        self.landuseTab.getLanduseModel().dataChanged.connect(self.managementTab.setDirty)

        #Soil geht Soil auf Vertical
        self.soilTab.getSoilModel().dataChanged.connect(self.InputSoils.addVerticalHeader)
        # self.soilNewTab.getSoilModel().dataChanged.connect(self.InputNewSoils.addVerticalHeader)        

        self.landuseTab.getLanduseModel().dataChanged.connect(self.InputSoils.addHorizontalHeader)
        #Crops gehen Landuses auf Vertical
        self.landuseTab.getLanduseModel().dataChanged.connect(self.InputCrops.addVerticalHeader)

        self.landuseTab.getLanduseModel().dataChanged.connect(self.InputCrops.update_horizontal_header)

        #Expansions gehen Landuses auf Horizontal
        self.landuseTab.getLanduseModel().dataChanged.connect(self.InputExpansion.addHorizontalHeader)


        self.landuseTab.getLanduseModel().dataChanged.connect(self.ChoiceSuit.addVerticalHeader)

        self.landuseTab.getLanduseModel().dataChanged.connect(self.ChoiceChoice.addVerticalHeader)

        self.soilTab.getSoilModel().rowsRemoved.connect(self.InputSoils.removeRow)
        ###
        # self.soilNewTab.getSoilModel().rowsRemoved.connect(self.InputNewSoils.removeRow)
        ###
        self.landuseTab.getLanduseModel().rowsRemoved.connect(self.InputSoils.removeColumn)
        #
        self.landuseTab.getLanduseModel().rowsRemoved.connect(self.InputCrops.removeRow)
        self.landuseTab.getLanduseModel().rowsRemoved.connect(self.InputCrops.removeColumn)
        #
        self.landuseTab.getLanduseModel().rowsRemoved.connect(self.InputExpansion.removeColumn)

        return widgetList, scenarioName

    def restore(self):
        size = Settings().read("MainWindow/Size", QSize(600,500))
        if size.__class__.__name__ == 'QVariant':
            size = size.toSize()
        self.resize(size)

        position = Settings().read("MainWindow/Position", QPoint(0,0))
        if position.__class__.__name__ == 'QVariant':
            position = position.toPoint()
        self.move(position)
        
        state = Settings().read("MainWindow/State", None)
        if state is not None:
            if state.__class__.__name__ == 'QVariant':
                state = state.toByteArray()
            self.restoreState(state)

        # geometry = Settings().read("MainWindow/Geometry")
        # if geometry.__class__.__name__ == 'QVariant':
        #     geometry = geometry.toByteArray()
        # self.restoreGeometry(geometry)

        show_select_profile = qt_to_bool(Settings().read("show_select_profile", "True"))
        self.actionShow_profile_dialog_at_startup.setChecked(show_select_profile)

    def switchProfile(self, askForSaving=True):
        Settings().write("show_select_profile", "True")
        DebugAndLog().dBug(__name__, "switchProfile")
        if askForSaving:
            if self.save(True):
                QApplication.exit(2)
        else:
            QApplication.exit(2)

    def closeEvent(self, event):
        DebugAndLog().dBug(__name__, "closeEvent")
        if self.save(True):
            QApplication.exit(0)
        else:
            event.ignore()


    #===========================================================================
    # def closeEvent(self, event):
    #     DebugAndLog().dBug(__name__, "closeEvent")
    #     if self.save():
    #         QApplication.exit(0)
    #     else:
    #         event.ignore()
    #===========================================================================

    def saveCalledByAction(self):
        self.save(True)

    def _save(self, dontAskUser=True, showProgress=True):
        DebugAndLog().writeLog("\n\nMainWindow.save(): ############# START ################\n")
        progressBar = QProgressBar(self)
        progressBar.resize(200, 30)
        progressBar.setAlignment(Qt.AlignHCenter)
        #self.pos().x() +
        #self.pos().y() +
        x = ( (self.size().width () / 2)) - progressBar.size().width() / 2
        y = ( (self.size().height() / 2)) - progressBar.size().height() / 2
        progressBar.move(x, y)
#         progressBar.resize (self.size() / 8)
#         progressBar.setRange(0, len(self.tabList) * len(self.tabList[0]))
        if len(self.tabList):
            progressBar.setRange(0,  len(self.tabList[0]))
        else:
            progressBar.setRange(0,  0)
        if showProgress:
            progressBar.show()
        self.mainWindowSave()

        progressbarValue = progressBar.value() + 1
        progressBar.setValue(progressbarValue)
        # TODO
        # here we still have to handle the situation of no tree having been created
#            if self.currentTreeWidgetId > 0:
#                if len(self.tabList) >= self.currentTreeWidgetId:
#                    self.currentTreeWidgetId -= 1
        scenario = self.tabList[self.currentTreeWidgetId]
        DebugAndLog().writeLog("scenarioId=", str(self.currentTreeWidgetId))
        for tab in scenario:
            # print("save: " + str(tab.objectName()))
            progressbarValue = progressBar.value() + 1
            progressBar.setValue(progressbarValue)

            try:
                if not dontAskUser:
                    # for debugging if tab must be saved without reason set breakpoint to
                    # "pass" and the tab Object you need
                    if tab.objectName() == "InputCrops":
                        pass
                    if tab.isDirty() or self.dirty:
                        if tab.isDirty():
                            debug_out = "Save {} is dirty: True".format(tab.objectName())
                        else:
                            debug_out = "Save MainWindow is dirty: True"
                        DebugAndLog().writeLog(debug_out)
                        reply = QMessageBox.question(self,
                                                     "Save settings",
                                                     "Save settings changes\nin current scenario?"
                                                     "\n" + self.getScenarioSettingsFile().fileName(),
                                     QMessageBox.Ok, QMessageBox.No, QMessageBox.Cancel)
                        if reply == QMessageBox.Ok:
                            dontAskUser = True
                            self.dirty = False
                            if not showProgress:
                                # if the user switches between scenarios, he should only see
                                # the progress if somenthing changed
                                progressBar.show()
#                                 print(tab.objectName())
                            _saved = tab.saveMe()
                            if not _saved:
                                QMessageBox.information(self, "Information", "Tab %s not saved!" % str(tab.objectName()))
                        elif reply == QMessageBox.Cancel:
                            progressBar.hide()
                            return False
                        elif reply == QMessageBox.No:
                            progressBar.hide()
                            return True
                if dontAskUser:
                    savingSuccessful = tab.saveMe()
                    if not savingSuccessful:
                        QMessageBox.information(self, "Information", "Tab %s not saved!" % str(tab.objectName()))

                    if tab.objectName() == "mapTab":
                        # then do also save the landcoverTab to create the asciifiles of the testpointmap
                        # self.landcoverTab.saveMe()
                        pass
                    DebugAndLog().writeLog(tab.objectName(), ": savingSuccessful=", str(savingSuccessful))
            except (AttributeError) as e:
                print('Error while saving tab %s:' % str(tab.objectName()), e)
                DebugAndLog().writeLog("Tab does not implement a save function ...", str(e))

        progressBar.hide()
        DebugAndLog().writeLog("MainWindow.save(): ############# END ################\n\n\n")

        return True

    def save(self, dontAskUser=True, showProgress=True):
        try:
#            return self._save(dontAskUser=dontAskUser, showProgress=showProgress)

            # self.createOutputFiles has _save in it
            # this will also update the lut files
            # if only _save is called then no lut files are updated or created
            return self.createOutputFiles(dontAskUser=dontAskUser, showProgress=showProgress)
        except Exception as msg:
            QMessageBox.information(self, "Information",
                                    'An error occurred while saving:\n' + str(msg),
                                    QMessageBox.Ok)
        return False

    def mainWindowSave(self):
        Settings().write("profile_path", qt_to_str(self.profile.getCurrentProfilePath()))
        Settings().write("MainWindow/Size", self.size())
        Settings().write("MainWindow/Position", self.pos())
        Settings().write("MainWindow/State", self.saveState())
        #Settings().write("MainWindow/Geometry", self.geometry())
        Settings().write("last_opened_item", self.tabWidget.currentIndex())

    def changeScenarioName(self):
#        print("changeScenarioName hat Return-Anweisung")
#        return
        ok = False
        newName = ""
        while True:
            newName , ok = QInputDialog.getText(self, "Change scenario name", "Insert new name", QLineEdit.Normal)
            if not ok or newName != "":
                break
            elif newName == "" and ok:
                QMessageBox.critical(self,
                            "Error",
                            "Name should be something\nplease try again:")
        if ok and self.treeWidgetItem:
            mainDom = self.profile.getDom(self.profile.getMainXMLFile())
            nodeList = mainDom.elementsByTagName("scenario")
            for i in range(nodeList.count()):
                #.toElement().tagName()
                n = nodeList.item(i)
                scenarioAttribute = n.attributes()

                for i in range(scenarioAttribute.count()):
                    if scenarioAttribute.item(i).nodeName() == "name":
                        if scenarioAttribute.item(i).nodeValue() == self.oldScenarioName:
                            scenarioAttribute.item(i).setNodeValue(newName)
                            self.treeWidgetItem.setText(0, newName)
                            if self.currentScenarioDir.rename(self.currentProfilePath + "/" + self.oldScenarioName,
                                                           self.currentProfilePath + "/" + newName):

                                self.profile.writeDom(self.profile.getMainXMLFile(), mainDom)
                                self.currentScenarioDir.setPath(self.currentProfilePath + "/" + newName)
                                for i in range(len(self.scenarioList)):
                                    if self.scenarioList[i] == self.oldScenarioName:
                                        self.scenarioList[i] = newName
                                        self.currentScenarioName = newName


def show_error(msg, icon, details=''):
    '''
    Show an error message box
    '''
    widget = QWidget()
    err_box = QMessageBox(widget)
    err_box.setIcon(icon)
    err_box.setText(msg)
    err_box.setWindowTitle('Error')
    err_box.setDetailedText('The details are as follow:\n' + details)
    err_box.setStandardButtons(QMessageBox.Ok)
    err_box.exec_()
    return
