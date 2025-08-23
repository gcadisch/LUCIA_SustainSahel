# -*- coding: utf-8 -*-

from PyQt5 import QtCore, QtWidgets
import matplotlib
matplotlib.use('Qt5Agg')
#matplotlib.rcParams['backend.qt4']='PyQt4'
import matplotlib.pyplot as plt
from matplotlib.pyplot import figure as plt_figure
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

plt.ioff()
try:
    _fromUtf8 = QtCore.QString.fromUtf8
except AttributeError:
    def _fromUtf8(s):
        return s

try:
    _encoding = QtWidgets.QApplication.UnicodeUTF8
    def _translate(context, text, disambig):
        return QtWidgets.QApplication.translate(context, text, disambig, _encoding)
except AttributeError:
    def _translate(context, text, disambig):
        return QtWidgets.QApplication.translate(context, text, disambig)

class Ui_FitCDFTab(object):
    def setupUi(self, FitCDFTab):
        FitCDFTab.setObjectName(_fromUtf8("FitCDFTab"))

        # have a grid layout to hold all of our widgets
        self.gridLayout = QtWidgets.QGridLayout(FitCDFTab)

        # a counter for rows
        i = 0

        # add the description widget
        self.descBox = QtWidgets.QGroupBox(FitCDFTab)
        self.descBox.setTitle(str("Description"))
        self.descLayout = QtWidgets.QVBoxLayout(self.descBox)
        self.desc = QtWidgets.QLabel(self.descBox)
        self.descLayout.addWidget(self.desc)
        self.desc.setText(str("Here you can fit a cummulative distribution function (CDF) to your data using Kernel Density Estimation (KDE).\n" +
                              "Fitting a CDF to the data is needed to perform Monte Carlo simulations.\n\n" +
                              "Steps to fit a CDF to a given set of points using the FitCDF subtab is as follows:\n" +
                              "1. Type-in a parameter name in the \'Parameter Name\' box, this appears on the x-axis of the output figure.\n" +
                              "2. Type-in the number of points to have in the resulting CDF in the \'Number of points in the output table\' box.\n" +
                              "\tMore points are good, e.g. 100 to 500, to preserve the shape of the CDF for the Monte Carlo simulations.\n" +
                              "3. Two types of methods are available to insert variable values:\n" +
                              "\ta. External Input Table: With this method you can use a file that has a single variable value per line in a text file.\n" +
                              "\tClick the \'Browse to input table\' button to select the text file.\n" +
                              "\tb. Manual: Insert values by hand in the table below.\n" +
                              "4. Click \'Browse to output table\' to select the location of the output CDF text file.\n" +
                              "5. Click \'Browse to output figure\' to select the location of the output CDF figure.\n" +
                              "\tThe locations will appear in the I/O Locations box.\n"
                              "6. Click \'Plot empirical CDF\' to plot the values directly against their empirical probabilities.\n" +
                              "7. Clicking \'Fit CDF\' will fit a CDF using KDE to the data.\n"
                              "8. To save output click \'Save output\'.\n\n"
                              "Some notes about fitting CDFs:\n"
                              "Fitting CDF means to fit some arbitrary function to our data that mimics the chance of\n" +
                              "occurrence of a given value in a sample. For this first we need to calculate empirical\n" +
                              "probabilites. These are obtained by sorting the variable in an ascending fashion,\n" +
                              "assigining ranks to each value i.e. 1 to the smallest and N to the largest given N is the sample size.\n" +
                              "The empirical probability of each value is its rank divided by N + 1. This just gives an\n" +
                              "idea of how the final CDF should look like. Now comes the KDE part, it assigns densities to\n" +
                              "values based on how far they are from a selected value.\n" +
                              "this is done by dividing the range of data into a number points and then selecting each point\n" +
                              "and calculating density at this point using the Gaussian kernel (in this case). The density of the kernel\n" +
                              "depends on its width, which is an optimization parameter. Several widths are selected and the one\n" +
                              "that gives an area of one is used to generate the output CDF.\n"))
        self.gridLayout.addWidget(self.descBox, i, 0, 3, 2)
        #i += 1

        # add some more input about parameter name and number of points in the output table
        self.prmBox = QtWidgets.QGroupBox(FitCDFTab)
        self.prmBox.setTitle(str("CDF parameters"))
        self.prmLayout = QtWidgets.QFormLayout(self.prmBox)
        self.prmNameBox = QtWidgets.QLineEdit(str("Parameter X"))
        self.prmLayout.addRow(QtWidgets.QLabel(str("Parameter Name:")), self.prmNameBox)
        self.outNPtsBox = QtWidgets.QLineEdit(str("100"))
        self.prmLayout.addRow(QtWidgets.QLabel(str("Number of points in the output table:")), self.outNPtsBox)
        self.tableB = QtWidgets.QRadioButton('External Input Table')
        self.manuB = QtWidgets.QRadioButton('Manual')
        self.prmLayout.addRow(QtWidgets.QLabel(str("Data entry method:")), self.tableB)
        self.prmLayout.addRow(QtWidgets.QLabel(str("")), self.manuB)
        self.tableB.setChecked(True)
        self.gridLayout.addWidget(self.prmBox, i, 2, 1, 1)
        i += 1

        # add a row with buttons to select input, output files
        self.browseInFileB = QtWidgets.QPushButton()
        self.browseInFileB.setText(str("Browse to input table"))
        self.browseOutFileB = QtWidgets.QPushButton()
        self.browseOutFileB.setText(str("Browse to output table"))
        self.browseOutFigB = QtWidgets.QPushButton()
        self.browseOutFigB.setText(str("Browse to output figure"))
        self.buttonsLayout = QtWidgets.QVBoxLayout()
        self.buttonsLayout.addWidget(self.browseInFileB)
        self.buttonsLayout.addWidget(self.browseOutFileB)
        self.buttonsLayout.addWidget(self.browseOutFigB)
        self.gridLayout.addLayout(self.buttonsLayout, i, 2, 1, 1)
        i += 1

        # add the I/O file paths widget
        self.locsBox = QtWidgets.QGroupBox(FitCDFTab)
        self.locsBox.setTitle(str("I/O Locations"))
        self.locsLayout = QtWidgets.QFormLayout(self.locsBox)
        self.inLocH = QtWidgets.QLabel(self.locsBox)
        self.outLocH = QtWidgets.QLabel(self.locsBox)
        self.outFigLocH = QtWidgets.QLabel(self.locsBox)
        self.inLoc = QtWidgets.QLabel(self.locsBox)
        self.outLoc = QtWidgets.QLabel(self.locsBox)
        self.outFigLoc = QtWidgets.QLabel(self.locsBox)
        self.inLocH.setText(str("Path to input table:"))
        self.outLocH.setText(str("Path to output table:"))
        self.outFigLocH.setText(str("Path to output figure:"))
        self.locsLayout.addRow(self.inLocH, self.inLoc)
        self.locsLayout.addRow(self.outLocH, self.outLoc)
        self.locsLayout.addRow(self.outFigLocH, self.outFigLoc)
        self.gridLayout.addWidget(self.locsBox, i, 2, 1, 1)
        i += 1

        # add buttons for plotting the empirical CDF and fitting a new cdf
        self.plotEmpiricalB = QtWidgets.QPushButton()
        self.plotEmpiricalB.setText(str("Plot empirical CDF"))
        self.fitCDFB = QtWidgets.QPushButton()
        self.fitCDFB.setText(str("Fit CDF"))
        self.clrFigB = QtWidgets.QPushButton()
        self.clrFigB.setText(str("Clear figure"))
        self.clrTabB = QtWidgets.QPushButton()
        self.clrTabB.setText(str("Clear table"))
        self.saveOutB = QtWidgets.QPushButton()
        self.saveOutB.setText(str("Save output"))
        self.cdfBsLayout = QtWidgets.QHBoxLayout()
        self.cdfBsLayout.addWidget(self.plotEmpiricalB)
        self.cdfBsLayout.addWidget(self.fitCDFB)
        self.cdfBsLayout.addWidget(self.clrFigB)
        self.cdfBsLayout.addWidget(self.clrTabB)
        self.cdfBsLayout.addWidget(self.saveOutB)
        self.gridLayout.addLayout(self.cdfBsLayout, i, 0, 1, 3)
        i += 1

        # add a table to hold the input values and add a plot
        self.inValsTable = QtWidgets.QTableWidget()

        self.inValsTable.setRowCount(1)
        self.inValsTable.setColumnCount(1)
        self.gridLayout.addWidget(self.inValsTable, i, 0, 10, 1, QtCore.Qt.AlignLeft)

        self.cdf_figure = plt_figure(figsize=(20, 1), facecolor=str("white"))
        self.canvas = FigureCanvas(self.cdf_figure)
        self.gridLayout.addWidget(self.canvas, i, 1, 10, 2, QtCore.Qt.AlignJustify)

        QtCore.QMetaObject.connectSlotsByName(FitCDFTab)

