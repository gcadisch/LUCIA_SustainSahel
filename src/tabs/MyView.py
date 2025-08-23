from __future__ import unicode_literals

from PyQt5.QtWidgets import (QWidget, QMessageBox, QPushButton, QGraphicsView, QMouseEvent,
                             QHeaderView, QMenu, QGraphicsScene)
from PyQt5.QtCore import (QDir, QIODevice, QFile, 
                          QTextStream, QDate, pyqtSlot, pyqtSignal,
                          QModelIndex)
from PyQt5.QtGui import QCursor
from PyQt5.Qt import Qt

class MyView(QGraphicsView):
    moved = pyqtSignal(QMouseEvent)

    def __init__(self, parent = None):
        super(MyView, self).__init__(parent)

    def mouseMoveEvent(self, event):
        # call the base method to be sure the events are forwarded to the scene
        super(MyView, self).mouseMoveEvent(event)

        #print("Mouse Pointer is currently hovering at: ", event.pos())
        self.PictureWasTouched.emit()
    
    def mouseDoubleClickEvent(self, event):
        super(MyView, self).mouseDoubleClickEvent(event)

        self.ButtonWasClicked.emit()


        