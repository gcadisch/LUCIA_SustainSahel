from __future__ import unicode_literals

from PyQt5.QtWidgets import QPushButton, QLineEdit, QLabel, QDoubleSpinBox, QSpinBox

class Styles(object):
    def __init__(self):
        self.lineEditRed = """QLineEdit {background-color: rgb(255,0,0);}"""
        self.labelGreen = """QLabel {background-color: rgb(173,255,47);} """
        self.labelGreenLabel = """QLabel {color: rgb(173,255,47);} """
        self.labelRed = """QLabel {background-color: rgb(255,0,0);}"""
        self.buttonGreen = """QPushButton {color: rgb(0,0,0); background-color: rgb(173,255,47);}"""
        self.doubleSpinBoxRed = """QDoubleSpinBox {background-color: rgb(255,0,0);}"""
        self.spinBoxRed = """QSpinBox {color: rgb(255,0,0);}"""
        
        self.checkBoxGreen = """QCheckBox {background-color: rgba(173,255,47, 120);} """
        self.checkBoxRed = """QCheckBox {background-color: rgba(255,0,0, 120);}"""
              
        self.tabBarBlackGrey = """QTabBar::tab:selected { color: black } QTabBar::tab:!selected { color: grey}"""
        self.tabBarRed = """QTabBar::tab:selected { color: red } QTabBar::tab:!selected { color: red}"""
        self.comboBoxGreen = """QComboBox {background-color: rgba(202,255,112, 120);}"""
        self.comboBoxRed = """QComboBox {background-color: rgba(255,0,0, 120);}"""
####################### DEFAULT ##########################################
#        self.defaultButton = QPushButton().styleSheet() 
#        self.defaultLineEdit = QLineEdit().styleSheet()
#        self.defaultLabel = QLabel().styleSheet()
#        self.defaultDoubleSpinBox = QDoubleSpinBox().styleSheet()
#        self.defaultSpinBox = QSpinBox().styleSheet()
#        self.defaultComboBox = QSpinBox().styleSheet()