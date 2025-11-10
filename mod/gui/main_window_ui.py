# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'main_window.ui'
#
# Created by: PyQt5 UI code generator 5.10.1
#
# WARNING! All changes made in this file will be lost!
from PyQt5 import QtGui
from PyQt5.QtWidgets import QWidget, QApplication, QLabel,QFormLayout, QCheckBox, QVBoxLayout, QHBoxLayout, \
    QGroupBox, QLineEdit, QPushButton, QTextEdit,QPlainTextEdit, QComboBox, QSlider, QListWidget,QMainWindow,QListWidgetItem
from PyQt5.QtGui import QPixmap, QImage, QColor,QDrag,QFont
from PyQt5.QtCore import QDir, Qt, QRect, QSize, QCoreApplication,QMetaObject, pyqtSlot, QObject

import subprocess
import time
import cv2
import numpy as np
import re

from gt.mod.imgSubThread import imgSubThread

class Ui_MainWindow(QObject):
    def setupUi(self, MainWindow):
        self.inform_cnt = 0
        MainWindow.setObjectName("MainWindow")
        MainWindow.resize(1280, 1020)
        icon = QtGui.QIcon()
        icon.addPixmap(QtGui.QPixmap(":/images/tuxrobot.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        MainWindow.setWindowIcon(icon)

        self.rsub = None
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName("centralwidget")

        self.fursysLogo = QLabel(self.centralwidget)  # top View image
        self.fursysLogo.setGeometry(QRect(10, 10, 150, 65))
        self.fursysLogo.setPixmap(QtGui.QPixmap("./img/fursysLogo.png"))
        self.fursysLogo.setAlignment(Qt.AlignCenter)
        self.fursysLogo.setObjectName("fursysLogo")

        self.infomsg = QTextEdit(self.centralwidget)
        self.infomsg.setGeometry(QRect(10,370, 640, 160))
        self.infomsg.setStyleSheet("background-color: gray; border: 1px solid gray;")
        self.infomsg.setTextColor(QColor(255, 255, 255))     

        self.snap = QTextEdit(self.centralwidget)
        self.snap.setGeometry(QRect(660,120, 600, 860))
        self.snap.setStyleSheet("background-color: black; border: 1px solid gray;")
        self.snap.setTextColor(QColor(0, 255, 0))
        fontvar = QFont('Arial', 0)
        self.snap.setCurrentFont(fontvar)         

        self.camBtn = QPushButton(self.centralwidget)  # 나중에 연결상태표시를 아이콘으로 했으면 함.  
        self.camBtn.setText('topic list' )
        self.camBtn.setGeometry(QRect(10,330, 90, 30))
        self.camBtn.clicked.connect(self.listupTopic)

        self.cb = QComboBox(self.centralwidget)
        self.cb.addItem('RealCamera')
        self.cb.addItem('SavedImage')
        self.cb.activated[str].connect(self.onActivatedCombo)
        self.cb.setGeometry(QRect(110,330, 430, 30))

        self.image_label1 = QLabel(self.centralwidget)  # top View image
        self.image_label1.setGeometry(QRect(10,530, 640, 480))
        #self.image_label1.setPixmap(QtGui.QPixmap("./img/magentaLogo.png"))
        self.image_label1.setAlignment(Qt.AlignCenter)
        self.image_label1.setWordWrap(False)
        self.image_label1.setObjectName("image_label_")
        self.image_label1.setStyleSheet(
            "color: #41E881; border-style: solid; border-width: 2px; border-color: #67E841; border-radius: 5px; ")

        self.configuration_group_box = ConfigurationGroupBox(self.centralwidget)
        self.configuration_group_box.setObjectName("configuration_group_box")
        self.configuration_group_box.setGeometry(QRect(10, 100, 640, 220))

        self.dashboard_group_box = DashboardGroupBox(self.centralwidget)
        self.dashboard_group_box.setTitle("Dashboard")
        self.dashboard_group_box.setObjectName("dashboard_group_box")
        self.dashboard_group_box.setGeometry(QRect(510, 10, 700, 100))
        
        MainWindow.setCentralWidget(self.centralwidget)        
        self.retranslateUi(MainWindow)
        QMetaObject.connectSlotsByName(MainWindow)

    def retranslateUi(self, MainWindow):
        _translate = QCoreApplication.translate
        MainWindow.setWindowTitle(_translate("MainWindow", "Robot mod"))
        self.configuration_group_box.setTitle(_translate("MainWindow", "Configuration"))

    def update_msg(self, text) :
        self.inform_cnt += 1
        if self.inform_cnt > 1400:
            self.infomsg.clear()
            self.inform_cnt = 0
        now = time.localtime()
        str_time = '%02d.%02d.%02d: ' % (now.tm_hour, now.tm_min, now.tm_sec)
        self.infomsg.append(str_time+text)
    
    def update_snap(self, text) :
        #escapes = ''.join([chr(char) for char in range(1, 32)])
        t = re.sub(r'\x1b\[([0-9,A-Z]{1,2}(;[0-9]{1,2})?(;[0-9]{3})?)?[m|K]?', '', text)        
        self.snap.setPlainText(t)


    def clickPushButton(self): # test add functions
        pass

    


    def listupTopic(self):
        with subprocess.Popen(["ros2", "topic", "list"], stdout=subprocess.PIPE) as proc:
            plist = proc.stdout.read()
        toplist = plist.decode('utf-8').split('\n')
        self.cb.clear()
        textList = "ros2 topic list \n"
        for l in toplist:
            textList = textList + l + "\n"
            if len(l) > 0 :
                if l.find('img') > -1 or l.find('image') > -1 :
                    self.cb.addItem(l)
        
        self.cb.addItem("SavedImage")
        self.update_msg(textList)

    def onActivatedCombo(self, text):
        if text == 'SavedImage':            
            self.test_path = self.ppname.text()
            if len(self.test_path) > 0 :
                self.tSensor.path_setting(self.test_path)
                self.tSensor.start()
                self.update_msg('path image ready')
                self.camMode = False

            else :
                self.camMode = True
                self.dCamera.runMode = False
                self.update_msg('files none')                

        elif text == 'RealCamera':
            self.update_msg('RealCamera') 
        else :
            if len(text) > 1 :
                if self.rsub is not None:
                    self.rsub.stop()
                    print('stop thread')
                    self.rsub = None

                self.rsub = imgSubThread()
                self.rsub.setChannel(text)
                self.rsub.dssg.color_signal.connect(self.update_ColorImage) # top view camera
                self.rsub.dssg.header_signal.connect(self.update_report) 
                self.rsub.start()
                self.update_msg('Listen '+text)
                self.camMode = True

    def drawImageLabel1(self, depthFrame):   
        qt_img = self.convert_cv_qt640(depthFrame)        
        self.image_label1.setPixmap(qt_img)

    def convert_cv_qt640(self, frame):
        """Convert from an opencv image to QPixmap"""
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        convert_to_Qt_format = QtGui.QImage(rgb_image.data, w, h, bytes_per_line, QtGui.QImage.Format_RGB888)
        return QPixmap.fromImage(convert_to_Qt_format.scaled(640,480,Qt.KeepAspectRatio))  

    @pyqtSlot(np.ndarray)
    def update_ColorImage(self, cv_img): #top View Camera 
        self.drawImageLabel1(cv_img)
 
    @pyqtSlot(str)
    def update_report(self, str): # 바코드를 읽어서 보낸을 때.
        now = time.localtime()
        self.update_msg(str) 
      

    
from gt.mod.gui.configuration_group_box import ConfigurationGroupBox
from gt.mod.gui.dashboard_group_box import DashboardGroupBox
from . import main_window_rc
