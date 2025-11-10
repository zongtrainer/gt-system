import sys
import matplotlib.pyplot as plt
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from PyQt5.QtWidgets import QComboBox, QWidget,QVBoxLayout, QHBoxLayout, QPushButton, QTextEdit, \
                            QInputDialog, QSizePolicy, QLabel, QGroupBox, QToolButton
  
class PlotGraph(QGroupBox):
    def __init__(self, parent):
        super().__init__(parent)
        self.first = []
        self.second = []
        self.third = []
        self.hanger = []
        self.x = []
        self.index = 0
        self.initUI()
        self.cur = 100

    def initUI(self):
        # Create a QVBoxLayout to add the Matplotlib canvas to
        vbox = QVBoxLayout()
        # Create a Matplotlib figure and canvas
        self.fig, self.ax = plt.subplots()
        self.canvas = FigureCanvas(self.fig)
        # Add the Matplotlib canvas to the QVBoxLayout
        vbox.addWidget(self.canvas)
        self.setLayout(vbox)
        # Set the size of the window and show it
        #self.setGeometry(100, 100, 640, 480)
        #self.show()

    def update_data(self):
        self.ax.set_xlim(self.cur-100,self.cur)
        self.ax.set_ylim(0,4)
        self.ax.plot(self.x, self.first, marker='1', markersize=1, color='green')
        self.ax.plot(self.x, self.second, marker='2', markersize=1, color='blue')
        self.ax.plot(self.x, self.third, marker='3', markersize=1, color='red')        
        self.ax.plot(self.x, self.hanger, marker='4', markersize=1, color='black')        
        self.canvas.draw_idle()
        if self.index > 90:
            self.cur = self.cur + 5
        
        if self.index  > 500 :
            self.index = 0
            self.x = []
            self.first = []
            self.second = []
            self.third = [] 
            self.hanger = [] 
            self.ax.cla()
            self.cur = 100

    def update_data_hanger(self,h):
        self.index = self.index + 1
        self.x.append(self.index)          
        self.first.append(0)  
        self.second.append(0) 
        self.third.append(0)
        self.hanger.append(h)

    def update_data_first(self,fr,h):
        #self.index = self.index + 1
        self.x.append(self.index)          
        self.first.append(fr)  
        self.second.append(0) 
        self.third.append(0)
        self.hanger.append(h)
        #self.update_data()  


    def update_data_second(self,se,h):
        #self.index = self.index + 1
        self.x.append(self.index)          
        self.second.append(se)   
        self.first.append(0) 
        self.third.append(0) 
        self.hanger.append(h)       
        #self.update_data()  
        

    def update_data_third(self,third,h):  
        #self.index = self.index + 1
        self.x.append(self.index)          
        self.third.append(third)  
        self.first.append(0) 
        self.second.append(0)
        self.hanger.append(h)         
        #self.update_data()   
        
