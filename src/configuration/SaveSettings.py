'''
Created on 15.12.2009

@author: jequit
'''
from __future__ import unicode_literals

import sys
from PyQt5.QtCore import (QSettings, QFile, QIODevice, QXmlStreamReader, QXmlStreamAttributes)
from PyQt5.QtWidgets import (QMessageBox, QWidget)
from PyQt5.QtXml import QDomDocument

from src.core.DebugOutput import DebugAndLog
import src.globals as GLOBAL_VAR
from src.core.utils import qt_to_str, qt_to_float

class Settings(object):
    '''
    classdocs
    this Settings Class defines a singelton class to store and restore the settings witch are
    individual to each computer where the program is running on.
    A singelton class makes sure that only ONE Object will be created at lifetime/runtime
    of the program

    The Version-checking part:
    Before a scenario will be load in to the GUI the version of the Setttings.xml file will be checked.

    All functions in here area static functions which do not need a instance of this class. But you have to call them like this:

    Settings().functionName()

    Settings().getXMLSettingsVersion(QFile(xmlFileToCheckPath))
    this function needs the a QFile-object with the path to the scenario settings file which will be loaded.
    This function returns a version string which MUST be convertable to a double value.

    The User can now Backup his Project by clicking "Backup". This will quit the GUI and open the WindowsExplorer with the right location.

    If the user click Continue:
    Settings().convertXMLIntoNewVersionFormat(QFile(xmlFileToCheckPath), currentVersionFromFile)
    is called. Again we need the QFile with the right path and the current Version we found in the current XML-file.

    In here we check if the version string is convertible to a double and may exit False if not possible.

    If it is possible we add 0.1 to the double and call the specific function for exactly this version.

    With this we make sure to updated step by step from each version to the next.

    So for the future we may have 1.3 the user has 1.0 than we should call
    a special function to update to 1.1 (changeXMLToVersion_1_1(settingsFilePath))
    1.2 not yet implemented but like above
    1.3 ...


    In changeXMLToVersion_1_1(settingsFilePath) we need again the QFile-object with the right path. We will read the old map tab values stored in the maps and sort them to landusemaps and others and write them back to the xml.
    If everything is OK we will update the version string to the next version. Do not jump!!!!!!!!!!

    The whole functions now are not really nice and clean. But they work. A better way would be to hold the XML-DOM and manipulate the elements and attributes in here and then write in back. I did this in updateToVersion(settingsFilePath, versionDoubleValue)

    Anyway:

    Settings().readTabData(objectName , settingsFilePath) reads all attributes from the element objectName and return a list witch contains a dict with the key-values of the attributes.

    An objectName is an attribute of the specific tap element (Have a look into the XML to understand)

    Settings.clearTabData(tabName, settingsFilePath)
    delete all attributes and element from the given tab from the XML file.

    Settings.saveTabData(tabNameNew, settingsFilePath, listElementStrings)
    write the updated tab into the XML.
    TabNameNew ist this i.e. <tab name="init" />
    listElementStrings is the whole string with the new tabObject data like this:

    <mapObject demMap="dem.map" soilMap="soil.map" />
    '''
    def __new__(type, *args):
        '''
        __new__ Constructor
        '''
        if not '_the_instance' in type.__dict__:
            type._the_instance = object.__new__(type)
        return type._the_instance

    def __init__(self):
        '''
        __init__ Constructor
        '''
        if not '_ready' in dir(self):
            "SETTINGS SINGLETON"
            self._ready = True

    @staticmethod
    def write(name,value):
        QSettings(QSettings.IniFormat, QSettings.UserScope,GLOBAL_VAR.USER_SCOPER_NAME_FOR_SETTINGS, "LUCIA").setValue(name, value)

    @staticmethod
    def read(name, defaultValue=None):
        value = QSettings(QSettings.IniFormat, QSettings.UserScope,GLOBAL_VAR.USER_SCOPER_NAME_FOR_SETTINGS, "LUCIA").value(name, defaultValue)
        return value



    @staticmethod
    def getNodeByAttributeNameFromItemName(node, item_name, attributeName):
            oldNode = node
            while not node.isNull():
                domElement = node.toElement()
                if not domElement.isNull():
                    if domElement.hasAttributes ():
                        attributesNodeMap = domElement.attributes()
                        namedItem = attributesNodeMap.namedItem(item_name)
#                        print(namedItem.nodeValue())
                        if namedItem.nodeValue() == attributeName:
                            return node, True

                node = node.nextSibling()
            return oldNode, False


    @staticmethod
    def getNodeByAttributeName(node, attributeName):
            oldNode = node
            while not node.isNull():
                domElement = node.toElement()
                if not domElement.isNull():
                    if domElement.hasAttributes ():
                        attributesNodeMap = domElement.attributes()
                        namedItem = attributesNodeMap.namedItem("name")
#                        print(namedItem.nodeValue())
                        if namedItem.nodeValue() == attributeName:
                            return node, True

                node = node.nextSibling()
            return oldNode, False

    @staticmethod
    def clearTabData(tabName, settingsFilePath):
        xmlDoc = Settings.loadDom(settingsFilePath)
        docElem = xmlDoc.documentElement()
        node = docElem.firstChild()

        exist_flag = False
        while not node.isNull():
            node = node.firstChild()
            if node.toElement().tagName() == u"tab":
                node, ok = Settings.getNodeByAttributeName(node, tabName)
                if ok:
                    exist_flag = True
                    while not node.lastChild().isNull():
                        node.removeChild(node.lastChild())
                    Settings.writeDomToFile(settingsFilePath, xmlDoc)
            node = node.nextSibling()
        if not exist_flag:
            Settings.addTabToSettingsFile(xmlDoc, tabName)
            Settings.writeDomToFile(settingsFilePath, xmlDoc)
        return

    @staticmethod
    def addTabToSettingsFile(xmlDoc, tabName):
        nodeList = xmlDoc.elementsByTagName(u"scenario")

        new_tab = xmlDoc.createElement("tab")
        new_tab.setAttribute("name", tabName)


        for node in range(nodeList.count()):
            nodeList.item(node).appendChild(new_tab)
            break




    @staticmethod
    def saveTabDataDefaults(tabName, settingsFilePath, item_name, listStringToSave):
        ''' this static function needs the tab-name which should be saved,
            the Path to the File and at least an xmlString with the specific tabData
        '''
        try:
            xmlDoc = Settings.loadDom(settingsFilePath)
            docElem = xmlDoc.documentElement()
            node = docElem.firstChild()
            node , ok = Settings.getNodeByAttributeNameFromItemName(node, item_name, tabName)
            lineWithError = None
            while node.hasChildNodes():
                ok = False
                node = node.firstChild()
                node , ok = Settings.getNodeByAttributeNameFromItemName(node, item_name, tabName)
                if ok:
                    for i in range(len(listStringToSave)):
                        xmlFragment = QDomDocument()
                        xmlFragment.createDocumentFragment()
                        listStringToSave[i]
                        ok, error, error_line, error_column = xmlFragment.setContent(listStringToSave[i], False)
                        if ok:
                            node.appendChild(xmlFragment)
                        else:
                            lineWithError = listStringToSave[i]
                            raise (ValueError)
                Settings.writeDomToFile(settingsFilePath, xmlDoc)
        except (ValueError) as e:
            QMessageBox.warning(QWidget(), u"Error while saving ...",   u"Saving %s failed\n"\
                                                                        "Please open the logfile for more\n"\
                                                                        "Possible reason is a char like '\"&' in a land cover/soil name" % tabName)
            DebugAndLog.writeLog(u"Error while saving:", tabName)
            DebugAndLog.writeLog(u"Error:", e)
            DebugAndLog.writeLog(u"ok", ok,u"error", error,u"error line", error_line,u"error column", error_column)
            DebugAndLog.writeLog(u"here is the raw string which should be saved:\n", lineWithError)
            return False

        return True



    @staticmethod
    def saveTabData(tabName, settingsFilePath, listStringToSave):
        ''' this static function needs the tab-name which should be saved,
            the Path to the File and at least an xmlString with the specific tabData
        '''
        try:
            xmlDoc = Settings.loadDom(settingsFilePath)
            docElem = xmlDoc.documentElement()
            node = docElem.firstChild()
            node , ok = Settings.getNodeByAttributeName(node, tabName)
            lineWithError = None
            while node.hasChildNodes():
                ok = False
                node = node.firstChild()
                node, ok = Settings.getNodeByAttributeName(node, tabName)
                if ok:
                    for i in range(len(listStringToSave)):
                        xmlFragment = QDomDocument()
                        xmlFragment.createDocumentFragment()
                        listStringToSave[i]
                        ok, error, error_line, error_column = xmlFragment.setContent(listStringToSave[i], False)
                        if ok:
                            node.appendChild(xmlFragment)
                        else:
                            lineWithError = listStringToSave[i]
                            raise (ValueError)
                Settings.writeDomToFile(settingsFilePath, xmlDoc)
        except (ValueError) as e:
            QMessageBox.warning(QWidget(), u"Error while saving ...",   u"Saving %s failed\n"\
                                                                        "Please open the logfile for more\n"\
                                                                        "Possible reason is a char like '\"&' in a land cover/soil name" % tabName)
            DebugAndLog.writeLog(u"Error while saving:", tabName)
            DebugAndLog.writeLog(u"Error:", e)
            DebugAndLog.writeLog(u"ok", ok,u"error", error, u"error line", error_line,u"error column", error_column)
            DebugAndLog.writeLog(u"here is the raw string which should be saved:\n", lineWithError)
            return False

        return True

    @staticmethod
    def loadDom(settingsFilePath):
        fh = settingsFilePath
        if not settingsFilePath.exists():
            DebugAndLog.writeLog(__name__, u"no filename specified for saving %s" % settingsFilePath)
#            raise IOError, "no filename specified for saving %s" % settingsFilePath
        if not fh.open(QIODevice.ReadOnly):
            raise IOError(fh.errorString())
        try:
            xmlDoc = QDomDocument()
            xmlDoc.setContent(fh.readAll())
        except Exception as msg:
            print('Error in loadDom:', msg)
        finally:
            fh.close()
        return xmlDoc

    @staticmethod
    def writeDomToFile(settingsFilePath, xmlDoc):
        fh = QFile()
        fh = settingsFilePath

        if not fh.open(QIODevice.WriteOnly | QIODevice.Truncate):
            raise IOError(fh.errorString())

        body = xmlDoc.toString(1)
        
        if sys.version_info < (3,0):
            fh.writeData(body)
        else:
            fh.write(body.encode('utf-8'))
        fh.close()


    @staticmethod
    def readTabData(tabName, settingsFilePath):
        ''' this static function needs the tab-name which should be saved,
            the path to the file. This function returns a dict of restored values
        '''

        fh = QFile()
        fh = settingsFilePath

        listElements = []
        if not settingsFilePath.exists():
            raise IOError("no filename specified for saving")
        if not fh.open(QIODevice.ReadWrite):
            raise IOError(fh.errorString())
        xmlReader = QXmlStreamReader(fh)
        token = QXmlStreamReader.TokenType
        attributes = QXmlStreamAttributes()
        while not xmlReader.atEnd() and not xmlReader.hasError():
            token = xmlReader.readNext()
            if token == QXmlStreamReader.StartElement:
                if qt_to_str(xmlReader.name()) == tabName:
                    dicSingleElement = {}
                    attributes = xmlReader.attributes()
                    for item in range(attributes.count()):
                        dicSingleElement[qt_to_str(attributes.__getitem__(item).name())] = qt_to_str(attributes.__getitem__(item).value())
                    listElements.append(dicSingleElement)

        if xmlReader.hasError():
            QMessageBox.critical(QWidget(), "Error reading Settings",
                                 "Error: {0}\nLineNumber: {1}\ncolumnNumber: {2}".format( qt_to_str(xmlReader.errorString()), qt_to_str(xmlReader.lineNumber()), qt_to_str(xmlReader.columnNumber())))
        fh.close()
        return listElements

    @staticmethod
    def readTabData2(tabName, settingsFilePath):
        ''' this static function needs the tab-name which should be saved,
            the path to the file. This function returns a dict of restored values
        '''

        fh = QFile()
        fh = settingsFilePath

        listElements = []
        if not settingsFilePath.exists():
            raise IOError("no filename specified for saving")
        if not fh.open(QIODevice.ReadWrite):
            raise IOError(fh.errorString())
        xmlReader = QXmlStreamReader(fh)
        token = QXmlStreamReader.TokenType
        attributes = QXmlStreamAttributes()
        while not xmlReader.atEnd() and not xmlReader.hasError():
            token = xmlReader.readNext()
            if token == QXmlStreamReader.StartElement:
                if qt_to_str(xmlReader.name()) == tabName:
                    dicSingleElement = {}
                    attributes = xmlReader.attributes()
                    for item in range(attributes.count()):
                        dicSingleElement[qt_to_str(attributes.__getitem__(item).name())] = qt_to_str(attributes.__getitem__(item).name())
                    listElements.append(dicSingleElement)

        if xmlReader.hasError():
            QMessageBox.critical(QWidget(), "Error reading Settings",
                                 "Error: {0}\nLineNumber: {1}\ncolumnNumber: {2}".format( str(xmlReader.errorString()), str(xmlReader.lineNumber()), str(xmlReader.columnNumber())))
        fh.close()
        return listElements


    @staticmethod
    def newScenarioXml(name):
        _name = name
        tabList = ["landuse","soil","init","maps","fertiliser","manure","weather","scenarioTab","som","runSpecTab","modulesTab","managementTab","outputTab",]

        dom = QDomDocument("LUCIA")
        dom.appendChild(dom.createProcessingInstruction("xml", "version=\"1.0\" encoding=\"utf-8\""))

        rootDomElement = dom.createElement("LUCIA")
        dom.appendChild(rootDomElement)
        rootDomElement.setAttribute("VERSION", GLOBAL_VAR.SCENARIO_SETTINGS_XML_VERSION)

        scenarioDomElement = dom.createElement("scenario")
        scenarioDomElement.setAttribute("name", _name)
        rootDomElement.appendChild(scenarioDomElement)
        scenarioDomElement.setAttribute("activTab", "YES")
        rootDomElement.appendChild(scenarioDomElement)


        for tab in tabList:
            tabDomElement = dom.createElement("tab")
            tabDomElement.setAttribute("name", tab)
            scenarioDomElement.appendChild(tabDomElement)
        xmlString = dom.toString(1)
        return xmlString

    @staticmethod
    def getXMLSettingsVersion(settingsFilePath):
        dom = Settings().loadDom(settingsFilePath)
        docElement = dom.namedItem("LUCIA").toElement()
        if not docElement.isNull():
            return docElement.attribute("VERSION")
        else:
            return ""

    @staticmethod
    def updateToVersion(settingsFilePath, versionDoubleValue):
        dom = Settings().loadDom(settingsFilePath)
        docElement = dom.namedItem("LUCIA").toElement()
        if not docElement.isNull():
            docElement.setAttribute("VERSION", str(versionDoubleValue))
            with open(str(settingsFilePath.fileName()), 'w') as target:
                target.write(dom.toString(1))



    @staticmethod
    def convertXMLIntoNewVersionFormat(settingsFilePath, oldVersionString):
        print("convertXMLIntoNewVersionFormat:" , oldVersionString)

        # see if oldVersionString can be converted to float
        try:
            float(oldVersionString)
        except ValueError:
            return False
        
        # compare again and than run the specific method
        # return recurslive again to this function compare and run the next specific function
        # do this until the current version of the xml and the current version in the gui match

        versionDoubleValue = qt_to_float(oldVersionString)
        versionDoubleValue = versionDoubleValue + 0.1
        if versionDoubleValue == 1.1:
            if Settings().changeXMLToVersion_1_1(settingsFilePath):
                Settings().updateToVersion(settingsFilePath, versionDoubleValue)
                return True
            else:
                return False

    @staticmethod
    def changeXMLToVersion_1_1(settingsFilePath):
        successful_flag = False
        tabNameOld = "maps"
        objectNameOld = "mapObject"
        tabNameNew = "landcoverTabMaps"
        objectNameNew = "landcoverMapObject"

        attributes =  Settings().readTabData(objectNameOld , settingsFilePath)
        print(attributes)
        index = 1
        for attr in attributes:
            saveStringNew = ''
            saveStringOld = ''
            saveStringNew += "<" + objectNameNew + " "
            saveStringOld += "<" + objectNameOld + " "
            for (myKey, myValue) in attr.items():
                if "landuseMap" in myKey:
                    saveStringNew += myKey + str(index) + "=\"" + myValue + "\" "
                    index += 1
                else:
                    saveStringOld += myKey + "=\"" + myValue + "\" "

            saveStringNew += " />\n" #close objects
            saveStringOld += " />\n" #close objects

            Settings.clearTabData(tabNameOld, settingsFilePath)
            listElementStrings = []
            listElementStrings.append(saveStringOld)
            save_successful = Settings.saveTabData(tabNameOld, settingsFilePath, listElementStrings)
            if save_successful:
                Settings.clearTabData(tabNameNew, settingsFilePath)

                listElementStrings = []
                listElementStrings.append(saveStringNew)
                save_successful = Settings.saveTabData(tabNameNew, settingsFilePath, listElementStrings)

            successful_flag = save_successful

        return successful_flag

