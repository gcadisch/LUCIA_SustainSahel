from PyQt5.QtCore import pyqtSlot, QModelIndex
from PyQt5.Qt import Qt, QTableWidgetItem, QWidget, QTextBrowser, QFile, QTextStream, QLayout,\
                     QVBoxLayout, QIODevice, QPushButton, QLabel, QGridLayout, QEvent
from PyQt5.QtGui import QPixmap

import random
class ChoiceMain(QWidget):
    def __init__(self, parent = None):
        super(ChoiceMain, self).__init__( parent = None)
        self.mainWindow = None
        if parent:
            self.mainWindow = parent
        layout = QGridLayout()
        text_parts_list = []
        fileName = ':/choice/src/choice/explanation_text/ChoiceMain.txt'
        file = QFile(fileName)

#         f = QFile(fileName)
#         if f.open(QIODevice.ReadOnly | QFile.Text):
#             text = QTextStream(f)
#             while not text.atEnd():
#                 line = str(text.readLine())
#                 print(line)
#             #do something with "line" here
#             f.close()

        text_parts_list = []
        if not file.open(QIODevice.ReadOnly):
            text_parts_list.append("File not found")
            text_parts_list.append("File not found")
            text_parts_list.append("File not found")

        else:
           # t = "NEINEINEINE <img src=\":/choice/pictures/decision_algorithm3.jpg\"> JAJAJAJAJ"
            text_parts_list = QTextStream(file).readAll().split("#### TRENNER ####")

        if len(text_parts_list) == 3:
            l1 = QLabel(text_parts_list[0])
            l2 = QLabel(text_parts_list[1])
            l3 = QLabel(text_parts_list[2])
            # widget , row, column, columnSpan
            layout.addWidget(l1, layout.rowCount(), 0, 1, 3)

            self.addPictureToLayout(layout, ':/choice/pictures/choice_coupling.png')
            layout.addWidget(l2, layout.rowCount(), 0, 1, 3)
            self.addPictureToLayout(layout, ':/choice/pictures/decision_algorithm3.png')

            layout.addWidget(l3, layout.rowCount(), 0, 1, 3)

        self.button = QPushButton("Select Road map in Map Tab")
        layout.addWidget(self.button, layout.rowCount(), 0,1,  1)

        self.label = QLabel("Choice runs for {} period(s)".format(0))
        layout.addWidget(self.label, layout.rowCount(), 0,1,  1)

        self.setLayout(layout)

        self.button.clicked.connect(self.buttonClicked)


    def addPictureToLayout(self, layout, resource_path):
        imageLabel = QLabel()
        pixmap = QPixmap(resource_path)
        if not pixmap.isNull():
            pixmap = pixmap.scaledToWidth( 400 )
            imageLabel.resize(pixmap.size())
            imageLabel.setPixmap(pixmap);
        else:
            imageLabel.setText('Picture: {} not found'.format(resource_path))

        layout.addWidget(imageLabel, layout.rowCount(), 0, 1, 3)


    def event(self, event):

        if event.type() == QEvent.WindowActivate or event.type() ==  QEvent.ZOrderChange:
            runDays = 1
            managementTab = self.mainWindow.getCurrentTabByName("managementTab")

            if managementTab:
                runDays = int(managementTab._spinBoxTimesteps.value() / 365) + (1 if (managementTab._spinBoxTimesteps.value() % 365) > 0  else 0)

                #4 if b > 8 else 9
            self.label.setText("Choice runs for {} period(s)".format(runDays))
            return True
        return QWidget.event(self, event)


    def isDirty(self):
        return
    def saveMe(self):
        return True

    def buttonClicked(self):
        self.mainWindow.jumpDirectToTab("mapTab")