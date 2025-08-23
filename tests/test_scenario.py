import unittest
import os
import zipfile
import shutil
import filecmp
from PyQt4.QtCore import SIGNAL, QFile, QDir, QPoint, QSize, QTime, QTimer, QProcess, QObject, pyqtSlot
from src.core.utils import qt_to_str

# preamble to allow importing of modules relative to base folder
import os, sys, inspect
currentdir = os.path.abspath(inspect.getfile(inspect.currentframe()))
basedir = os.path.dirname(os.path.dirname(currentdir))
sys.path.insert(0,basedir) 


import src.globals.landuse as LC
from src.data.LanduseData import LanduseData
from src.configuration.SaveSettings import Settings
from src.lupy.lucia_run_base import LuciaRunBase
from src.lupy.lucia import LuPy, get_stand_alone_parameter
from src.pypcrastermap import PcrasterMap


class DebugPrinter(QObject):
    @pyqtSlot('QString')
    def onMessage(self, text):
        print(str(text))
debug_printer = DebugPrinter()

class TestScenario(unittest.TestCase):
 
    def setUp(self):
        if os.path.isdir('./valrepeat'):
            shutil.rmtree('./valrepeat')

        # sanity check -- make sure test scenario does not exist
        if os.path.isdir('./valrepeat'):
            self.fail("valrepeat directory already exists")
            
        # unzip scenario
        zip = zipfile.ZipFile('./valrepeat.zip', 'r')
        zip.extractall('./')
        zip.close()

        self.settings_file = './valrepeat/settings.xml'
        self.maps_dir = './valrepeat/maps'

        pcraster_path = qt_to_str(Settings().read('pcraster_folder_path', ''))

        cwd = os.getcwd()
        os.chdir(self.maps_dir)
        self.parameters = get_stand_alone_parameter(os.path.abspath('.'))
        self.parameters["pcraster_folder_path="] = pcraster_path
        os.chdir(cwd)

    def tearDown(self):
        shutil.rmtree('./valrepeat')
        pass


    # tests the function Settings.getXMLSettingsVersion, which at the same time
    # verifies that our test bed scenario is valid
    def test_get_version(self):
        qfile = QFile(self.settings_file)
        self.assertEqual(Settings.getXMLSettingsVersion(qfile), '1.1')
        pass

    # tests the Settings.readTabData() function, which is used for reading tab data
    def test_read_tab_data(self):
        listSavedLanduseObjects = Settings.readTabData("landuseObject", QFile(self.settings_file))
        self.assertTrue(len(listSavedLanduseObjects) > 0)

    # tests the Settings.saveTabData() function by writing a snippet to the xml file;
    # the snippet is then read in again and checked
    def test_save_tab_data(self):
        QFile.copy(self.settings_file, "./test.xml")
        qfile = QFile("./test.xml")
        Settings.clearTabData("testsuite", qfile)
        
        listElementStrings = []
        listElementStrings.append('<testsuite MyParam="0" />')
        successfullSaved = Settings.saveTabData("testsuite", qfile, listElementStrings)

        listElementStrings = Settings.readTabData("testsuite", qfile)
        self.assertTrue(len(listElementStrings) > 0)
        qfile.remove()

    # tests for a valid PCRaster
    def test_pcraster_path(self):
        l = LuciaRunBase()
        l.setTheEnv(**self.parameters)
        path = l.get_pcraster_folder_path()
        self.assertTrue(os.path.isdir(str(path)))

    # tests for convert_map_to_ascii() and convert_ascii_to_map()
    def test_convert_map(self):
        QFile.copy(self.maps_dir + "/soil.map", "./test1.map")
        QFile.copy(self.maps_dir + "/area_nom.map", "./area_nom.map")
        QFile.copy(self.maps_dir + "/areaCalib.map", "./areaCalib.map")
        
        l = LuciaRunBase()

        # to see debugging output, uncomment this line
        #l.update_model.connect(debug_printer.onMessage)

        l.setTheEnv(**self.parameters)

        l.convert_map_to_ascii(os.getcwd(), "test1.map")
        QFile.rename(os.getcwd() + "/test1.map.txt", "test2.txt")

        l.convert_ascii_to_map(os.getcwd(),  "./test2.txt")
        QFile.rename(os.getcwd() + "/test2.map", "test3.map")

        l.convert_map_to_ascii(os.getcwd(), "test3.map")
        QFile.rename(os.getcwd() + "/test3.map.txt", "test4.txt")

        self.assertTrue(filecmp.cmp("./test2.txt", "./test4.txt"))

        QFile.remove("./test1.map")
        QFile.remove("./test2.txt")
        QFile.remove("./test3.map")
        QFile.remove("./test4.txt")

    def test_map_legend_load(self):
        map = PcrasterMap()
        map.open(self.maps_dir + "/soil.map")
        legend_entries = map.get_legend_entries()
        self.assertTrue(len(legend_entries) > 0)

    def test_landuse_constant_sanity(self):
        self.assertTrue(LC.LAST_LANDUSE_ATTRIBUTE == LC.WHOLE_COUNT)
    
    def test_landuse_tooltips(self):
        landuse = LanduseData(1, "", "")
        tooltip = landuse.rootBranchFactor.getToolTip()
        self.assertTrue(tooltip == "Factor for root branching")

    def test_column_ids_not_shifted(self):
        # sanity check for mismatch in LC indexes
        landuse = LanduseData(1, "", "")
        paraList = landuse.getParaList()
        idx = 0
        while idx < LC.WHOLE_COUNT:
            if paraList[idx].getIndex() != idx:
                self.fail("LanduseData index mismatch at offset " + str(idx))
                break
            idx = idx + 1
        self.assertTrue(idx == LC.WHOLE_COUNT)

# Run debugger for SC and IC maps
# Check benchmark variable values for plausibility


if __name__ == '__main__':
    unittest.main()
