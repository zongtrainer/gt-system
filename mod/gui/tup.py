# Fursys turch-up powder coating robotic system Controller

from PyQt5 import QtGui
from PyQt5.QtWidgets import QWidget, QApplication, QLabel,QFormLayout, QCheckBox, QVBoxLayout, QHBoxLayout, \
    QGroupBox, QLineEdit, QPushButton, QTextEdit, QComboBox, QSlider, QListWidget,QMainWindow,QListWidgetItem
from PyQt5.QtGui import QPixmap, QImage, QColor,QDrag
from PyQt5.QtCore import QDir, Qt, QRect, QSize, QCoreApplication,QMetaObject
import time
import subprocess
import json
import sys
import cv2
#import PartList
#import PartTable as PartList
import numpy as np

from gt.mod.imgSubThread import imgSubThread

from PyQt5.QtCore import pyqtSignal, pyqtSlot, Qt, QThread, QRect

LINE_MAX = 14000
QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        self.inform_cnt = 0
        MainWindow.setObjectName("MainWindow")        
        self.setWindowTitle('* Magenta Robotics Robot Controller *')

        MainWindow.resize(1280, 1020)
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName("centralwidget")

        self.fursysLogo = QLabel(self.centralwidget)  # top View image
        self.fursysLogo.setGeometry(QRect(10, 10, 150, 65))
        self.fursysLogo.setPixmap(QtGui.QPixmap("./img/fursysLogo.png"))
        self.fursysLogo.setAlignment(Qt.AlignCenter)
        self.fursysLogo.setObjectName("fursysLogo")

        self.titleLogo = QLabel(self.centralwidget)  # top View image
        self.titleLogo.setGeometry(QRect(550, 10, 577, 66))
        self.titleLogo.setPixmap(QtGui.QPixmap("./img/tupTitle.png"))
        self.titleLogo.setAlignment(Qt.AlignCenter)
        self.titleLogo.setObjectName("titleLogo")


        self.infomsg = QTextEdit(self.centralwidget)
        self.infomsg.setGeometry(QRect(10,430, 640, 90))
        self.infomsg.setStyleSheet("background-color: white; border: 1px solid gray;")
        self.infomsg.setTextColor(QColor(0, 205, 50))     

        self.image_label1 = QLabel(self.centralwidget)  # top View image
        self.image_label1.setGeometry(QRect(10,530, 640, 480))
        self.image_label1.setPixmap(QtGui.QPixmap("./magentaLogo.png"))
        self.image_label1.setAlignment(Qt.AlignCenter)
        self.image_label1.setWordWrap(False)
        self.image_label1.setObjectName("image_label_")
        self.image_label1.setStyleSheet(
            "color: #41E881; border-style: solid; border-width: 2px; border-color: #67E841; border-radius: 5px; ")


        self.pushButton = QPushButton(self.centralwidget)
        self.pushButton.setText('Add Items')
        self.pushButton.setGeometry(QRect(360, 10, 81, 31))
        self.pushButton.setObjectName("pushButton")
        self.pushButton.clicked.connect(self.clickPushButton)

        self.func1 = QPushButton(self.centralwidget)
        self.func1.setText('Function #1')
        self.func1.setGeometry(QRect(660, 500, 170, 150))
        self.func1.setObjectName("func1")
        self.func1.clicked.connect(self.function1)

        self.func2 = QPushButton(self.centralwidget)
        self.func2.setText('Function #2')
        self.func2.setGeometry(QRect(840, 500, 170, 150))
        self.func2.setObjectName("func2")
        self.func2.clicked.connect(self.function2)

        self.func3 = QPushButton(self.centralwidget)
        self.func3.setText('Function #3')
        self.func3.setGeometry(QRect(1030, 500, 200, 150))
        self.func3.setObjectName("func3")
        self.func3.clicked.connect(self.function3)

        MainWindow.setCentralWidget(self.centralwidget)

    def setRosChSub(self,MainWindow):
        with subprocess.Popen(["ros2", "topic", "list"], stdout=subprocess.PIPE) as proc:
            plist = proc.stdout.read()
        toplist = plist.decode('utf-8').split('\n')
        textList = 'topic list'
        for l in toplist:
            textList = textList + l + "\n"
            if len(l) > 0 :
                if l == '/image_raw' :
                    self.rsub = imgSubThread()
                    self.rsub.setChannel(l)
                    self.rsub.dssg.color_signal.connect(self.update_ColorImage) # top view camera
                    self.rsub.dssg.header_signal.connect(self.update_report) 
                    self.rsub.start()
                    self.update_msg('Listen '+text)
                    self.camMode = True
                    self.update_msg('Listen '+l)
        self.update_msg(textList)                    

    def update_msg(self, text) :
        self.inform_cnt += 1
        if self.inform_cnt > LINE_MAX:
            self.infomsg.clear()
            self.inform_cnt = 0
        now = time.localtime()
        str_time = '%02d.%02d.%02d: ' % (now.tm_hour, now.tm_min, now.tm_sec)
        self.infomsg.append(str_time+text)


    def load_data_from_plc(self):
        '''
        # PlC 에서 데이터를 새로운 행거 지나갈 때마다 이코드 실행
        data = receive_from_plc()
        for hanger_num,product_idx in data:
            self.listWidget.add_items(hanger_num,product_idx)
        '''
        pass

    def function1(self): # test add functions
        print("function1")


    def function2(self): # test add functions
        print("function2")


    def function3(self): # test add functions
        print("function3")



    def convert_cv_qt640(self, frame):
        """Convert from an opencv image to QPixmap"""
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        convert_to_Qt_format = QtGui.QImage(rgb_image.data, w, h, bytes_per_line, QtGui.QImage.Format_RGB888)
        return QPixmap.fromImage(convert_to_Qt_format)  


    @pyqtSlot(np.ndarray)
    def update_ColorImage(self, cv_img): #top View Camera 
        self.drawImageLabel1(cv_img)
 

    def drawImageLabel1(self, depthFrame):   
        qt_img = self.convert_cv_qt640(depthFrame)        
        self.image_label1.setPixmap(qt_img)


class Windows(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super(Windows, self).__init__()
        self.setupUi(self)      
        self.setRosChSub(self)  



if __name__ == '__main__':
    app = QApplication(sys.argv)
    windows = Windows()
    windows.show()
    sys.exit(app.exec_())    

