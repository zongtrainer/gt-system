# -*- coding: utf-8 -*-
# Form implementation generated from reading ui file 'main_window.ui'
#
# Created by: PyQt5 UI code generator 5.10.1
#
# WARNING! All changes made in this file will be lost!
from PyQt5 import QtGui
from PyQt5.QtWidgets import QWidget, QApplication, QLabel,QFormLayout, QLCDNumber,QCheckBox, QVBoxLayout, QHBoxLayout, \
    QGroupBox, QLineEdit, QPushButton, QTextEdit,QPlainTextEdit, QComboBox, QSlider, QListWidget,QMainWindow,QListWidgetItem,QRadioButton
from PyQt5.QtGui import QPixmap, QImage, QColor,QDrag,QFont
from PyQt5.QtCore import pyqtSignal, Qt, QRect, QTimer,QTime, QCoreApplication,QMetaObject, pyqtSlot, QObject, QUrl

#from PyQt5 import QWebEngineView as QWebView,QWebEnginePage as QWebPage
import std_msgs.msg as std_msgs
import threading
import subprocess
import time
import cv2
import numpy as np
import re
import requests

from gt.mod.gui import PartTable as PartList
from gt.mod.gui import PlotGraph as plot
from gt.mod.gui import VideoWindow  as VideoWindow
from gt.mod.imgSubThread import imgSubThread

from gt.RCM.rcm_sql_booth import RcmSqlBooth
from gt.RCM.rcm import RobotControlManager
from gt.RCM.plc import SystemControlManager


product_q_dict = { 1: 'DEFAULT 모션', 7: '하우징M 전선덕트 FR3 CCA9000M', 14:'수평덕트 DSAA0101 DD1-(7.0)',
                21:'5단 수납프레임(수평)L,R DSAC0005VS - (6.5)', 25:'(밴딩사양)가림판 2인용 CBR1012M FR2-(7.0)', 27:'포스트 ASSY,측판', 
                29:'포스트,측판,글라이드 공용', 49:'베이스,테이블' ,          
                52:'측판데스크 DSAD0100', 53:'측판데스크 DSAD0200', 54:'측판데스크 DSAD0000', 
                68:'보강프레임A 1068',69:'보강프레임B 1068',70:'보강프레임A 1268 LOW', 71:'보강프레임 1068,1268 HIGH',72:'보강프레임A 1468 LOW',
                73:'보강프레임 1468 HIGH', 75:'파이프 보강', 86:'파이프,보강 2인용 CBR0015 FR2',
                97:'걸레받이L:1200', 98:'걸레받이 L:800', 112:'힌지 FR2', 137:'전선덕트ASSY FDA0020', 152:'걸레받이L:600', 153:'걸레받이L:1000',
                182:'프레임ASSY상판', 191:'패널덮개 800', 192:'측판 R (cbr)', 193:'측판 L (cbr)', 
                194:'패널덮개 (1000L)', 195:'패널덮개 (1200L)', 196:'프레임 측판 연결 2인용', 198:'보강프레임B 1268 하단부', 200:'보강파이프B 1468 하단부', 
                184:'hook', 189:'수평덕트 모션2',203:'걸레받이',204:'배선트레이, DSDBBE0501'}

product_dict = { 1: 'DEFAULT', 7: 'A011B3814',   14:'A011B0084', 21:'A011P1650', 25:'A011B2542', 27:'A011P3240', 29:'A011P0223', 49:'A011D2006' ,          
                52:'A011P0243', 53:'A011P0242', 54:'A011P0244', 68:'A011P3231', 69:'A011P3236', 70:'A011P3232', 
                71:'A011P3237', 72:'A011P3233', 73:'A011P3238', 75:'A011P3239', 86:'STCGWP0001639',
                97:'A011B1216', 98:'A011B1214', 112:'NSNW000324', 137:'A011B3856', 152:'A011B1212', 153:'A011B1215',
                182:'STCGPG0004042', 191:'NSNW000134', 192:'NSNW000323R', 193:'NSNW000323L', 
                194:'NSNW000134_1000', 195:'NSNW000134_1200', 196:'STPG000089', 198:'A011P3237_2', 200:'A011P3238_2', 
                184:'hook', 189:'A011B0084_B',203:'test4512', 204:'STCG003045'}

class Ui_MainWindow(QObject):
    SendCommandRobot = pyqtSignal(str, name="SendCommandRobot")
    change_battery_percentage = pyqtSignal(float, name="changeBatteryPercentage")
    change_battery_charging_status = pyqtSignal(bool, name="changeBatteryChargingStatus")
    z_capture_enabled = pyqtSignal(bool, name="z_capture_enabled")
    c_capture_enabled = pyqtSignal(bool, name="c_capture_enabled")
    system_shutdown_enalbled = pyqtSignal(bool, name="system_shutdown_enalbled")
    system_resetData_enalbled = pyqtSignal(bool, name="system_resetData_enalbled")
    lock = threading.Lock()  
    speedChagneEnabled = False

    def setupUi(self, MainWindow):
        print("start -UI---")
        self.rcm_sql = RcmSqlBooth(0)
        self.inform_cnt = 0
        self.old_h = -1
        self.hangerNo = -1
        self.togggle = True
        MainWindow.setObjectName("MainWindow")
        MainWindow.resize(1900, 1080)
        icon = QtGui.QIcon()
        icon.addPixmap(QtGui.QPixmap(":/images/tuxrobot.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        MainWindow.setWindowIcon(icon)
        self.bold = QFont()
        self.bold.setBold(True)
        self.bold.setWeight(75)
       

        self.rsub = None  # 이미지 로딩 객체
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName("centralwidget")

        self.fursysLogo = QLabel(self.centralwidget)  # top View image
        self.fursysLogo.setGeometry(QRect(10, 10, 150, 65))
        self.fursysLogo.setPixmap(QtGui.QPixmap("fursysLogo.png"))
        self.fursysLogo.setAlignment(Qt.AlignCenter)
        self.fursysLogo.setObjectName("fursysLogo")

        self.lcd = QLCDNumber(self.centralwidget)  # 시계
        self.lcd.setGeometry(QRect(170, 10, 250, 65))
        self.lcd.setDigitCount(8)

        self.tupTitle = QLabel(self.centralwidget)  #  터치업자동화시스템
        self.tupTitle.setGeometry(QRect(600, 10, 577, 66))
        self.tupTitle.setPixmap(QtGui.QPixmap("tupTitle.png"))
        self.tupTitle.setAlignment(Qt.AlignCenter)
        self.tupTitle.setObjectName("tupTitle")

        #self.listWidget = PartList.PartListWgt(self.centralwidget)  # 품종정보 리스트
        #self.listWidget.setGeometry(QRect(10, 90, 640, 360))
        #self.listWidget.setObjectName("listWidget")
        self.fvideoW = VideoWindow.VideoWindow(self.centralwidget)
        self.fvideoW.setGeometry(QRect(10, 90, 640, 360))
        

        self.infomsg = QTextEdit(self.centralwidget) # 시스템 로그정보창
        self.infomsg.setGeometry(QRect(1300,110, 600, 530))
        self.infomsg.setStyleSheet("background-color: gray; border: 1px solid gray;")
        self.infomsg.setTextColor(QColor(255, 255, 255))     

        self.graph = plot.PlotGraph(self.centralwidget) # 시그널 오는 상황을 그래프로차트로 나타냄
        self.graph.setGeometry(QRect(1300,650, 600, 350))
       
        self.hangerBtn = QPushButton(self.centralwidget)  # 행거 번호 확인  
        self.hangerBtn.setText('행거번호' )
        self.hangerBtn.setGeometry(QRect(10,460, 180, 30))
        self.hangerBtn.clicked.connect(self.hangerNoCheck)     

        self.hangerNoEdit = QLineEdit(self.centralwidget) 
        self.hangerNoEdit.setGeometry(QRect(210, 460, 250, 25))
        #self.hangerNoCheck()          

        self.hangerUpBtn = QPushButton(self.centralwidget)  # zivid capture 
        self.hangerUpBtn.setText('zivid' )
        self.hangerUpBtn.setGeometry(QRect(465,460, 80, 30))
        self.hangerUpBtn.clicked.connect(self.zividCapture)       

        self.camBtn = QPushButton(self.centralwidget)  # zivid capture 
        self.camBtn.setText('Loading cam' )
        self.camBtn.setGeometry(QRect(550,460, 80, 30))
        self.camBtn.clicked.connect(self.camCapture)                  

        self.f2videoW = VideoWindow.VideoWindow(self.centralwidget)
        self.f2videoW.setGeometry(QRect(10,530, 640, 480))
        #

        
        self.fixB = QLabel(self.centralwidget) 
        self.fixB.setGeometry(QRect(660, 85, 50, 20))
        self.fixB.setFont(self.bold)
        self.fixB.setText("고정부스:")
        self.fixB.setStyleSheet("font-weight: bold;")  # Set the font weight to bold
        
        self.fixProduct = QLabel(self.centralwidget)
        self.fixProduct.setGeometry(QRect(730, 80, 220, 25))
        self.fixProduct.setText("Product")
        self.fixProduct.setFont(QFont("Arial", 18))  # Increase the font size to 18
        self.fixProduct.setStyleSheet("font-weight: bold;")  

        self.pro_comboBox1 = QComboBox(self.centralwidget)
        self.pro_comboBox1.setGeometry(QRect(950, 80, 250, 25))
        for v in product_q_dict.values():
            self.pro_comboBox1.addItem(v)
        self.pro_comboBox1.activated[str].connect(self.set_product_value1)
        
        self.pro1_input = QLineEdit(self.centralwidget)
        self.pro1_input.setGeometry(QRect(1200, 80, 50, 25))
        self.pro1_input.setText("0")
        self.pro1_input.returnPressed.connect(self.set_product_code1)

        
        self.rcm_k1 = RobotControlManager(self.centralwidget, "KA1")
        self.rcm_k1.setGeometry(QRect(660,105, 300, 300))
        self.rcm_k1.setObjectName("rcm_k1")
        self.rcm_k1.setSignal(self.SendCommandRobot)
                
        self.rcm_k2 = RobotControlManager(self.centralwidget, "KA2")
        self.rcm_k2.setGeometry(QRect(970,105, 300, 300))
        self.rcm_k2.setObjectName("rcm_k2")
        self.rcm_k2.setSignal(self.SendCommandRobot)
        
        self.wwB = QLabel(self.centralwidget) 
        self.wwB.setGeometry(QRect(660, 410, 50, 30))
        self.wwB.setFont(self.bold)
        self.wwB.setText("WW부스:")
        
        self.wwProduct = QLabel(self.centralwidget)
        self.wwProduct.setGeometry(QRect(730, 410, 220, 25))
        self.wwProduct.setText("Product")
        self.wwProduct.setFont(QFont("Arial", 18))  # Increase the font size to 18
        self.wwProduct.setStyleSheet("font-weight: bold;")  
        
        self.pro_comboBox2 = QComboBox(self.centralwidget)
        self.pro_comboBox2.setGeometry(QRect(950, 410, 250, 25))
        for v in product_q_dict.values():
            self.pro_comboBox2.addItem(v)
        self.pro_comboBox2.activated[str].connect(self.set_product_value2)        
  
        self.pro2_input = QLineEdit(self.centralwidget)
        self.pro2_input.setGeometry(QRect(1200, 410, 50, 25))
        self.pro2_input.setText("0")
        self.pro2_input.returnPressed.connect(self.set_product_code2)     

        self.rcm_w1 = RobotControlManager(self.centralwidget, "WW1")
        self.rcm_w1.setGeometry(QRect(660,435, 300, 300))
        self.rcm_w1.setObjectName("rcm_w1")
        self.rcm_w1.setSignal(self.SendCommandRobot)

        self.rcm_w2 = RobotControlManager(self.centralwidget, "WW2")
        self.rcm_w2.setGeometry(QRect(970,435, 300, 300))
        self.rcm_w2.setObjectName("rcm_w2")
        self.rcm_w2.setSignal(self.SendCommandRobot)
        
        self.tsB = QLabel(self.centralwidget) 
        self.tsB.setGeometry(QRect(660, 740, 80, 20))
        self.tsB.setFont(self.bold)
        self.tsB.setText("TS부스")
        
        self.tsProduct = QLineEdit(self.centralwidget) 
        self.tsProduct.setGeometry(QRect(750, 740, 250, 20))
        self.tsProduct.setText("Product")            

        self.rcm_t1 = RobotControlManager(self.centralwidget, "TS1")
        self.rcm_t1.setGeometry(QRect(660,770, 300, 300))
        self.rcm_t1.setObjectName("rcm_t1")
        self.rcm_t1.setSignal(self.SendCommandRobot)

        self.rcm_t2 = RobotControlManager(self.centralwidget, "TS2")
        self.rcm_t2.setGeometry(QRect(970,770, 300, 300))
        self.rcm_t2.setObjectName("rcm_t2")
        self.rcm_t2.setSignal(self.SendCommandRobot)

        self.system = SystemControlManager(self.centralwidget)
        self.system.setGeometry(QRect(1300,5, 600, 100))
        self.system.setObjectName("system")

        self.led_strip_label = QLabel(self.centralwidget)        
        self.led_strip_label.setObjectName("led_strip_label")

        self.stylesheets = {
            "led_strip_label": self.led_strip_label.styleSheet()
        }
        self.led_strip_lock = threading.Lock()
        self.led_strip_flashing = False
        self.led_strip_on_count = 1
        self.led_strip_colour = "grey"
        self.led_strip_label.setText("Version:0.8.4 24/06")
        self.set_led_strip_label_colour(self.led_strip_colour)
        self.led_strip_label.setGeometry(QRect(440, 5, 140, 20))

        self.shutdownB = QPushButton(self.centralwidget)
        self.shutdownB.setText("Reset Data") 
        self.shutdownB.setGeometry(QRect(450,35,120,30))
        self.shutdownB.clicked.connect(self.resetData) #//;

        self.lcd_timer = QTimer()
        self.lcd_timer.timeout.connect(self.timeout)
        self.lcd_timer.start(1000)  # ms

        self.kpub1 = None
        self.kpub2 = None
        self.kpub3 = None
        MainWindow.setCentralWidget(self.centralwidget)        
        self.retranslateUi(MainWindow)
        #self.fvideoW.start()
        QMetaObject.connectSlotsByName(MainWindow)

    def retranslateUi(self, MainWindow):
        _translate = QCoreApplication.translate
        MainWindow.setWindowTitle(_translate("MainWindow", "Fursys turch up powder coating system controller"))

    def setPublisher(self, pub):
        self.rcm_k1.setCommandPublisher(pub.ka1)
        self.rcm_k2.setCommandPublisher(pub.ka2)
        self.rcm_w1.setCommandPublisher(pub.ww1)
        self.rcm_w2.setCommandPublisher(pub.ww2)
        self.rcm_t1.setCommandPublisher(pub.ts1)
        self.rcm_t2.setCommandPublisher(pub.ts2)
        self.kpub1 = pub.kdp1
        self.kpub2 = pub.kdp2
        self.kpub3 = pub.kdp3

    def shutdown(self):
        print(" Shutdown Event!!!! main_ui py")
        self.system_shutdown_enalbled.emit(True)    
        
    def product_code_select(self):
        textMessage = ''
        if self.fixProduct.isChecked():
            textMessage = "plc product name "
            
            self.rcm_k1.setProductSource("PLC")
            
        elif self.kaDBProduct.isChecked():
            textMessage = "database product name "
            self.rcm_k1.setProductSource("DB")
            
        self.rcm_k1.setMessage(textMessage)
        self.rcm_k2.setMessage(textMessage)

    def set_product_value1(self, text):
        code = next((key for key, value in product_q_dict.items() if value == text), None)
        if code is None:
            print("code is None")
            return
        self.pro1_input.setText(str(code))
        pName = product_dict[code]
        msg = std_msgs.String()
        msg.data = pName
        self.kpub1.publish(msg)
        self.setProductName1(pName)        
        self.update_report("product code :"+str(pName))
        
    def set_product_value2(self, text):
        code = next((key for key, value in product_q_dict.items() if value == text), None)
        if code is None:
            print("code is None")
            return
        self.pro2_input.setText(str(code))
        pName = product_dict[code]
        msg = std_msgs.String()
        msg.data = pName
        self.kpub2.publish(msg)
        self.setProductName2(pName)        
        self.update_report("product code :"+str(pName))  
              
    def set_product_code1(self):
        text = self.pro1_input.text()                
        code = product_dict[int(text)]
        if code is None:
            print("code is None")
            return
        keyCode = product_q_dict[int(text)]
        index = self.pro_comboBox1.findText(keyCode)
        if index >= 0:
            self.pro_comboBox1.setCurrentIndex(index)
        msg = std_msgs.String()
        msg.data = code
        self.kpub1.publish(msg)
        self.setProductName1(code)        
        self.update_report("product code :"+str(code))
        
    def set_product_code2(self):
        text = self.pro2_input.text()
        msg = std_msgs.String()        
        code = product_dict[int(text)]
        if code is None:
            print("code is None")
            return
        keyCode = product_q_dict[int(text)]
        index = self.pro_comboBox2.findText(keyCode)
        if index >= 0:
            self.pro_comboBox2.setCurrentIndex(index)
        msg.data = code
        self.kpub2.publish(msg)
        self.setProductName2(code)
        self.update_report("product code :"+str(code))    
        
    def timeout(self):
        currTime = QTime.currentTime().toString("hh:mm:ss")        
        self.lcd.display(currTime)
        self.graph.update_data()
        if self.togggle:
            temp = self.rcm_sql.findLocationHangerList(1)
            self.hangerNo = temp + 150
            
            if  self.hangerNo > 240 :
                self.hangerNo =  self.hangerNo -240
            self.hangerNoEdit.setText(str(self.hangerNo))
            #self.listWidget.updateData()
            #self.listWidget.selectRow(self.hangerNo-1)
            self.togggle = False
        else :
            self.togggle = True


    def hangerNoCheck(self): # 행거 번호를 조회 해온다.
        self.hangerNo = self.rcm_sql.findLocationHangerList(92)
        self.hangerNoEdit.setText(str(self.hangerNo))   

    def zividCapture(self): #zivid camaer capture 한다.
        self.z_capture_enabled.emit(True)
        self.update_msg(" capture 3d zivid") 
        

    def camCapture(self): #zivid camaer capture 한다.
        self.c_capture_enabled.emit(True)
        self.update_msg(" capture 3d intel 부스카메라") 
        

    def onActivatedCombo(self, text):
        speed = float(text)  
        self.rcm_k1.setSpeed(speed)
        self.rcm_k2.setSpeed(speed)
        self.rcm_w1.setSpeed(speed)
        self.rcm_w2.setSpeed(speed)
        self.rcm_t1.setSpeed(speed)
        self.rcm_t2.setSpeed(speed)          
        self.cb.setDisabled(True)

            
    def drawImageLabel1(self, depthFrame):   
        qt_img = self.convert_cv_qt640(depthFrame)        
        #self.image_label1.setPixmap(qt_img)

    def convert_cv_qt640(self, frame):
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        convert_to_Qt_format = QtGui.QImage(rgb_image.data, w, h, bytes_per_line, QtGui.QImage.Format_RGB888)
        return QPixmap.fromImage(convert_to_Qt_format.scaled(640, 480,Qt.KeepAspectRatio))  

    def firstSensor(self, sensorBool):
        self.system.firstSensor(sensorBool)

    def secondSensor(self, sensorBool):
        self.system.secondSensor(sensorBool)
        
    def thridSensor(self, sensorBool):
        self.system.thridSensor(sensorBool)

    def forthSensor(self, sensorBool):
        self.system.forthSensor(sensorBool)
        
    def setSpeed(self, speedV):
        speedText = format(round(speedV,3),".2f")
        self.system.lbl_speed.setText(speedText)
    
    def setProductName1(self, pName):
        self.fixProduct.setText(pName)
    def setProductName2(self, pName):
        self.wwProduct.setText(pName)
    def setProductName3(self, pName):
        self.tsProduct.setText(pName)

    def set_video1_check(self):
        url = "http://192.9.226.9:9900/"
        self.update_msg("connect to" + url)
        try :
            rep = requests.get(url, timeout=1)
            if rep.status_code == 200 :
                self.fvideoW.setURL(url+"video")
                self.update_msg("sucess connect " + url)
                self.fvideoW.start()
            else :
                self.update_msg("connect status_code =", rep.status_code)
        except requests.ConnectionError:
            self.update_msg("connect error")
        except requests.Timeout:
            self.update_msg("connect Timeout")
        except requests.RequestException as e:
            self.update_msg(f"ERROR: {e}")

    def set_video2_check(self):
        url = "http://192.168.0.52:5000/"
        self.update_msg("connect to" + url)
        try :
            rep = requests.get(url, timeout=1)
            if rep.status_code == 200 :
                self.f2videoW.setURL(url+"video_feed")
                self.update_msg("sucess connect " + url)
                self.f2videoW.start()
            else :
                self.update_msg("connect f2 status_code =", rep.status_code)
        except requests.ConnectionError:
            self.update_msg("connect f2 error")
        except requests.Timeout:
            self.update_msg("connect f2 Timeout")
        except requests.RequestException as e:
            self.update_msg(f"ERROR:f2  {e}")

                    
    def resetData(self):
        self.system.lbl1.setText("속도")
        self.rcm_k1.renew_robot_motion_name()
        self.rcm_k2.renew_robot_motion_name()
        self.rcm_t1.renew_robot_motion_name()
        self.rcm_t2.renew_robot_motion_name()
        self.rcm_w1.renew_robot_motion_name()
        self.rcm_w2.renew_robot_motion_name()
        self.system_resetData_enalbled.emit(True)
        

    def led_strip_timer_callback(self):
        with self.led_strip_lock:
            if self.led_strip_flashing:
                if self.led_strip_on_count > 0:
                    self.led_strip_on_count = 0
                    self.set_led_strip_label_colour("none")
                else:
                    self.led_strip_on_count += 1
                    self.set_led_strip_label_colour(self.led_strip_colour)
            else:  # solid
                self.led_strip_on_count = 1
                self.set_led_strip_label_colour(self.led_strip_colour)

    def set_led_strip_colour(self, colour):
        with self.led_strip_lock:
            self.led_strip_colour = colour
            self.led_strip_flashing = False if self.led_strip_colour == "grey" else True

    def set_cancel_push_button_colour(self, val):
        background_colour = "green" if val else "none"
        self.ui.cancel_push_button.setStyleSheet(
            self.stylesheets["cancel_push_button"] + "\n" +
            "background-color: {}".format(background_colour)
        )

    def set_scan_push_button_colour(self, val):
        print("style: {}".format(self.ui.scan_push_button.styleSheet()))
        background_colour = "green" if val else "none"
        self.ui.scan_push_button.setStyleSheet(
            self.stylesheets["scan_push_button"] + "\n" +
            "background-color: {}".format(background_colour)
        )

    def set_led_strip_label_colour(self, colour):
        self.led_strip_label.setStyleSheet(
            self.stylesheets["led_strip_label"] + "\n" +
            "color: {};".format(colour)
        )        
    def update_msg(self, text) :
        with self.lock:
            self.inform_cnt += 1
            if self.inform_cnt > 300:
                self.infomsg.clear()
                self.inform_cnt = 0            
            now = time.localtime()
            str_time = '%02d.%02d.%02d: ' % (now.tm_hour, now.tm_min, now.tm_sec)            
            self.infomsg.append(str_time+text)

    @pyqtSlot(str)
    def update_report(self, str): # 
        self.update_msg(str) 
    def update_msg_k1(self, str): # 
        self.rcm_k1.setMessage(str) 
    def update_msg_k2(self, str): # 
        self.rcm_k2.setMessage(str)
    def update_msg_w1(self, str): # 
        self.rcm_w1.setMessage(str) 
    def update_msg_w2(self, str): # 
        self.rcm_w2.setMessage(str)
    def update_msg_t1(self, str): # 
        self.rcm_t1.setMessage(str) 
    def update_msg_t2(self, str): # 
        self.rcm_t2.setMessage(str)
                    

    @pyqtSlot(np.ndarray)
    def update_ColorImage(self, cv_img): #top View Camera 
        self.drawImageLabel1(cv_img)
 
    @pyqtSlot(int)
    def update_hanger(self, h):
        self.graph.update_data_hanger(h)



    @pyqtSlot(int,int)
    def update_first(self, diff,h):
        self.graph.update_data_first(diff,h)
    def update_second(self, diff,h):
        self.graph.update_data_second(diff,h)
    def update_third(self, diff,h):
        self.graph.update_data_third(diff,h)

       
