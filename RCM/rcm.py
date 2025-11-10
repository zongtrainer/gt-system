from os import lseek
from tkinter.tix import Tree
from PyQt5.QtWidgets import QApplication, QSpinBox,QVBoxLayout, QHBoxLayout, QPushButton, QTextEdit, \
                            QInputDialog, QSizePolicy, QLabel, QGroupBox, QComboBox, \
                            QLineEdit, QTableWidgetItem, QMessageBox
from PyQt5.QtGui import QColor, QFont, QPixmap
from PyQt5.QtCore import pyqtSlot, Qt
import std_msgs.msg as std_msgs
from . import JsonLoader
import sys

from .rcm_sql_booth import RcmSqlBooth
from .rcm_data import RcmData as rd
from .rcm_flag import RCM_Flag as rf

from gt.mod.gui import ledIndicator
import time


LINE_MAX = 1000


product_dict = { '0242':14,
                '02333':14,}


class QPushButtonOperation(QPushButton):
    def __init__(self, parent = None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        font = QFont("Helvetia", 10)
        #font.setBold(True)
        self.setFont(font)
        self.setStyleSheet("""
        QPushButton {
            background-color:rgb(245, 245, 245);
            color:black;
        }
        QPushButton:hover {
            background-color:rgb(255, 255, 255);
            color:black;
        }
        """)
basicMotionsList = ["safty","avoid","clean","check"]
class RobotControlManager(QGroupBox):
    thread_rcm = None

    def __init__(self, parent, name):
        super().__init__(parent)
    
        self.button_push = 0
        self.robot_name = name
        self.product = ""

        #self.avi_record_flag = True
        self.bold = QFont()
        self.bold.setBold(True)
        self.bold.setWeight(75)
        self.cmdSignal = None
        self.controlMode = False # 시스템 시동과 동시에 수동모드여야 함.
        self.mavizMode = False
        self.realMode = False
        
        self.condition = 0
        self.setup()
        self.panel(name)
        

    def setup(self):
        self.rcm_json_data = JsonLoader.JsonLoader()
        self.robot_info = self.rcm_json_data.load_data("mgt")
        self.line_num = int(self.robot_info["robot"]["number"])
        rd.robot_number = int(self.robot_info["robot"]["number"])        
        self.rcm_sql_booth = RcmSqlBooth(rd.robot_number)

    def panel(self, name):  
        box0 = QHBoxLayout()
        self.RobotID = QLabel()
        self.RobotID.setText(name)
        self.RobotID.setObjectName(name)
        box0.addWidget(self.RobotID)

        self.indi = ledIndicator.ledIndicator(self)
        self.indi.clicked.connect(self.server_reboot)
        self.indi.setDisabled(True) 
        box0.addWidget(self.indi)

        self.stateL = QLabel()
        self.stateL.setText("[disable]")
        self.stateL.setObjectName("stateL")
        box0.addWidget(self.stateL)        

        box1 = QHBoxLayout()
        self.btn = QPushButtonOperation('안전위치')
        self.btn.clicked.connect(self.set_Robot_Home_Position)
        box1.addWidget(self.btn)
        self.btn2 = QPushButtonOperation('정비위치')
        if name == "WW2" :
            self.btn2.setStyleSheet("background-color: rgb(128, 128, 128)")
        else :
            self.btn2.clicked.connect(self.camMode)

        box1.addWidget(self.btn2)
        self.btn3 = QPushButtonOperation('수동')
        self.btn3.clicked.connect(self.control_mode)        
        box1.addWidget(self.btn3)
        self.btn4 = QPushButtonOperation('작업중단')
        self.btn4.clicked.connect(self.cancel_task)         
        box1.addWidget(self.btn4)      

        subBox = QVBoxLayout()
        self.btn5 = QPushButtonOperation('MAVIZ')
        self.btn5.clicked.connect(self.mavizReceive)         
        subBox.addWidget(self.btn5)    
        self.btn6 = QPushButtonOperation('실시간')
        self.btn6.clicked.connect(self.realTimeMode)         
        subBox.addWidget(self.btn6) 
        box1.addLayout(subBox)           
        
        #self.btn3.setStyleSheet("background-color: rgb(0, 255, 0)")

        box2 = QHBoxLayout()     
        self.pb = QComboBox()
        self.pb.addItem('Product')
        self.pb.activated[str].connect(self.onActivatedComboPB)
        box2.addWidget(self.pb) 

        self.spinbox = QSpinBox()
        self.spinbox.setMinimum(0)
        self.spinbox.setMaximum(50)
        self.spinbox.setSingleStep(1)
        self.spinbox.valueChanged.connect(self.onValueChange)
        box2.addWidget(self.spinbox)  
        
        self.basicMotion= QComboBox()
        self.basicMotion.addItem("기본동작")  
        self.basicMotion.activated[str].connect(self.onActivatedComboBM)
        box2.addWidget(self.basicMotion)    
          
        box3 = QHBoxLayout()        
        self.readyPose = QPushButtonOperation('대기')  # 나중에 연결상태표시를 아이콘으로 했으면 함.
        self.readyPose.clicked.connect(self.motionRecord)
        box3.addWidget(self.readyPose)

        self.record = QPushButtonOperation('기록')
        self.record.clicked.connect(self.testMode2)
        box3.addWidget(self.record)
        
        self.runMode = QPushButtonOperation('RUN')
        self.runMode.clicked.connect(self.execaute)
        box3.addWidget(self.runMode)

        self.stepMode = QPushButtonOperation('step')
        self.stepMode.clicked.connect(self.stepSend)
        box3.addWidget(self.stepMode)  
        
        self.nozzel = QPushButtonOperation('노즐')
        self.nozzel.clicked.connect(self.set_Fixed_Gun_Status)
        box3.addWidget(self.nozzel)

        self.infomsg = QLineEdit() #QTextEdit()
        self.infomsg.resize(300,140)
        #self.infomsg.setStyleSheet("background-color: black; border: 1px solid gray;")
        #self.infomsg.setTextColor(QColor(255,255,0))
        self.infomsg.setText('Robot Control Manager 실행')
        self.resultmsg = QLineEdit() #QTextEdit()        
        self.recordtmsg = QLineEdit() #QTextEdit()        
        self.startTime = QLineEdit()
        

        self.startChangeBtn = QPushButtonOperation('시작시간변경')
        self.startChangeBtn.setFixedHeight(20)
        self.startChangeBtn.clicked.connect(self.send_start_time)
        
        startChgBox = QHBoxLayout()
        startChgBox.addWidget(self.resultmsg)
        startChgBox.addWidget(self.startTime)
        startChgBox.addWidget(self.startChangeBtn)

        result_box = QVBoxLayout()
        result_box.addLayout(box0)         
        result_box.addLayout(box1)
        result_box.addLayout(box2)
        result_box.addLayout(box3)        
        result_box.addWidget(self.infomsg)
        result_box.addLayout(startChgBox)     
        result_box.addWidget(self.recordtmsg)             

        self.setLayout(result_box)
        self.get_robot_motion_name()
        self.get_basic_motion_name()

    def setCommandPublisher(self, pub):
        self.publisher = pub
        msg = std_msgs.String()
        msg.data = "STARTSERVER"
        self.publisher.publish(msg)

    def setProductCode(self, code):
        self.product = code

    def cmdPublish(self, cmd):
        if self.publisher is not None:
            msg = std_msgs.String()
            msg.data = cmd
            self.publisher.publish(msg)
        else :
            print ("publisher is None")

    def setSignal(self, cmd_signal):
        self.cmdSignal = cmd_signal

    def control_mode(self):
        if self.controlMode  :
            self.controlMode = False
            self.cmdPublish("MAN")  
            self.btn3.setStyleSheet("background-color: rgb(128, 128, 128)")
            self.setModeColorWhite()
            self.btn3.setText("MAN")
            
            self.clearMessage()       
        else :
            self.controlMode = True
            self.btn3.setStyleSheet("background-color: rgb(0, 255, 0)")
            self.setModeColorGray()
            self.cmdPublish("AUTO")
            self.btn3.setText("AUTO")            

        self.mavizMode = False
        self.btn5.setText("OFF")
        self.btn5.setStyleSheet("background-color: rgb(128, 128, 128)")               

    def setModeColorGray(self):
        self.readyPose.setStyleSheet("background-color: rgb(158, 158, 158)")
        self.record.setStyleSheet("background-color: rgb(158, 158, 158)")
        self.runMode.setStyleSheet("background-color: rgb(158, 158, 158)")
        self.stepMode.setStyleSheet("background-color: rgb(158, 158, 158)")
        self.nozzel.setStyleSheet("background-color: rgb(158, 158, 158)") 

    def setModeColorWhite(self):
        self.readyPose.setStyleSheet("background-color: rgb(245, 245, 245)")
        self.record.setStyleSheet("background-color: rgb(245, 245, 245)")
        self.runMode.setStyleSheet("background-color: rgb(245, 245, 245)")
        self.stepMode.setStyleSheet("background-color: rgb(245, 245, 245)")
        self.nozzel.setStyleSheet("background-color: rgb(245, 245, 245)") 

    def setMessage(self, msg):         
        #print ("rcm Message "+msg)  
        if msg.startswith('Server accept'):
            self.setConnectionState(True)
            self.stateL.setStyleSheet("background-color: rgb(0, 255, 0)")
        elif  msg.startswith('Not Connected'):
            self.stateL.setStyleSheet("background-color: rgb(128, 128, 128)")
            self.setConnectionState(False)
        elif  msg.startswith('Connect Client'):
            self.stateL.setStyleSheet("background-color: rgb(0, 255, 0)")
            self.setConnectionState(True)
        elif  msg.startswith('Red'):
            self.setConnectionState(True)   
            self.stateL.setStyleSheet("background-color: rgb(255, 0, 0)")
        elif  msg.startswith('Yellow'):
            self.setConnectionState(True)
            self.stateL.setStyleSheet("background-color: rgb(255, 255, 0)")
        elif  msg.startswith('Green'):
            self.setConnectionState(True)      
            self.stateL.setStyleSheet("background-color: rgb(0, 255, 0)")   
        elif msg.startswith('Error'):
            self.stateL.setStyleSheet("background-color: rgb(0, 255, 0)") 
            self.controlMode = False
            self.btn3.setStyleSheet("background-color: rgb(128, 128, 128)")
            self.btn3.setText("MAN")
            self.infomsg.setText(msg) 
        elif msg.startswith('Record'):
            self.recordtmsg.setText(msg)
        elif msg.startswith('start'):
            cmdlist = msg.split(":") 
            startTimeStr = cmdlist[1]            
            self.resultmsg.setText(cmdlist[2])    
            self.startTime.setText(startTimeStr)        
        elif msg.startswith('speed'):
            self.recordtmsg.setText(msg)            
        else :  
            self.infomsg.clear()   
            self.infomsg.setText(msg) 
            #print("---------")             
    def clearMessage(self):
        self.resultmsg.clear()    
        self.startTime.clear() 
        self.infomsg.clear() 
        self.recordtmsg.clear()   

    def setConnectionState(self, state):
        self.indi.setEnabled(state) 
        self.indi.setChecked(state)
        if state :            
            self.stateL.setText("Connected")
        else :    
            self.stateL.setText("disable")


### Functions # ====================================================================================================== #
    def set_Robot_Home_Position(self):
        self.cmdPublish("HOME")
        self.controlMode = False  #manual 모드로 전환
        self.btn3.setStyleSheet("background-color: rgb(128, 128, 128)")
        self.btn3.setText("수동")
        self.mavizMode = False
        self.btn5.setText("OFF")
        self.btn5.setStyleSheet("background-color: rgb(128, 128, 128)")     
        self.setModeColorWhite()     
        time.sleep(0.2)
        self.cmdPublish("MAN")
        self.clearMessage()

    def reset_server(self):
        self.cmdPublish("reset")

    def cancel_task(self):
        self.cmdPublish("CANCEL")
        self.controlMode = False  #manual 모드로 전환
        self.btn3.setStyleSheet("background-color: rgb(128, 128, 128)")
        self.btn3.setText("수동")
        self.mavizMode = False
        self.btn5.setText("OFF")
        self.btn5.setStyleSheet("background-color: rgb(128, 128, 128)")  
        self.setModeColorWhite() 
        time.sleep(0.2)
        self.cmdPublish("MAN")
        
    def mavizReceive(self):
        if self.mavizMode :
            self.cmdPublish("MAVIZ:OFF")
            self.mavizMode = False
            self.btn5.setText("MAVIZ")
            self.btn5.setStyleSheet("background-color: rgb(128, 128, 128)")
        else :
            self.cmdPublish("MAVIZ:ON")
            self.mavizMode = True
            self.btn5.setStyleSheet("background-color: rgb(0, 255, 0)")
            self.btn5.setText("ON")
            self.controlMode = False
            self.btn3.setStyleSheet("background-color: rgb(128, 128, 128)")
            self.btn3.setText("수동")            
          #manual 모드로 전환
        
    def realTimeMode(self):
        if self.realMode :
            self.cmdPublish("RealTime:OFF")
            self.realMode = False
            self.btn6.setText("실시간")
            self.btn6.setStyleSheet("background-color: rgb(128, 128, 128)")
            self.controlMode = False
            self.btn3.setStyleSheet("background-color: rgb(128, 128, 128)")
            self.btn3.setText("수동")             
        else :
            self.cmdPublish("RealTime:ON")
            self.realMode = True
            self.btn6.setStyleSheet("background-color: rgb(0, 255, 0)")
            self.btn6.setText("실시간")
            self.controlMode = True
            self.btn3.setStyleSheet("background-color: rgb(0, 255, 0)")
            self.cmdPublish("AUTO")
            self.btn3.setText("AUTO")          
          #auto 모드로 전환        
        

    def server_reboot(self):
        self.cmdPublish("SERVER_RESET")

    def execute(self):
        if len(self.product) > 1 :
            self.cmdPublish("EXCUTE_MOTION:"+self.product+ ":" +str(self.condition))
        else:
            self.alarm_message("알림","제품명이 선택되지 않았습니다.")
        
    def motionRecord(self):
        if self.controlMode :
            self.infomsg.setText("Automode !!!") 
        else :
            if len(self.product) > 1 :
                self.cmdPublish("RECORD:"+self.product+ ":" +str(self.condition))
            else :
                self.alarm_message("알림","제품명이 선택되지 않았습니다.")

    def execaute(self):
        if self.controlMode :
            self.infomsg.setText("Automode !!!") 
        else :        
            self.cmdPublish("EXECUTE")
        
    def stepSend(self):
        self.cmdPublish("OneStep")    
        #if self.controlMode :
        #    self.infomsg.setText("Automode !!!") 
        #else :         
        #    self.execute_robot_motion(self.product)    
            
    def testMode2(self):
        if self.controlMode :
            self.infomsg.setText("Automode !!!") 
        else :         
            self.cmdPublish("SENDORDER")
    
    def setSpeed(self, speed):
        if self.controlMode :
            self.infomsg.setText("Automode !!!") 
        else : 
            self.cmdPublish("SETSPEED:"+str(speed))
        
    def setProductSource(self, source):
        if source == 'DB':
            self.cmdPublish("DB_PRODUCT")
        else :
            self.cmdPublish("PLC_PRODUCT")
            

    def camMode(self):        
        rp = QMessageBox.question(self, "로봇이 개방모드로 움직입니다.","진행 하시려면 Yes 를 누르세요",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        if rp == QMessageBox.Yes :
            self.cmdPublish("CAM_MODE")
            self.mavizMode = False
            self.btn5.setText("OFF")
            self.btn5.setStyleSheet("background-color: rgb(128, 128, 128)")
        

    def onActivatedComboPB(self, text):
        if text == "product":
            return
        self.product = text 
        
    def onActivatedComboBM(self, text):
        if text == "기본동작":
            return
        self.cmdPublish(text)          

    def onValueChange(self):
        self.condition = str(self.spinbox.value())
        self.cmdPublish("COND:"+ self.condition)

    def get_basic_motion_name(self):        
        bm_list = self.rcm_sql_booth.load_Robot_Motion_Names(-1)
        for name in bm_list:
            #print("베이직모션 "+name)
            if name.startswith(self.robot_name):
                self.basicMotion.addItem(name)
                print(name + " append motions name ")

    def get_robot_motion_name(self):
        sql_List = self.rcm_sql_booth.load_Robot_Motion_Names(0)        
        for name in sql_List:
            self.pb.addItem(name)

    def renew_robot_motion_name(self):
        self.pb.clear()
        sql_List = self.rcm_sql_booth.load_Robot_Motion_Names(0)        
        for name in sql_List:
            self.pb.addItem(name)
        #self.comboBox.update()


    def execute_robot_motion(self, motion_name):
        motion_count, ok = QInputDialog.getInt(self,motion_name, '실행 횟수:')
        if ok:
            #table_Name = rd.robot_motions[motion_list.text()]
            print("실행할 모션 :", motion_name, "실행할 모션 :", motion_count)
            self.cmdPublish("EXCUTE_MOTION:"+motion_name+ ":" +str(motion_count))


    def get_product_name(self):
        self.item_list.setRowCount(0)
        if (self.button_push == 0):
            self.item_list.itemClicked.connect(self.send_product_name)
            self.button_push += 1
        else:
            self.item_list.itemClicked.disconnect(self.execute_robot_motion)
            self.item_list.itemClicked.connect(self.send_product_name)
        sql_List = self.rcm_sql_booth.load_product_code_list()
        cnt = 0
        for name in sql_List:
            #rd.robot_motions[str(cnt)] = name
            product_name = QTableWidgetItem(name)
            self.item_list.setRowCount(cnt + 1)
            self.item_list.setItem(0, cnt, product_name)
            product_name.setForeground(QColor(255, 0, 255))
            product_name.setFont(self.bold)
            cnt += 1

    def send_product_name(self):
        row_number = self.item_list.currentRow() + 1
        print("cnt", row_number)
        self.product_name = self.rcm_sql_booth.load_product_code(row_number) ###PLC에도 데이터 전송해야하는가??? PLC 몇번째 행거에 어떻게 데이터 넣는가???      
    
    def send_start_time(self):
        start_time = self.startTime.text


    def set_Fixed_Gun_Status(self):
        if self.controlMode :
            self.infomsg.setText("Automode !!!") 
            return
        
        if (rf.FLAG_GUN_SPRAYING_ON == False):
            rf.FLAG_GUN_SPRAYING_ON = True
            self.infomsg.setText('명령송신 : 도장건 켜짐')
            self.nozzel.setStyleSheet("background-color: rgb(0, 0, 255)")
            self.cmdPublish("PAINTING_GUN:1")
        else:
            rf.FLAG_GUN_SPRAYING_ON = False
            self.infomsg.setText('명령송신 : 도장건 꺼짐')
            self.nozzel.setStyleSheet("background-color: rgb(245, 245, 245)")
            self.cmdPublish("PAINTING_GUN:2")
                

    def manual_motion_mode(self):
        if(rf.FLAG_RECV_FROM_PLC_STOP == False):
            rf.FLAG_RECV_FROM_PLC_STOP = True
            self.motionMode.setStyleSheet("background-color: rgb(0, 255, 0)")         
            print("Auto Mode")  
        else:
            rf.FLAG_RECV_FROM_PLC_STOP = False
            self.motionMode.setStyleSheet("background-color: rgb(255, 0, 0)")
            print("Manual Mode")
            motion_number = "1"
            self.get_robot_motion_name()  
            motion_number, ok = QInputDialog.getText(self, '실행할 모션', '모션 번호:')
            if ok:
                rd.rcm_product_Name = rd.robot_motions[motion_number]
                print("실행할 모션 : ", rd.rcm_product_Name)
            elif (len(rd.rcm_product_Name) == 0):
                rd.rcm_product_Name = "None"

    def alarm_message(self,title, message ) :        
        dlg = QMessageBox(self)
        dlg.setWindowTitle(title)
        dlg.setText(message)
        button = dlg.exec()

        if button == QMessageBox.Ok:
            print("OK!")

    # def change_convey_belt_speed(self):
    #     rd.rcm_server.convey_speed = self.line_edit.text()
    #     print(rd.rcm_server.convey_speed)

    def keyPressEvent(self, e):       
        if e.key() == Qt.Key_0: 
            sys.exit()

        # elif e.key() == Qt.Key_Period: 
        #     sys.exit()

        elif e.key() == Qt.Key_1: 
            self.manual_motion_mode()

        # elif e.key() == Qt.Key_2: 
        #     self.saveStart()

        # elif e.key() == Qt.Key_3: 
        #     self.saveStop()

        elif e.key() == Qt.Key_4: 
            self.get_robot_motion_name()

        elif e.key() == Qt.Key_5: 
            self.execute_robot_motion()

        elif e.key() == Qt.Key_6: 
            self.set_Fixed_Gun_Status()

        elif e.key() == Qt.Key_7: 
            self.set_Robot_Home_Position()

        elif e.key() == Qt.Key_8: 
            self.set_robot_for_camera()

        elif e.key() == Qt.Key_9: 
            self.control_Recv_From_PLC()
            # if self.rcm.avi_record_flag == True:
            #     self.rcm.avi_record_flag = False
            #     self.nsource.aviWrite = False
            # else :
            #     self.rcm.avi_record_flag = True
            #     self.nsource.aviNum += 1
            #     self.nsource.aviWrite = True

        # elif e.key() == Qt.Key_Asterisk:
        #     self.manual_motion_mode()

# ==================================================================================================================== #
