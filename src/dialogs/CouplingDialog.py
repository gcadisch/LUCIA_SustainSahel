from PyQt5.QtWidgets import QDialog, QCheckBox, QButtonGroup, QVBoxLayout
from PyQt5.QtCore import pyqtSlot
from PyQt5.Qt import Qt, QWidget


from . import ui_CoupledModelWidget
from . import ui_CouplingRunDialog
from . import ui_ServerClientConfigWidget


class ServerClientConfigWidget(QWidget, ui_ServerClientConfigWidget.Ui_Form):
    def __init__(self, parent=None):
        super(ServerClientConfigWidget, self).__init__(parent)
        self.setupUi(self)
        self.lineEdit.setPlaceholderText("localhost")
        self.groupBoxServer.setEnabled(False)
        self.groupBoxClient.setEnabled(False)

    def getServerConfig(self):
        a_dict = {}
        if len(self.lineEdit.text()) == 0:
            address = self.lineEdit.placeholderText()
        else:
            address = self.lineEdit.text()

        a_dict["server_address"] = "{0}".format(address)
        a_dict["server_port"] = "{0}".format(self.spinBoxServerPort.value())
        return a_dict

    def getClientConfig(self):
        a_dict = {}
        a_dict["client_port"] = "{0}".format(self.spinBoxClientPort.value())
        return a_dict


class CoupledModelRunWidget(QWidget, ui_CoupledModelWidget.Ui_Form):
    def __init__(self, parent=None, serverConfig=None, additionalConfigDict={}):
        super(CoupledModelRunWidget, self).__init__(parent)
        self.parent = parent
        self.setupUi(self)
        self.serverConfig = serverConfig
        self.groupBoxServerClient.setEnabled(False)
        self.groupBox.setEnabled(False)
#         self.radioButtonSelected.setEnabled(False)
        self.description = ""
#         self.radioButtonSelected.clicked.connect(self.enable_me_and_myself)
        self.parent.bg.buttonClicked.connect(self.enable_me_and_myself)
        self.bg = QButtonGroup(self)
        self.bg.addButton(self.radioButtonServer)
        self.bg.addButton(self.radioButtonClient)

        self.spinBoxManual.setRange(1, 365)
        
        self.additionalConfigDict = additionalConfigDict

#         self.bg.buttonClicked.connect(self.changeRadioButtonName)

#     @pyqtSlot(QAbstractButton)
#     def changeRadioButtonName(self, buttonId):
#         for b in self.bg.buttons():
#             b.setText("Client")
#         buttonId.setText("Server")

    def setDescription(self, text):
        self.description = text

    #@pyqtSlot(bool)
    def enable_me_and_myself(self, btn):
        enable_value = self.radioButtonSelected.isChecked()
        # print(value)
        # enable_value = False
        # if value == self.radioButtonSelected:
        #     enable_value  = True
        self.groupBoxServerClient.setEnabled(enable_value)
        self.groupBox.setEnabled(enable_value)

#     @pyqtSlot(bool)
#     def coupling_disable(self, value):
#         self.radioButtonSelected.setEnabled(not value)

    @pyqtSlot(bool)
    def coupling_enabled(self, value):
        self.radioButtonSelected.setEnabled(value)

    def getPeriod(self):
        a_dict = {}
        a_dict["coupling_sequence"] = 0
        period = ""
        if self.radioButtonSetting1.isChecked():
            period = "daily"
        elif self.radioButtonSetting2.isChecked():
            period = "yearly"
        elif self.radioButtonSetting3.isChecked():
            period = "manual"
            sequence = "{0}".format(self.spinBoxManual.value())
            a_dict["coupling_sequence"] = sequence

        a_dict["coupling_period"] = period
        return a_dict

    def getConfig(self):
        a_dict = {"ModelName": "{0}".format(self.description).strip()}

        if not self.radioButtonSelected.isChecked():
            a_dict["RunModel"] = "False"
            return a_dict
        a_dict["RunModel"] = "True"
        if self.radioButtonClient.isChecked():
            a_dict.update(self.getPeriod())
            a_dict.update(self.serverConfig.getServerConfig())
            a_dict["client"] = "True"
        elif self.radioButtonServer.isChecked():
            a_dict.update(self.getPeriod())
            a_dict.update(self.serverConfig.getServerConfig())
            a_dict["server"] = "True"
            
        a_dict.update(self.additionalConfigDict)
        return a_dict
    
    
class CouplingDialog(QDialog, ui_CouplingRunDialog.Ui_Dialog):
    def __init__(self, parent=None):
        super(CouplingDialog, self).__init__(parent)
        self.setupUi(self)

#         self.buttonBox.clicked.connect(self.exit_dialog)

        _sty = ("QCheckBox { color: darkgreen; font: bold 14px; } "
                "QCheckBox::indicator { width: 20px; height: 20px;}")

        self.serverConfig = ServerClientConfigWidget(self)
        self.serverConfig.hide()

        self.bg = QButtonGroup(self)
        
        self.lucia = CoupledModelRunWidget(self, self.serverConfig)
        self.bg.addButton(self.lucia.radioButtonSelected)
        
        self.lucia.radioButtonServer.setChecked(True)
        self.lucia.radioButtonClient.setChecked(True)
        self.lucia.radioButtonSetting1.setChecked(True)
        self.lucia.radioButtonClient.setEnabled(False)
        self.lucia.radioButtonServer.setEnabled(False)
        self.lucia.radioButtonSetting1.setEnabled(False)
        self.lucia.radioButtonSetting3.setEnabled(False)
        self.lucia.radioButtonSetting2.setEnabled(False)
        self.lucia.spinBoxManual.setValue(1)
        self.lucia.spinBoxManual.setEnabled(False)
        self.lucia.groupBox.hide()
        self.lucia.groupBoxServerClient.hide()

        self.luciaMPMAS = CoupledModelRunWidget(self, self.serverConfig)
        self.bg.addButton(self.luciaMPMAS.radioButtonSelected)
        self.luciaMPMAS.radioButtonClient.setChecked(True)
        self.luciaMPMAS.radioButtonSetting3.setChecked(True)
        self.luciaMPMAS.radioButtonServer.setEnabled(False)
        self.luciaMPMAS.spinBoxManual.setValue(305)
        self.luciaMPMAS.groupBox.hide()
        self.luciaMPMAS.groupBoxServerClient.hide()
        
        self.luciaMLL = CoupledModelRunWidget(self, self.serverConfig, {"LandCoverMPMAS=": 'mpmas_LU0.map'})
        self.bg.addButton(self.luciaMLL.radioButtonSelected)
        self.luciaMLL.radioButtonClient.setChecked(True)
        self.luciaMLL.radioButtonSetting1.setChecked(False)  # AFRC
        self.luciaMLL.radioButtonSetting2.setChecked(True)   # GFE
        self.luciaMLL.radioButtonSetting3.setChecked(False)
        self.luciaMLL.radioButtonServer.setEnabled(False)
        self.luciaMLL.spinBoxManual.setValue(365)
#         self.luciaMLL.spinBoxManual.setEnabled(False)
        self.luciaMLL.radioButtonSetting1.setEnabled(False)   # AFRC
        self.luciaMLL.radioButtonSetting2.setEnabled(False)   # GFE
        self.luciaMLL.radioButtonSetting3.setEnabled(False)
        self.luciaMLL.radioButtonSetting3.setText("Yearly at day:")
        self.luciaMLL.groupBoxServerClient.hide()
#         self.luciaMLL.groupBox.hide()

        self.luciaMLL.line_2.hide()
        self.luciaMLL.radioButtonSetting3.hide()
        self.luciaMLL.spinBoxManual.hide()
        self.luciaMLL.label.hide()

        self.choice = CoupledModelRunWidget(self, self.serverConfig)
        self.bg.addButton(self.choice.radioButtonSelected)
        self.choice.radioButtonClient.setChecked(True)
        self.choice.radioButtonSetting1.setChecked(True)

        self.choice.radioButtonClient.setEnabled(False)
        self.choice.radioButtonServer.setEnabled(False)

        self.choice.groupBoxServerClient.hide()
        self.choice.line.hide()
        self.choice.line_2.hide()

        self.choice.radioButtonSetting1.setEnabled(False)
        self.choice.radioButtonSetting3.setEnabled(False)
        self.choice.radioButtonSetting2.setEnabled(False)

        self.choice.radioButtonSetting1.hide()
        self.choice.radioButtonSetting3.setEnabled(False)
        self.choice.radioButtonSetting2.hide()

        self.choice.radioButtonSetting3.setChecked(True)
        self.choice.radioButtonSetting3.setText("Julian exchange date is the: ")
        self.choice.spinBoxManual.setValue(365)

        self.luciaLIVSIM = CoupledModelRunWidget(self, self.serverConfig)
        self.bg.addButton(self.luciaLIVSIM.radioButtonSelected)
        self.luciaLIVSIM.radioButtonClient.setChecked(True)
        self.luciaLIVSIM.radioButtonSetting1.setChecked(True)
        
        self.luciaLIVSIM.radioButtonSetting1.setEnabled(False)   # AFRC
        self.luciaLIVSIM.radioButtonSetting2.setEnabled(True)    # GFE
        self.luciaLIVSIM.radioButtonSetting3.setEnabled(False)

        self.luciaLIVSIM.line_2.hide()
        self.luciaLIVSIM.radioButtonSetting3.hide()
        self.luciaLIVSIM.spinBoxManual.hide()
        self.luciaLIVSIM.label.hide()

        self.lutgen = CoupledModelRunWidget(self)
        self.bg.addButton(self.lutgen.radioButtonSelected)

        
        
#         self.bg.buttonClicked.connect(self.lucia.enable_me_and_myself)
#         self.choice.radioButtonSelected.clicked.connect(self.lucia.enable_me_and_myself)
#         self.choice.radioButtonSelected.clicked.connect(self.luciaMPMAS.enable_me_and_myself)
#         self.choice.radioButtonSelected.clicked.connect(self.luciaMLL.enable_me_and_myself)
#         self.choice.radioButtonSelected.clicked.connect(self.luciaLIVSIM.enable_me_and_myself)


#         self.choice.radioButtonSelected.clicked.connect(self.lucia.coupling_disable)
#         self.choice.radioButtonSelected.clicked.connect(self.luciaMPMAS.coupling_disable)
#         self.choice.radioButtonSelected.clicked.connect(self.luciaMLL.coupling_disable)
#         self.choice.radioButtonSelected.clicked.connect(self.luciaLIVSIM.coupling_disable)

###### LIVSIM

#         self.luciaLIVSIM.radioButtonSelected.clicked.connect(
#                 self.lucia.coupling_disable)
#         self.luciaLIVSIM.radioButtonSelected.clicked.connect(
#                 self.luciaMPMAS.coupling_disable)
#         self.luciaLIVSIM.radioButtonSelected.clicked.connect(
#                 self.choice.coupling_disable)
#         self.luciaLIVSIM.radioButtonSelected.clicked.connect(
#                 self.luciaMLL.coupling_disable)
# 
#         self.lucia.radioButtonSelected.clicked.connect(self.choice.coupling_disable)
#         self.lucia.radioButtonSelected.clicked.connect(
#                 self.luciaLIVSIM.coupling_disable)
#         self.lucia.radioButtonSelected.clicked.connect(
#                 self.luciaMPMAS.coupling_disable)
#         self.lucia.radioButtonSelected.clicked.connect(
#                 self.luciaMLL.coupling_disable)
# 
#         self.luciaMPMAS.radioButtonSelected.clicked.connect(self.lucia.coupling_disable)
#         self.luciaMPMAS.radioButtonSelected.clicked.connect(self.choice.coupling_disable)
#         self.luciaMPMAS.radioButtonSelected.clicked.connect(
#                 self.luciaLIVSIM.coupling_disable)
#         self.luciaMPMAS.radioButtonSelected.clicked.connect(
#                 self.luciaMLL.coupling_disable)
# 
#         self.luciaMLL.radioButtonSelected.clicked.connect(self.lucia.coupling_disable)
#         self.luciaMLL.radioButtonSelected.clicked.connect(self.choice.coupling_disable)
#         self.luciaMLL.radioButtonSelected.clicked.connect(
#                 self.luciaLIVSIM.coupling_disable)
#         self.luciaMLL.radioButtonSelected.clicked.connect(
#                 self.luciaMPMAS.coupling_disable)

        # why are we having this radioButtonSelectedCoupled when it is hidden?

#         self.radioButtonSelectedCoupled.clicked.connect(
#                 self.lucia.coupling_enabled)
#         self.radioButtonSelectedCoupled.clicked.connect(self.luciaMPMAS.coupling_enabled)
#         self.radioButtonSelectedCoupled.clicked.connect(self.luciaMLL.coupling_enabled)
#         self.radioButtonSelectedCoupled.clicked.connect(self.choice.coupling_enabled)
#         self.radioButtonSelectedCoupled.clicked.connect(
#                 self.luciaLIVSIM.coupling_enabled)
#         self.radioButtonSelectedCoupled.clicked.connect(
#                 self.serverConfig.groupBoxServer.setEnabled)
#         self.radioButtonSelectedCoupled.clicked.connect(
#                 self.serverConfig.groupBoxClient.setEnabled)
#         self.radioButtonSelectedCoupled.animateClick(10)
        
        
        
        
        

        ljust_value = 20
        ljust_fill = " "
        self.lutgen.groupBoxServerClient.hide()
        self.lutgen.groupBox.hide()
        self.lutgen.radioButtonSelected.setText("LUC Generator".ljust(ljust_value, ljust_fill))
        self.choice.radioButtonSelected.setText("Lucia against Choice".ljust(ljust_value, ljust_fill))

        try:
            # setting livsim coupling
            self.luciaLIVSIM.radioButtonSelected.setText(
                    "Couple with LivSim".ljust(ljust_value, ljust_fill))
            self.luciaLIVSIM.groupBoxServerClient.hide()
            #_liv_sim_title = 'Run Period (Fixed to End of Month)'
            #self.luciaLIVSIM.groupBox.setTitle(_liv_sim_title)
            self.luciaLIVSIM.radioButtonSetting1.setDisabled(True)
            self.luciaLIVSIM.radioButtonSetting2.setDisabled(True)
            self.luciaLIVSIM.radioButtonSetting3.setDisabled(True)
            self.luciaLIVSIM.spinBoxManual.setDisabled(True)
            self.luciaLIVSIM.radioButtonSetting1.setChecked(False)  # AFRC
            self.luciaLIVSIM.radioButtonSetting2.setChecked(True)   # GFE
            self.luciaLIVSIM.radioButtonSetting3.setChecked(False)
            self.luciaLIVSIM.spinBoxManual.setValue(0)
            self.luciaLIVSIM.radioButtonSelected.setText("Lucia against LIVSIM".ljust(ljust_value, ljust_fill))

            self.lucia.radioButtonSelected.setText("Lucia only".ljust(ljust_value))
            self.lucia.radioButtonSelected.setChecked(True)
            self.luciaMPMAS.radioButtonSelected.setText("Lucia against MPMAS".ljust(ljust_value, ljust_fill))
            
            self.luciaMLL.radioButtonSelected.setText("Lucia against MPMAS and LIVSIM".ljust(ljust_value, ljust_fill))
            self.lucia.setDescription("Lucia")
            self.luciaMPMAS.setDescription("MPMAS")
            self.luciaMLL.setDescription("MLL")
            self.choice.setDescription("Choice")
            self.luciaLIVSIM.setDescription("LivSim")
        except Exception as msg:
            print('Error in luciaLIVSIM:', msg)

        column = 0
        row = 1
        self.gridLayout.addWidget(self.lucia, row, column, 1, 3, Qt.AlignLeft)
        row += 1
        self.gridLayout.addWidget(self.luciaMLL, row, column, 1, 3, Qt.AlignLeft)
        row += 1
        self.gridLayout.addWidget(self.luciaMPMAS, row, column, 1, 3, Qt.AlignLeft)
        row += 1
        self.gridLayout.addWidget(self.luciaLIVSIM, row, column, 1, 3, Qt.AlignLeft)
        row += 1
        self.gridLayout.addWidget(self.choice, row, column, 1, 3, Qt.AlignLeft)
        row += 1
        self.gridLayout.addWidget(self.lutgen, row, column, 1, 3, Qt.AlignLeft)
        row += 1
        self.gridLayout.addWidget(self.serverConfig, row, column, 1, 3, Qt.AlignLeft)

#         self.lucia.coupling_enabled(True)
#         self.choice.coupling_disable(True)
#         self.luciaLIVSIM.coupling_disable(True)
#         self.luciaMPMAS.coupling_disable(True)
#         self.luciaMLL.coupling_disable(True)
        return

    def getAllConfigurations(self):
        return [self.luciaMPMAS.getConfig(),
                self.luciaMLL.getConfig(),
                self.lucia.getConfig(),
                self.choice.getConfig(),
                self.luciaLIVSIM.getConfig(),
                self.lutgen.getConfig()]

    def getServerConfig(self):
        key = "server"
        ret = {}
        for conf in self.getAllConfigurations():
            if ((key in conf) and
                (conf[key] == "True")):
                conf['coupling'] = 'True'
                ret = conf
                break
        return ret

    def getClientConfig(self):
        key = "client"
        ret = {}
        for conf in self.getAllConfigurations():
            if ((key in conf) and
                (conf[key] == "True")):
                conf['coupling'] = 'True'
                ret = conf
                break
        return ret

#     @pyqtSlot(QAbstractButton)
    def exit_dialog(self):
        print(self.luciaMPMAS.getConfig())
        print(self.luciaMLL.getConfig())
        print(self.lucia.getConfig())
        print(self.choice.getConfig())
        print(self.luciaLIVSIM.getConfig())
        print(self.lutgen.getConfig())
