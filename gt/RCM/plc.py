from PyQt5.QtWidgets import QApplication, QWidget,QVBoxLayout, QHBoxLayout, QPushButton, QTextEdit, \
                            QInputDialog, QSizePolicy, QLabel, QGroupBox, QFrame, \
                            QTableWidget, QTableWidgetItem, QAbstractItemView
from PyQt5.QtGui import QColor, QFont, QPixmap
from PyQt5.QtCore import pyqtSlot, Qt
from . import JsonLoader
import sys
import time
import threading

from .rcm_server import RcmServer
from .rcm_client import RcmClient
from .rcm_sql_booth import RcmSqlBooth
from .rcm_data import RcmData as rd
from .rcm_flag import RCM_Flag as rf

from gt.mod.gui import ledIndicator

LINE_MAX = 1000

class QPushButtonOperation(QPushButton):
    def __init__(self, parent = None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        font = QFont("Helvetia", 10)
        #font.setBold(True)
        self.setFont(font)
        self.setStyleSheet("""
        QPushButton {
            background-color:rgb(225, 245, 225);
            color:black;
        }
        QPushButton:hover {
            background-color:rgb(255, 255, 255);
            color:green;
        }
        """)

class SystemControlManager(QGroupBox):
    thread_rcm = None

    def __init__(self, parent):
        super().__init__(parent)
    
        self.button_push = 0
        
        self.bold = QFont()
        self.bold.setBold(True)
        self.bold.setWeight(75)
        self.panel()
        

    def panel(self):  
        self.SystemID = QLabel()
        self.SystemID.setText("SYSTEM MONITORING ")
        self.SystemID.setObjectName("SystemID")
        
        box1 = QHBoxLayout()
        self.lbl1 = QLabel()
        self.lbl1.setText('컨베이어 속도')
        self.lbl1.setFont(self.bold)
        box1.addWidget(self.lbl1)
        spfont = QFont("Helvetia", 20)
        self.lbl_speed = QLabel()
        self.lbl_speed.setText('0.0')
        self.lbl_speed.setAlignment(Qt.AlignRight)
        self.lbl_speed.setFont(spfont)
        self.lbl_speed.setStyleSheet("color: rgb(255, 30, 10)")

        box1.addWidget(self.lbl_speed)
        self.lbl2 = QLabel()
        self.lbl2.setText('m/m')
        box1.addWidget(self.lbl2)

        self.lbl_s1 = QLabel()
        self.lbl_s1.setText('Sensor 1:')
        box1.addWidget(self.lbl_s1)

        self.boll_1 = ledIndicator.ledIndicator(self)
        self.boll_1.setDisabled(True)         
        box1.addWidget(self.boll_1)

        self.lbl_s2 = QLabel()
        self.lbl_s2.setText('Sensor 2:')
        box1.addWidget(self.lbl_s2)

        self.boll_2 = ledIndicator.ledIndicator(self)
        self.boll_2.setDisabled(True)         
        box1.addWidget(self.boll_2)

        self.lbl_s3 = QLabel()
        self.lbl_s3.setText('Sensor 3 :')
        box1.addWidget(self.lbl_s3)

        self.boll_3 = ledIndicator.ledIndicator(self)
        self.boll_3.setDisabled(True) 
        box1.addWidget(self.boll_3)                
        
        result_box = QVBoxLayout()
        result_box.addWidget(self.SystemID)         
        result_box.addLayout(box1)
        
        self.setLayout(result_box)
        #self.lbl_s1.clicked.connect(lambda: self.onPressButton())

    def onPressButton(self):
        self.lbl_s1.setChecked(not self.boll_1.isChecked())

    def firstSensor(self, siginal):
        self.boll_1.setDisabled(not siginal) 
        self.boll_1.setChecked(siginal)

    def secondSensor(self, siginal):
        self.boll_2.setDisabled(not siginal) 
        self.boll_2.setChecked(siginal)

    def thridSensor(self, siginal):
        self.boll_3.setDisabled(not siginal) 
        self.boll_3.setChecked(siginal)






### Functions #
