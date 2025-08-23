from PyQt5 import QtGui, QtCore
import os

from . import ui_LandcoverSoilDefaults_Editor
import sys
sys.path.append("..")
sys.path.append("../..")
from src.configuration.SaveSettings import Settings

from subprocess import Popen
import time

mkpy_file_path = "./src/mkpyqt.py"
currentPath = os.getcwd()
os.chdir("../../")
#if os.path.exists(mkpy_file_path):
#    argument_list = ['p:\_Python27\python.exe', mkpy_file_path, "-r"]
#    Popen(argument_list, cwd=os.getcwd())


#     execfile(mkpy_file_path,  )
    
os.chdir(currentPath)
class LandcoverSoilDefaults_Editor(QtGui.QDialog, ui_LandcoverSoilDefaults_Editor.Ui_LandcoverSoilDefaults_Editor):
    '''
    classdocs
    '''


    def __init__(self,parent=None):
        '''
        Constructor
        '''
        super(LandcoverSoilDefaults_Editor, self).__init__(parent)
        self.setupUi(self)
        self.show()
        self.labelCurrentPath.setText("Current selected path: {}".format('None'))
        self.lastDefaultDirLoad = r'P:\LaDanta_IC_tests_0803\LaDanta_IC_tests\Three_LU\maps'#os.getcwd()
        
        self.listWidgetClasses.itemClicked.connect(self.load_file_content)
        self.pushButton.clicked.connect(self.load_default)
        
    def load_file_content(self, a_list_widget_item):
        file_name = a_list_widget_item.text()
        file = os.path.join(str(self.lastDefaultDirLoad), str(file_name))
        if os.path.isfile(file):
            self.read_parameters_from_file(file)
            self.read_description_from_file(file)
        
    def read_description_from_file(self, a_file):
        a_list = []
        file = QtCore.QFile(a_file)
        xml_node = "description"
        a_list = Settings.readTabData(xml_node, file)
        if len(a_list) == 0:
            Settings.saveTabDataDefaults("landuseObject", file, "landuseObject", "save_this")
            
        
        
    def read_parameters_from_file(self, a_file):
        file = QtCore.QFile(a_file)
        xml_node = "soilObject" if ".soil" in file.fileName() else "landuseObject"
        a_list = []
        a_dict = {}
        a_list = Settings.readTabData(xml_node, file)
        if len(a_list) == 1:
            a_dict = a_list[0]
        
        a_list = []
        for k, v in a_dict.items():
            a_list.append("Parameter: {} : Value: {}".format(k, v)) 

        self.listWidgetParameters.clear()
        self.listWidgetParameters.addItems(a_list)
        
    def get_file_names(self, a_list):
        a_new_list = []
        for file in a_list: 
            if not os.path.isdir(file):
                file_name = os.path.basename(str(file))
                a_new_list.append(file_name)
            
        return a_new_list
    
    def load_defaults_in_list_widget(self, a_list):
        self.listWidgetClasses.clear()
        self.listWidgetClasses.addItems(a_list)
        
    
    def load_default(self):
        fnames = []
        fnames = QtGui.QFileDialog.getOpenFileNames(self, "Load default or preconfigured land cover",
                                             self.lastDefaultDirLoad, "Select  file (*.land *.soil)")
        fnames = fnames[0]
        if len(fnames) > 0:  
            a_file = str(fnames[0])
            self.lastDefaultDirLoad = os.path.dirname(a_file)
            self.labelCurrentPath.setText("Current selected path: {}".format(self.lastDefaultDirLoad))
            
            
        self.load_defaults_in_list_widget(self.get_file_names(fnames))    
        return 
        
#          fname = None
#         tableView = self.tableViewObjectList
#         if self.tableViewParaList.hasFocus():
#             tableView = self.tableView2
#         if not index:
#             index = tableView.currentIndex()
#         if not index.isValid():
#             QMessageBox.information(self, "Information", "Please select one land cover")
#             return
# 
#         if self.parent.getScenarioPath().endswith("settings.xml"):
#             self.parent.getScenarioPath().replace("settings.xml", "")
# 
#         fname = QFileDialog.getOpenFileName(self, "Load default or preconfigured land cover",
#                                             self.lastDefaultDirLoad, "Select  file (*.land)")
#         if fname:
# 
#             reply = QMessageBox.question(self, "Confirm", "This will override all values in this land cover !\nAre you sure ?",
#                              QMessageBox.Yes, QMessageBox.No)
#             if reply == QMessageBox.Yes:
#                 self.lastDefaultDirLoad = QDir().absoluteFilePath(fname)
#                 file = QFile(fname)
#                 self.landuseModel.loadFile(Settings.readTabData("landuseObject", file), index.row())
#         return       
        
if __name__ == "__main__":
    app = QtGui.QApplication([])

    d = LandcoverSoilDefaults_Editor()
    d.show()
    d.raise_()

    app.exec_()