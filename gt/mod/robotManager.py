#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import argparse
import functools
from logging import setLogRecordFactory
import math
import socket
import rclpy
import py_trees.console as console
import std_msgs.msg as std_msgs
import sys
import os
import threading
import uuid
import time
import datetime
from datetime import datetime, timedelta
sys.path.append("/home/mgt/anaconda3/envs/mgt/lib/python3.8/site-packages")
import serial
from gt import utilities

from gt.RCM.rcm_sql_booth import RcmSqlBooth
from gt.RCM.rcm_data import RcmData as rd
from gt.mod.robotFSM import robotFSM as rf
from gt.RCM.nodeTimer4Save import nodeTimer4Save
from gt.mod.realTimeMotion import realTimeMotion as rtm

nameTable = { '1' :"KA1", '2':"KA2" , '3':"WW1", '4':"WW2", '5':"TS1", '6': "TS2"}
portTable = { '1' :"9999", '2':"9998" , '3':"9997", '4':"9996", '5':"9995", '6': "9994"}
ipAddrTable = {'1':"192.168.0.14", '2':"192.168.0.15", '3':"192.168.0.24", '4':"192.168.0.25", '5':"192.168.0.34", '6':"192.168.0.35"}   
robotTpyeTable = {'1':"kawasaki", '2':"kawasaki", '3':"hyundai", '4':"hyundai", '5':"hyundai", '6':"hyundai"}   
speedTable = {'7.0','6.5','6.0','5.5','5.0','4.5','4.0'}

##############################################################################
# Class
##############################################################################
class robotManager(object):
    _my_name = ''
    _ipAddr = ''

    ser = serial.Serial(port='/dev/ttyUSB0',
                        baudrate = 57600,
                        parity=serial.PARITY_NONE,
                        stopbits=serial.STOPBITS_ONE,
                        bytesize=serial.EIGHTBITS,
                        timeout=1)
    
    def __init__(self, no):        
        self.client = None  # 접속된 클라이언트 robot
        self.rcm_sql = RcmSqlBooth(no)
        self.rno = no
        self.isSerialHigh = False
        self._my_name = nameTable[no]
        self.myFSM = rf(self._my_name)
        self.myFSM.idle() # 
        # self.get_parameter('robotName').get_parameter_value().string_value
        self._ipAddr = ipAddrTable[no]
        self.host = "192.168.0.11"
        self.port = int(portTable[no])
        self.robotID = int(no)
        self.last_cmd = ''
        self.robotType = robotTpyeTable[no]
        self.product_name1 = ""          
        self.product_name2 = ""        
        self.product_name3 = ""     
        self.old_Product_Name1 = "OLD"
        self.old_Product_Name2 = "OLD"   
        self.old_Product_Name3 = "OLD"   
        self.robotOpMode = "man"
        #self.get_parameter('robotIP').get_parameter_value().string_value
        nodeName = "robotManager"+self._my_name
        self.node = rclpy.create_node(nodeName)
        self.listTimerNode =[]
        self.workRecodeNo = 0 
        self.isServer = False
        self.isClient = False
        self.server_stop_threads = False  # thread stop
        self.client_socket = None
        self.firstConnect = False
        self.record_mode = False #send record 인지?
        self.record_try = False # 레코드가 실패 했을 경우 다시 시작 하기 위한 플래그
        self.record_cnt = 0  # 받은 레코드숫자
        self.length =0  # motion 숫자 
        self.oddEvenMode = False

        self.oneStepCount = 0
        self.sended_Data_Number =0
        self.delta_t = 0.0
        self.stdSpeed = 0.0
        self.oldTime = 0
        self.product_source_plc = True
        
        self.command_subscriber = self.node.create_subscription(
            msg_type=std_msgs.String,
            topic='/fursysCM/command/'+self._my_name,
            callback=self.command_callback,
            qos_profile=utilities.qos_profile_unlatched()
        )

        self.speed_subscriber = self.node.create_subscription(
            msg_type=std_msgs.Float32,
            topic='/PLC/speed',
            callback=self.speed_callback,
            qos_profile=utilities.qos_profile_unlatched()
        )        
          
        if  self.robotID == 1:
            self.sensor4_subscriber = self.node.create_subscription(
                msg_type=std_msgs.Int16,
                topic='/PLC/sensor4',
                callback=self.sensor1_callback,
                qos_profile=utilities.qos_profile_unlatched()
            )  
            self.product_subscriber1 = self.node.create_subscription(
                msg_type=std_msgs.String,
                topic='/DB/product1',
                callback=self.product1_callback,
                qos_profile=utilities.qos_profile_unlatched()
            ) 
        if self.robotID == 2:                
            self.sensor1_subscriber = self.node.create_subscription(
                msg_type=std_msgs.Int16,
                topic='/PLC/sensor1',
                callback=self.sensor1_callback,
                qos_profile=utilities.qos_profile_unlatched()
            )
            self.product_subscriber1 = self.node.create_subscription(
                msg_type=std_msgs.String,
                topic='/DB/product1',
                callback=self.product1_callback,
                qos_profile=utilities.qos_profile_unlatched()
            )                  
                

        if self.robotID == 3 or self.robotID == 4:           
            self.sensor2_subscriber = self.node.create_subscription(
                msg_type=std_msgs.Int16,
                topic='/PLC/sensor2',
                callback=self.sensor2_callback,
                qos_profile=utilities.qos_profile_unlatched()
            ) 
            self.product_subscriber2 = self.node.create_subscription(
                msg_type=std_msgs.String,
                topic='/DB/product2',
                callback=self.product2_callback,
                qos_profile=utilities.qos_profile_unlatched()
            ) 
            
        if self.robotID == 5 or self.robotID == 6:           
            self.sensor3_subscriber = self.node.create_subscription(
                msg_type=std_msgs.Int16,
                topic='/PLC/sensor3',
                callback=self.sensor3_callback,
                qos_profile=utilities.qos_profile_unlatched()
            )   
            self.product_subscriber3 = self.node.create_subscription(
                msg_type=std_msgs.String,
                topic='/DB/product3',
                callback=self.product3_callback,
                qos_profile=utilities.qos_profile_unlatched()
            ) 
        self.hanger_subscriber = self.node.create_subscription(
            msg_type=std_msgs.Int16,
            topic='/PLC/sensorH',
            callback=self.hanger_callback,
            qos_profile=utilities.qos_profile_unlatched()
        )  
        # 카메라에서 받은 신호 처리
        self.cam_subscriber = self.node.create_subscription(
            msg_type=std_msgs.String,
            topic='/'+self._my_name+"_CAM/detect",
            callback=self.cam_callback,
            qos_profile=utilities.qos_profile_unlatched()
        )          

        self.maviz_subscriber = self.node.create_subscription(
            msg_type=std_msgs.String,
            topic='/maviz/motion',
            callback=self.maviz_callback,
            qos_profile=utilities.qos_profile_unlatched()
        )  
   

        self.report_publisher = self.node.create_publisher(
            msg_type=std_msgs.String,
            topic="~/report",
            qos_profile=utilities.qos_profile_latched()
        )

        self.cam_publisher = self.node.create_publisher(
            msg_type=std_msgs.String,
            topic="/cam_command",
            qos_profile=utilities.qos_profile_latched()
        )        
        self.timer = self.node.create_timer(
            timer_period_sec=0.01,
            callback=self.update_and_publish
        ) 
       
        self.speed = 7.0
        self.oldSpeed = 7.0
        self.motionSpeed = 7.0
        self.duration_sec = 6.0
        self.motionTime = 8.0
        self.last_text = ''
        self.last_uuid = None
        self.lock = threading.Lock()
        self.flashing_timer = None
        self.old_Product_Name = "None"
        self.old_sensor1 = 0  # for KA2
        self.sensor1  = 0
        self.old_sensor2 = 0
        self.sensor2  = 0   
        self.old_sensor3 = 0
        self.sensor3  = 0 
        self.old_sensor4 = 0  # for KA1
        self.sensor4  = 0                
        self.new_Product_Count = 0  
        self.isNewProduct1 = False        
        self.isNewProduct2 = False
        self.isNewProduct3 = False
        self.product1HType = 0
        self.p1HangChechCnt = 0
        self.p2HangChechCnt = 0
        self.p3HangChechCnt = 0
        self.product2HType = 0
        self.product3HType = 0
        self.cond = 0 #motion condition
        self.combined_Joint_Angle_Data = []  #MOTION 
        self.oddEven_data = []  #홀짝 MOTION
        self.motion_length = 0
        self.rtm = rtm()
        self.motionsDict = {}  # 특정모션 DICTIONARY
        self.realTimeMotionDict = {}  #실시간모션 dict
        print(self._my_name+ " " +self.robotType + " " + str(self.robotID))
        self.sock_send_time = 0
        self.e_send_time = 0
        self.isRobotRunning = False
        self.speedChangeMode = False  #속도 변경 모드
        self.hangerCheck = False
        self.retry_cnt = 0
        self._stop = threading.Event()  
        self.lock = threading.Lock()      
        self.product_Static_Speed = "7.0"
        self.command_start_time = None
        self.thread_server = None
        self.server_socket_init()
        self.startServer()
        self.logFileName = ''
        self.hangerUnitTime =  15
        self.hookSignalOn = False
        self.oldDiffTime =0
        self.min_leadTime =0 
        self.realTimeMode = False
        self.oneshotRelay = False
        self.one_shot_mode = False
        self.last_age = 10

    def createFolder(self):
        to_date = datetime.now().strftime("%Y%m%d")   
        new_dir = '/home/mgt/worklog/'+to_date+ '/'
        if not os.path.exists(new_dir):
            os.mkdir(new_dir)
        
        self.f_path = new_dir
        now = time.localtime()
        str_time = '%02d%02d%02d' % (now.tm_hour, now.tm_min, now.tm_sec)
        self.logFileName = self.f_path+'/'+ self._my_name+'_'+ str_time + '.log'
        with open(self.logFileName,'w') as file:
            file.write(self._my_name +' start log mgt\n')
            
    def writeLog(self, txt):
        try :
            with open(self.logFileName,'a') as file:
                now = datetime.now()                        
                file.write(now.strftime("%H:%M:%S.%f")+' '+txt+'\n') 
        except Exception as e:
            print(self.logFileName + " writelog exception ")

  #여기서 주기적으로 실행여부를 결정하는 함수                
    def update_and_publish(self):
        try :
            if self.isSerialHigh :  #현대로봇제어신호
                if self.rno == '3' :
                    code = 'q'
                elif self.rno == '4' :
                    code = 'w'
                elif self.rno == '5' :
                    code = 'e'
                elif self.rno == '6' :
                    code = 'r'
                else :
                    code = 'q'
                self.ser.write(code.encode())
                self.isSerialHigh = False            
            self.min_leadTime = 0
            self.leadNodeCount = 0  # 남아 있는 노드 카운트
            # 시간이 되었는지를 확인 하는 인스턴스
            for node in self.listTimerNode:                
                if node.checkAge():
                    self.ageText = str(node.age)
                    self.leadNodeCount = self.leadNodeCount + 1 #wait node counter
                    leadTime = node.getLife()                    
                    if self.leadNodeCount > 1 :                        
                        if self.min_leadTime < leadTime :
                            self.min_leadTime = leadTime
                    self.min_leadTime = leadTime
                else :
                    if not self.realTimeMode :
                        resultMsg = 'EXE: ' + node.name +':'+ str(node.checkDiff()) + ' : ' + str(node.getLife()) + ' : ' + str(node.convey_speed) + 'm/m'
                        if self.myFSM.am_I_idle: 
                            self.EXECUTE(node.name)
                            with self.lock:
                                self.myFSM.running(self.motionTime,node.name)
                            resultMsg = resultMsg + ":" +self._my_name + " : "+ str(self.speed) + "m/m" + " lt="+str(self.min_leadTime)
                        else :
                            resultMsg = resultMsg + ": robot working!!! and this motion skip!"                                         
                        node.stop()
                        self.listTimerNode.remove(node)
                        del node
                        self.repotPublish(resultMsg + " clear Node" )                        
                    else : # 실시간 모드 
                        print("realtime:"+self._my_name + " " + node.name +':')
                        self.one_shot_mode = True
                        self.oneStepCount = 0 
                        node.stop()
                        self.listTimerNode.remove(node)
                        del node
                        self.repotPublish("EXEC: realtime: clear Node" ) 
                        
            # 속도변환모드 그리고 자동일때  
            if self.speedChangeMode and self.myFSM.state == 0 and self.robotOpMode == "auto" :                
                if self.new_Product_Count > 1 : 
                    if (self.min_leadTime > 4.0 or self.leadNodeCount ==0) :
                        if self.robotID == 1 or self.robotID == 2:         
                            product = self.product_name1                            
                        elif self.robotID == 3 or self.robotID == 4:                             
                            product = self.product_name2                             
                        elif self.robotID == 5 or self.robotID == 6:                            
                            product = self.product_name3                             
                        self.run_robot_with_combined_data(product,self.cond)  
                        if not self.realTimeMode : #실시간제어 모드가 아니라면 
                            self.sendRecordList()  
                            self.speedChangeMode = False                                           
                        rmsg = "Record: "+ product + ": c=" + str( self.cond) + " s="+str(self.motionSpeed) + " m:"+str(self.min_leadTime)+":"+str(self.leadNodeCount)
                        self.repotPublish(rmsg)
                    else :
                        if self.robotID == 3 or self.robotID == 4:                     
                            self.speedChangeMode = False   # 현대로봇의 반응속도가 느려서 못 따라가는 경우가 많음                            
                        #self.repotPublish("Recode waitting="+str(self.leadNodeCount)+ " min="+str(self.min_leadTime))
                else :
                    self.repotPublish("Record: 속도변경 스킵: 첫고리 "+str(self.min_leadTime))
                    self.speedChangeMode = False 
                
            if self.myFSM.timeToDie() :
                if self.myFSM.am_I_Recording():
                    self.repotPublish("ERROR : Motion Record time out!")
                    with self.lock:
                        self.myFSM.idle()
                elif self.myFSM.am_I_running():
                    self.repotPublish("ERROR :  Motion response time out")
                    with self.lock:
                        self.myFSM.idle()
                else :
                    self.repotPublish("ERROR : other reason !")
                    with self.lock:
                        self.myFSM.idle()
                #print("time to die")  
                
            if self.realTimeMode :
                #if (self.oneshotRelay is True):     
                #self.repotPublish("I am sending motion to ROBOT")
                if self.one_shot_mode :
                    print(self._my_name + " one shot: step:" + str(self.oneStepCount))
                    if self.oneStepCount < self.length:                        
                        self.oneStepSend()
                    else :
                        self.myFSM.idle()
                        self.setOddEvenData()
                        print(self._my_name + " step:" + str(self.oneStepCount) + " end!!!!!!!!!")
                        self.one_shot_mode = False
                        
        except Exception as e:
            self.repotPublish("ERROR :except update_and_publish " + e) 
            print(f"Error: update_and_publish {e}")
    
    def setOddEvenData(self):
        if self.oddEvenMode :
            if self.new_Product_Count % 2 == 0:
                self.combined_Joint_Angle_Data = self.oddEven_data[0] 
                print("\t set even data")       
            else :
                self.combined_Joint_Angle_Data = self.oddEven_data[1] 
                print("\t set odd data")                      

    
    def robotCheck(self):
        if not self.isRobotRunning and self.isClient :
            self.SEND_SPEED()
            #print("heart bit")
            #self.repotPublish(self._my_name+" heart bit to Robot ")

    def repotPublish(self, msg):
        message = std_msgs.String(data=msg)
        self.report_publisher.publish(message)
        self.writeLog(msg)
        

    def camPublish(self, msg):
        sendMsg = self._my_name+"_CAM:"+msg
        message = std_msgs.String(data=sendMsg)
        self.cam_publisher.publish(message)
        self.writeLog(" * camPublish * "+sendMsg)        

    def _get_report_string(self, width: int, label: str="robotManager") -> str:
        reportMsg = self._name + " report "
        return reportMsg

    def loadBasicMotions(self): # 기본 모션 데이터를 세팅 한다.\
        basicMotionsList = []
        bm_list = self.rcm_sql.load_Robot_Motion_Names(-1)
        for name in bm_list:
            if name.startswith(self._my_name):
                basicMotionsList.append(name)
                print(name + " append motions name ")
        for m_name in basicMotionsList:
            motion = eval(self.rcm_sql.load_motion_data(m_name, -1))[1]
            if motion is not None:
                self.motionsDict[m_name] = motion
                print("load motion : " +m_name)
                    
    def cam_callback(self, msg: std_msgs.String):
        self.writeLog("RM cam_callback[" +msg.data + "]" )
        #print(msg.data)a
        detectData = msg.data.split(":")
        if len(detectData) == 2 :
            # 수행번호 체크 node번호와 매치a
            for node in self.listTimerNode:
                if node.name == detectData[0]:
                    node.value = detectData[1]
                    break
        else :
            self.repotPublish(msg.data)
            
    def speed_callback(self, msg: std_msgs.Float32):
        self.speed = round(float(msg.data) ,2)             
        # 속도변경에 따라서 모션의속도를변경할지 여부를 결정 양산속도 기준 3 이상 0.16이상변화시에 적용
        if self.speed > 7.1 : # 나올수 없는 속도 값으로 에러임팅
            #self.repotPublish("speed :"+str(self.speed) )  
            return
        if abs(self.speed - self.oldSpeed) > 0.2 and self.speed > 3 :         
            self.motionSpeed = self.speed
            self.repotPublish("speed change :"+str(self.motionSpeed)  + " << "+str(self.oldSpeed))            
            self.speedChangeMode = True
            self.oldSpeed = self.motionSpeed
            #self.hangerUnitTime =  round((2000 / (self.speed * 16.66)),2) # 한행거당 걸리는시간 

    def hanger_callback(self, msg: std_msgs.Int16) :
        self.hangerSignal =  int(msg.data)  

    def load_delta_time(self, cond, product):
        """DB에서 motion 데이터를 로드하는 함수"""
        all_data_rows = self.rcm_sql.load_motion_all_data(cond, product)
        if all_data_rows is not None:
            self.delta_t =all_data_rows[0][0]
            self.stdSpeed = all_data_rows[0][1]
            print("delta_T ",self.delta_t )
            return  True
              
        return False

    def calculate_duration(self, delta_t, std_speed, current_speed):
        """속도에 따른 duration을 계산하는 함수"""
        if current_speed > 6.8:  # 이상의 속도에서는 기준 속도값을 7을 준용한다
            duration = delta_t
        elif current_speed < 1.3:
            duration = 0
        else:
            duration = round((std_speed/current_speed) * delta_t, 2)
        
        self.repotPublish(f"start TIME: {delta_t}: REAL {duration}")
        return duration

    def checkSpeed(self, cond, product):
        self.duration_sec = self.calculate_duration(
            self.delta_t,
            self.stdSpeed,
            self.speed
        )
        
        return self.duration_sec

    #이전 고리신호와 2초 이하에 들어 오는 같은 고리 신호는 무시 해야함.
    def checkMinTime(self):
        if self.new_Product_Count > 0 :
            diffTime = round(time.time() -self.oldTime,2)
            self.oldTime = time.time() 
            if diffTime > 1.6 :
                return True
            else :
                return False            
        self.oldTime = time.time()        
        return True

    # 가와사키 부스 신호 수신시 적용
    def sensor1_callback(self, msg: std_msgs.Int16):                        
        self.sensor1 = int(msg.data)     
        if self.robotOpMode != "auto":                            
            return              
        if self.robotID == 2 or self.robotID == 1:              
            if self.old_sensor1  == 0 and self.sensor1 == 1:  # 고리가 start 센서를 건드리는 순간    1 or 0                                             
                self.new_Product_Count = self.new_Product_Count + 1 #신품종이후 고리 카운트    
                print(" self.new_Product_Count = ",self.new_Product_Count)        
                if self.process_product_cycle(self.isNewProduct1,self.product_name1,self.product1HType):
                    self.isNewProduct1 = False
            
        self.old_sensor1 =  self.sensor1     
   
    # WW 부스에서 신호 처리 
    def sensor2_callback(self, msg: std_msgs.Int16):                        
        self.sensor2 = int(msg.data)          
        if self.robotOpMode != "auto":
            return              
        if self.robotID == 3 or self.robotID == 4:  
            if self.old_sensor2  == 0 and self.sensor2 == 1:  # 고리가 start 센서를 건드리는 순간    1 or 0                                
                self.new_Product_Count =   self.new_Product_Count + 1
                if self.process_product_cycle(self.isNewProduct2,self.product_name2,self.product2HType):
                    self.isNewProduct2 = False
                    
        self.old_sensor2 =  self.sensor2               
        
    def sensor3_callback(self, msg: std_msgs.Int16):                        
        self.sensor3 = int(msg.data)             
        if self.robotOpMode != "auto":
            return              
        if self.robotID == 5 or self.robotID == 6:  
            if self.old_sensor3  == 0 and self.sensor3 == 1:  # 고리가 start 센서를 건드리는 순간    1 or 0                                
                self.new_Product_Count =   self.new_Product_Count + 1
                if self.process_product_cycle(self.isNewProduct3,self.product_name3,self.product3HType):
                    self.isNewProduct3 = False
                    
        self.old_sensor3 =  self.sensor3        
        
    def getHangType(self,name):
        result = 0
        rows = self.rcm_sql.getHangerType(name)
        if rows is None:
            return 0
        else :
            for row in rows:
               result = row[0]
               #print(result)
        return result        
             
    def product1_callback(self, msg: std_msgs.String):        
        if self.product_source_plc :
            self.product_name1 = msg.data
           
            if (self.old_Product_Name1 != self.product_name1):   
                print(" plc 모드 robotManger :" + msg.data)                                                  
                self.new_Product_Count = 0  
                self.workRecodeNo = 0
                self.isNewProduct1 = True  #새품종 들어옴
                self.speedChangeMode = False #품종변경시에 어차피 속도값도 같이 변경됨
                self.old_Product_Name1 = self.product_name1
                self.product1HType = self.getHangType(self.product_name1)
                self.repotPublish(" NEW PRODUCT 1 " +self.product_name1 + " Hanger ="+str(self.product1HType))

    def product2_callback(self, msg: std_msgs.String):
        self.product_name2 = msg.data
        if (self.old_Product_Name2 != self.product_name2):                                                     
            self.new_Product_Count = 0  
            self.workRecodeNo = 0
            self.isNewProduct2 = True
            self.speedChangeMode = False #품종변경시에 어차피 속도값도 같이 변경됨
            self.old_Product_Name2 = self.product_name2            
            self.product2HType = self.getHangType(self.product_name2)
            print("product_name2 "+ self.product_name2)
    
    def product3_callback(self, msg: std_msgs.String):
        self.product_name3 = msg.data
        if (self.old_Product_Name3 != self.product_name3):                                                     
            self.new_Product_Count = 0
            self.workRecodeNo = 0  
            self.speedChangeMode = False #품종변경시에 어차피 속도값도 같이 변경됨
            self.isNewProduct3 = True
            self.old_Product_Name3 = self.product_name3     
            self.product3HType = self.getHangType(self.product_name3)      
            print("product_name3 "+ self.product_name3)       
        
    def maviz_callback(self, msg: std_msgs.String):
        #try:
        text = msg.data
        cmdList = msg.data.split(":")                                   
        if self.robotOpMode == 'maviz':
            print("cmd :", cmdList)
            print("cmd data :", cmdList[0])
            self.writeLog("maviz cmd [" +text+ "]" )  
            rID = int(cmdList[0])
            print("robot id =", rID)
            if self.robotID == rID :
                print(cmdList[1])
                poseData = "[ "+ cmdList[1] + " ]"
                self.mavizMotionSend(poseData)
            self.repotPublish(text)

    #명령을 받아서 수행하는 부분
    def command_callback(self, msg: std_msgs.String):
        self.writeLog("command excute [" +msg.data + "]" )
         # command parsing  
        cmd = msg.data
        if cmd == 'HOME':
            self.HOME()
            self.repotPublish("send Home")
        elif cmd == 'EMERGENCY':
            self.EMERGENCY()
        elif cmd == 'SET_MOTION':#PLC시작신호감지후 타이머설정
            self.setDelayMotionTimer()
        elif cmd == 'READY_MOTION':# 로봇 대기 모션으로 진입
            self.run_robot_with_combined_data()  
            with self.lock:                        
                self.myFSM.running(3,'ready')
        elif cmd.startswith('EXCUTE_MOTION'): 
            cmdList = cmd.split(":")
            print("motion name "+cmdList[1]+ " :" +cmdList[2])
            
            for i in range(int(cmdList[2])):
                ltm = (self.last_age + 3) * i 
                print("set Delay Motion timer ",i,ltm)
                self.setDelayMotionTimer(ltm)
            

        elif cmd == 'EXECUTE':
            self.EXECUTE("USER")
            with self.lock:                                        
                self.myFSM.running(self.motionTime,'E')
            self.repotPublish("EXE: Motion")
  
        elif cmd == "OneStep" :  
            self.oneStepSend()

        elif cmd.startswith("RealTime") :
            print("real time mode receivied")
            cmdList = cmd.split(":")
            if cmdList[1] == "ON":
                self.realTimeMode = True
                self.repotPublish("RealTime MODE")
                self.camPublish("detect:1")
            elif cmdList[1] == "OFF" :
                self.realTimeMode = False
                self.repotPublish("RealTime OFF") 
                self.camPublish("detect:0")           
            else :
                key = int(cmdList[1])
                print("key", key)
                self.repotPublish("RealTime KEY = "+ str(key))  
                
            
        elif cmd.startswith('RECORD'): 
            cmdList = cmd.split(":")
            print("motion name "+cmdList[1])
            self.motionRecord(cmdList[1],cmdList[2] ) 
            self.repotPublish(cmd)  
            with self.lock:                          
                self.myFSM.running(3,'R')          
        elif cmd == 'SENDORDER':
            self.sendRecordList()

        elif cmd == 'CAM_MODE':
            self.CAM_MODE()  
            self.robotOpMode = 'man'
                     
        elif cmd.startswith('SETSPEED'):
            cmdList = cmd.split(":")
            print("speed : "+cmdList[1])
            self.motionSpeed = float(cmdList[1])   
            self.speedChangeMode = True
            self.oldSpeed =  self.motionSpeed  
            print("set speed :"+str(self.motionSpeed))

        elif cmd.startswith('PAINTING_GUN'): 
            cmdList = cmd.split(":")           
            self.PAINTING_GUN(cmdList[1])
            
        elif cmd.startswith('MAVIZ'):
            cmdList = cmd.split(":")
            if cmdList[1] == "ON":
                self.robotOpMode = 'maviz'
                self.repotPublish("MAVIZ MODE")
            else :
                self.robotOpMode = 'man'
                self.repotPublish("MANUAL")
            
                        
        elif cmd == 'AUTO':
            self.robotOpMode = 'auto'
            self.isNewProduct1 = True
            self.isNewProduct2 = True
            self.isNewProduct3 = True
            self.repotPublish("AUTOMODE")
            self.camPublish("AUTOMODE") 
        elif cmd == 'MAN':
            self.robotOpMode = 'man'
            self.repotPublish("MANUAL")
            self.camPublish("MANUAL") 
            with self.lock:                        
                self.myFSM.idle()
        elif cmd.startswith('COND'): 
            cmdList = cmd.split(":")
            print("condition "+cmdList[1])
            self.cond = int(cmdList[1])
        elif cmd == 'STARTSERVER': 
            if self.isServer == False :
                self.startServer()  
        elif cmd == 'STIME':
            cmdList = cmd.split(":")
            stime = int(cmdList[1])

        elif cmd == 'PLC_PRODUCT':
            self.product_source_plc = True
            print(" receiveid PLC_PRODUCT ")
        elif cmd == 'DB_PRODUCT':             
            self.product_source_plc = False            
            print(" receiveid DB_PRODUCT ")
            
        elif cmd == "CANCEL":
            self.repotPublish("MANUAL CANCEL")
            for node in self.listTimerNode:                
                node.stop()
                self.listTimerNode.remove(node)
                del node            

        elif cmd == "SERVER_RESET":
            self.isServer = False                
            self.isClient =False 
            self.server_stop_threads = False   
            if self.client_socket is not None :
               self.client_socket.shutdown(1)
               self.client_socket.close()
               self.delClient()
            self.isServer = True         
            self.thread_server = threading.Thread(target=self.server)
            self.thread_server.daemon = True
            self.thread_server.start()

        elif cmd == 'RESET': 
            self.isSerialHigh = True
            self.new_Product_Count = 0  
            self.workRecodeNo = 0
            self.isNewProduct1 = True  #새품종 들어옴
            self.isNewProduct2 = True  #새품종 들어옴            
            self.isNewProduct3 = True  #새품종 들어옴                        
            self.speedChangeMode = False #품종변경시에 어차피 속도값도 같이 변경됨
            self.old_Product_Name1 = self.product_name1
            self.old_Product_Name2 = self.product_name2
            self.old_Product_Name3 = self.product_name3                        
            self.product1HType = self.getHangType(self.product_name1)
            self.repotPublish(" NEW PRODUCT 1" +self.product_name1 + " Hanger ="+str(self.product1HType))
            self.old_Product_Name = "OLD"  
            self.repotPublish("RESET data  : " +self._my_name)
            self.listTimerNode = []
          
        elif cmd == 'SPEED':
            self.SEND_SPEED()
        elif cmd == 'EXIT':
            self.SEND_SPEED()
        else : # 기타 특정동작 명령, MOTION DB에 저장되어 있는
            print("명령수신 " + cmd)
            for m_name in self.motionsDict:
                if cmd == m_name :
                    print("실행 " + m_name)
                    self.motionExcute(self.motionsDict[m_name])
                    
    def motionExcute(self, motion):
        # 현재 모션을 확인할 필요성이 있다.
        if motion is not None:
            self.data_Load_Joint_Angle_List(motion, self.motionSpeed,True)
            self.waitMotionSend(self.length)            
            self.writeLog("motionExcute motion Number = "+str(self.length) + " send last motion ")              
            for i in range(self.length):
                self.oneStepSend()
        
    def motionRecord(self, product, cond):      
        self.run_robot_with_combined_data(product,cond) 
        self.waitMotionSend(self.length)            
        self.writeLog("total motion Number = "+str(self.motionRowNumber) + " motionRecord ") 
        
    def setRealTimeMotion(self, product, cond):
        print("real time mode") 
        self.rtm.setRealTimeMotion(product,cond)

    # 새품종이 들어 오면 조회해서 품종별 모션을 세팅한다.
    def autoNew_RecordAction(self, product, cond):       
        # 실시간 모션품종인지 구분한다.
        if self.realTimeMode:
            # 품종별로 실시간 모션 품종을 세팅한다.
            self.setRealTimeMotion(product,cond)
        # 기본모션      
        self.run_robot_with_combined_data(product,cond)         
        self.waitMotionSend(self.length)            
        self.writeLog("total motion Number = "+str(self.motionRowNumber) + " send last motion ")  
        self.repotPublish(" auto mode record  start" ) 
        if self.robotID > 2 : #현대 로봇은 빠르다.
            time.sleep(0.6)
        else :
            time.sleep(1.2)  # 대기 위치로 가는 시간
        if not self.realTimeMode :                                 
            self.sendRecordList()

    def sendRecordList(self):
        self.record_cnt = self.send_Order_To_Robot()
        self.motionTime = round(self.record_cnt * 0.7)  + 5
        #self.repotPublish("레코드 갯수 = " + str(self.record_cnt)) 
        with self.lock:
            self.myFSM.motionRecording(self.record_cnt)
        
    def autoModeAction(self,deltaT):
        self.setDelayMotionTimer(deltaT) 
        
    def setDelayMotionTimer(self, dtime):
        nts = nodeTimer4Save()
        iName = 'n'+str(self.workRecodeNo)
        life = dtime
        nts.set(iName, life, self.speed)
        nts.start()
        self.listTimerNode.append(nts)
        #self.camPublish("detect:"+str(dtime))
        self.camPublish("READY:"+iName+":"+str(dtime))
        self.workRecodeNo = self.workRecodeNo +1
        
        # 현재 시간 (나노초 단위)
        current_time = datetime.now()
        f_time = current_time + timedelta(seconds=dtime)  
        millisc = f_time.microsecond//1000
        future_time_str = f_time.strftime("%H:%M:%S" )+f".{millisc:03d}"
        self.writeLog(iName + " Timer "+ str(dtime) + "s at:"+ str(self.speed) + " : wake up "+ future_time_str)

    #######################################################################
    # ROBOT 서버쓰레드  생성
    def server_socket_init(self):                
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.hostName = socket.gethostname()
        self.host = "192.168.0.11"  #  
        print(" server port : "+str(self.port) )      
        self.server_socket.bind((self.host, self.port))
        
        self.server_socket.listen(3)
        self.max_bytes = 2048  # 최대 수신 데이터         

    def startServer(self):
        self.isServer = True         
        self.thread_server = threading.Thread(target=self.server)
        self.thread_server.daemon = True
        self.thread_server.start()
                      
    # ROBOT 클라이언트 추가
    def server(self):        
        while self.isServer :            
            if self.isClient == False:                
                try:
                    self.accept_Client()
                    print(self._my_name + " Server accept_Client : ")
                    self.writeLog(self._my_name + " Server accept_Client : ")

                except Exception as e:
                    print(self._my_name + " Server has an error : "+ e)
                    self.isClient= False     
            else:
                time.sleep(1)
        self.writeLog("--------server END--------"+self._my_name)
                       
    def accept_Client(self):
        #print("accept_Client")
        try:            
            while self.isServer:
                client_socket, addr = self.server_socket.accept()                
                connName = client_socket.recv(1024).decode("utf-8")  
                
                self.client  = client_socket
                # 각 클라이언트의 디바이스 명으로 각각의 recv 스레드 생성
                self.isClient = True
                self.recv_thread = threading.Thread(target=self.recv, args=(client_socket, addr))
                self.recv_thread.daemon = True
                self.recv_thread.start()   

                if self.firstConnect == False :
                    msgTxt =  "Server accept " + addr[0]  + " "+ self._my_name 
                    self.repotPublish(msgTxt)                                  
                    self.firstConnect = True
                
        except Exception as e:
            message =  " accept_Client : "+ str(e)            
            self.isClient = False
            self.writeLog(message)
        self.writeLog("--------accept accept_Client! END--------")
    
    def checkLastCount(self,buffer):  
        with self.lock:
            rtime, rmsg = self.myFSM.finishAndTime(buffer)
        text= "Record:["+ buffer+"] : "+ rmsg + ": [" + str(rtime)+ "Sec]"
        self.record_mode = False
        with self.lock:      
            self.myFSM.idle()         
        self.repotPublish(text)   
        #print(self.myFSM.myState())

    def checkReceiveCode(self,buffer): 
        text = "recv :: Motion: [" + str(self.myFSM.count) + "] "
        if self.myFSM.am_I_running():
            if int(buffer) == self.myFSM.motionCount :
                text = text + " 수행시간 = " + str(self.myFSM.getAge())
            else : 
                text = text + " : "+buffer + " : " + str(self.myFSM.getAge())
        else :
            text = text + " :"+buffer + ": 수행시간 =" + str(self.myFSM.getAge())
        self.last_age = self.myFSM.getAge()
                
        with self.lock:      
            self.myFSM.idle()        
        self.repotPublish(text)  

    def recv(self, client, addr):        
        while self.isClient :
            try:                
                recv_data = client.recv(self.max_bytes)                
                buffer = recv_data.decode()                                                        
                if (len(buffer) == 0):
                    pass
                else:           
                    ### ROBOT # ================================================================================================== #
                    if self.robotType == 'kawasaki':                                                                                    
                        if (buffer == '1'):
                            pass
                            #print("first pass !!\n")
                        elif (buffer[0] == "R"):                                       
                            self.repotPublish("Green_R")   
                            print(buffer) 
                            #with self.lock:
                            #    self.myFSM.idle()                         
                                                   
                        elif (buffer[0]  == "Y"):   
                            print("Yellow")                                                                             
                            with self.lock:
                                if not self.myFSM.am_I_Error() :                                    
                                    self.myFSM.error()    
                            self.HOME()
                            self.robotOpMode = 'man'
                            self.repotPublish("Yellow : ERROR ")  
                                                                                                                                         
                        elif (buffer[0]  == "G"):
                            self.repotPublish("Green")
                            #with self.lock:
                            #    self.myFSM.idle()  
                        elif (buffer[0]  == "L"):
                            bufList = buffer.split(':')
                            self.checkLastCount(bufList[1])
                        elif (buffer[0] == "O"):
                            self.oneshotRelay = True
                            self.repotPublish("received Pose : O :" + str(self.oneshotRelay)) 
                        elif (buffer[0]  == "E"):   
                            print("Error")                                                                             
                            with self.lock:
                                if not self.myFSM.am_I_Error() :                                    
                                    self.myFSM.error()    
                            self.HOME()
                            self.robotOpMode = 'man'
                            self.repotPublish("E : ERROR ") 
                        else :
                            self.checkReceiveCode(buffer)
                                
                    ### 현대 ROBOT # ================================================================================================== #
                    elif self.robotType == 'hyundai':  # 단위모션 전체 모션 측정      
                        #print(buffer)                                    
                        if buffer.startswith('ROBOT'):
                            #self.repotPublish("ROBOT ")  
                            pass
                        elif (buffer[0] == "R"):                            
                            self.repotPublish("Yellow* ")   
                        elif (buffer[0] == "A"):
                            self.repotPublish("수신: HOME 포드 ")  
                        elif (buffer[0] == "Y"):
                            self.repotPublish("Yellow")
                        elif (buffer[0] == "G"):
                            self.repotPublish("Green") 
                        elif (buffer[0] == "E"):
                            self.repotPublish("Error " +buffer.replace('\00', '') + "  SEND HOME  MODE")
                            self.HOME()                            
                            self.isNewProduct2 = True
                            self.isNewProduct3 = True
                            self.repotPublish("AUTOMODE")
                            #self.robotOpMode = 'man'
                            #with self.lock: 
                            #    self.myFSM.error()
                        elif (buffer[0] == "L"):                     
                            rc = self.readCount(buffer)
                            if rc > 0 :
                                self.checkLastCount(str(rc))                                                                                           
                            else :
                                self.repotPublish("robot running.. ") 
                                #with self.lock:      
                                #    self.myFSM.idle()  # 현대로봇은 실행 결과를 받지 않는다.
                        else :
                            self.checkReceiveCode(buffer.replace('\00', '')) 
                             
                    else:
                        buffer = recv_data.decode()
                        self.writeLog("Unknown Device Name Read : {}".format(buffer))
                        #print("Unknown Device Name Disconnected by - ", addr[0], ':', addr[1])
                        client.close()
                        break

            except Exception as e:
                print("Error occurred during reception : {}".format(e))
                self.writeLog("Error occurred during reception : {}".format(e))
                client.close() 
                self.delClient()
                self.repotPublish("Error occurred during Close robot client") 
                break
        self.repotPublish("Close robot client") 

    def readCount(self, buf):
        list = buf.split(' ')
        if len(list) > 0 :
            count =  int(list[1].replace('\x00',''))
        return count
        
    def delClient(self):
        self.lock.acquire()               
        del self.client
        self.client = None
        self.lock.release()
        self.isClient = False

    def send_Order_To_Robot(self):
        self.writeLog(" send_Order_To_Robot :"+ str(self.combined_Joint_Angle_Data)) 
        self.sended_Data_Number = 0
        if self.robotID == 1 or self.robotID == 2:  # 가와사키
            self.send_To_kawasaki_Robot("D")
            time.sleep(0.02)
        else :
            self.send_To_hyundai_Robot("DF")
            time.sleep(0.02)        
        while self.sended_Data_Number < (self.motionRowNumber ):            
            if self.robotID == 1 or self.robotID == 2:  # 가와사키
                self.JMOVE(self.combined_Joint_Angle_Data[self.sended_Data_Number])
                time.sleep(0.025) 
            else :  
                self.MOVE(self.combined_Joint_Angle_Data[self.sended_Data_Number])
                time.sleep(0.03) 
            self.sended_Data_Number += 1   
        self.repotPublish("레코드 보내기 완료:D")                     
        return self.sended_Data_Number

    def run_robot_with_combined_data(self, partId, cond):  # wait pose
        #self.cond = 0
        self.data_Reset()        
        if partId == "A011B0084_B":
            loaded_Motion_Data0 = eval(self.rcm_sql.load_motion_data('A011B0084', cond))[1]  # 2로변경
            self.data_Load_Joint_Angle_List(loaded_Motion_Data0, self.motionSpeed, False)
            
            loaded_Motion_Data1 = eval(self.rcm_sql.load_motion_data('A011B0084_B', cond))[1]  # 2로변경            
            self.data_Load_Joint_Angle_List(loaded_Motion_Data1, self.motionSpeed, False) 
            self.combined_Joint_Angle_Data = self.oddEven_data[0]
        else :
            loaded_Motion_Data = eval(self.rcm_sql.load_motion_data(partId, cond))[1]  # 2로변경
            if loaded_Motion_Data is not None:
                self.data_Load_Joint_Angle_List(loaded_Motion_Data, self.motionSpeed, True)
            else:                  
                loaded_Motion_Data = eval(self.rcm_sql.load_motion_data("DEFAULT", self.cond))[1]  # 2로변경
                self.data_Load_Joint_Angle_List(loaded_Motion_Data, self.motionSpeed, True)
                    
    def data_Reset(self):
        self.combined_Joint_Angle_Data = []
        self.oddEven_data = []

    # 전 클라이언트에게 데이터 순차 전송
    def send_To_All(self, data): 
        try:
            if self.client is not None:
                self.client.sendall(bytes(data, encoding='utf8'))
            else :
                self.writeLog("Client error : no client")
                self.isClient = False
        except:
            self.delClient()
            self.writeLog("Client exception : no client")
            

    def data_Load_Joint_Angle_List(self, loaded_Motion_Data, received_Speed, mode=True):
        pose_list = []
        speed_list = []
        gripper_list = []
        angle_list = []

        for joint_Angle in loaded_Motion_Data:
            pose_list.append(joint_Angle[3:9])
            speed = round(joint_Angle[9] )
            speed_list.append(speed)
            gripper_list.append(str(joint_Angle[13]))

        way_To_Robot_Move = loaded_Motion_Data[0][1]
        control_type = loaded_Motion_Data[0][2]
        #print("pose list = ",pose_list)
        angle_list = rd.angle_data_protocol(pose_list, control_type)
        gripper = gripper_list
        speed = speed_list
        self.motionRowNumber = len(angle_list)
        
        if mode:        
            # 모션 프로토콜 조립    
            if self.robotType == "kawasaki":
                self.combined_Joint_Angle_Data = self.combine_angle_data_kawasaki(way_To_Robot_Move, control_type, angle_list, gripper, speed,
                                                self.motionRowNumber)
            else:            
                self.combined_Joint_Angle_Data = self.combine_angle_data_hyundai(way_To_Robot_Move, control_type, angle_list, gripper, speed,                                                                                 
                                                self.motionRowNumber)
            self.motion_length = len(self.combined_Joint_Angle_Data)
        else :
            if self.robotType == "kawasaki":
                self.oddEven_data.append(self.combine_angle_data_kawasaki(way_To_Robot_Move, control_type, angle_list, gripper, speed,
                                                self.motionRowNumber))
            else:            
                self.oddEven_data.append(self.combine_angle_data_hyundai(way_To_Robot_Move, control_type, angle_list, gripper, speed,
                                                self.motionRowNumber))
            self.motion_length = len(loaded_Motion_Data)
        self.length = self.motion_length
        self.oneStepCount = 0

    def mavizMotionSend(self,  data):
        list_data = eval(data)
        #print("마비즈 : ",list_data)
        angle_list = rd.angle_data_protocol(list_data, 1)             
        if self.robotType == "kawasaki":
            mavizMotion = self.combine_angle_data_kawasaki(0, 1, angle_list, ['0'], [400],1)
        else:            
            mavizMotion = self.combine_angle_data_hyundai(0, 1, angle_list, ['0'], [400],1)
        #mavizMotion = list(mavizMotion)
        strData = mavizMotion[0]
        print(strData)
        strTemp = strData.replace('R','O')
        print("데이터 "+strTemp)
        if self.robotType == "kawasaki":
            self.JMOVE(strTemp) #가와사키 대기모션 수행
        else :
            self.MOVE(strTemp) # 현대로봇 대기모션 수행

    def oneStepSend(self) :
        self.repotPublish(" step = " +str(self.oneStepCount) + " length="+str(self.length))
        if self.length == 0:
            return
        if self.motion_length == self.oneStepCount+1:
            self.oneStepCount = 0
            self.myFSM.idle()
            return
                            
        one_shot_motion = list(self.combined_Joint_Angle_Data[self.oneStepCount])
        if self.oneStepCount < self.length:
            self.oneStepCount += 1
        #else :
        #    self.oneStepCount = 0
        #    self.myFSM.idle()
        #print(''.join(one_shot_motion))    
        one_shot_motion[0] = 'O'
        if self.robotType == "kawasaki":
            self.JMOVE(''.join(one_shot_motion)) #가와사키 대기모션 수행
        else :
            self.MOVE(''.join(one_shot_motion)) # 현대로봇 대기모션 수행
        self.oneshotRelay = False

    def waitMotionSend(self, length) :
        one_shot_motion = list(self.combined_Joint_Angle_Data[length - 1])
        one_shot_motion[0] = 'O'
        if self.robotType == "kawasaki":
            self.JMOVE(''.join(one_shot_motion)) #가와사키 대기모션 수행
        else :
            self.MOVE(''.join(one_shot_motion)) # 현대로봇 대기모션 수행

    def calculate_robot_speed(self,robot_Speed):
        if self.robotOpMode == 'auto' :
            robot_Speed = round(((self.speed)/self.stdSpeed)*robot_Speed )
        print(str(robot_Speed))
        speed = str(robot_Speed)
        if (robot_Speed < 10):
            speed = "000" + str(robot_Speed)
        elif (robot_Speed < 100):
            speed = "00" + str(robot_Speed)
        elif (robot_Speed < 1000):
            speed = "0" + str(robot_Speed)
        else:
            speed = str(robot_Speed)
        return speed

    def combine_angle_data_kawasaki(self, moving_cmd, control_type, data_list, gripper, speed, length):
        combined_Joint_Angle_Data = []
        number = 0
        #length = len(angle_data)
        for data in data_list:
            pose_data = "R"
            if (moving_cmd):
                if (number == 0 or number == length - 1):
                    pose_data += 'J'
                else:
                    pose_data += 'L'
            else:
                pose_data += 'J'

            if (control_type):
                pose_data += 'I'
            else:
                pose_data += 'F'

            pose_data += ''.join(data)
            
            converted_Robot_Speed = self.calculate_robot_speed(speed[number])
            pose_data += (gripper[number] + converted_Robot_Speed) # str(gripper[number])
            combined_Joint_Angle_Data.append(pose_data)
            number += 1
        return combined_Joint_Angle_Data

    def combine_angle_data_hyundai(self,moving_cmd, control_type, data_list, gripper, speed, length):
        combined_Joint_Angle_Data = []
        number = 0
        for data in data_list:
            pose_data = "R"
            if (moving_cmd):
                if (number == 0 or number == length - 1):
                    pose_data += 'P'
                else:
                    pose_data += 'L'
            else:
                pose_data += 'P'

            if (control_type):
                pose_data += 'I'
            else:
                pose_data += 'F'

            pose_data += ''.join(data)
            converted_Robot_Speed = self.calculate_robot_speed(speed[number])

            if (number == length - 1):
                motion_status = "E" # 58개
            else:
                motion_status = "P"

            pose_data += (gripper[number] + converted_Robot_Speed + motion_status + "F") # 58개
            combined_Joint_Angle_Data.append(pose_data)            
            number += 1
        return combined_Joint_Angle_Data        
              

    # 로봇에게만 데이터 전송
    def send_To_kawasaki_Robot(self, datas):
        try:
            if self.client is not None:            
                self.client.sendall(bytes(datas, encoding='utf8'))
                self.sock_send_time = time.time()
            else:
                self.writeLog("Not Connect kawasaki ROBOT")
        except:
            self.delClient()
            self.writeLog("Client error : Exception")            

    def send_To_hyundai_Robot(self, datas):
        try:
            if self.client is not None:            
                self.client.sendall(bytes(datas, encoding='utf8'))
                self.sock_send_time = time.time()
            else:        
                self.writeLog("Not Connect hyundai ROBOT")
        except:
            self.delClient()
            self.writeLog("Client error : Exception")            

    ### Kawasaki command # =============================================================================================== #
    def STANDBY(self):
        if self.robotType == 'kawasaki':
            self.send_To_kawasaki_Robot('0')
        else:
            self.send_To_hyundai_Robot('WF')

    def JMOVE(self, angle_Data):
        self.send_To_kawasaki_Robot(angle_Data)
        #self.writeLog(str(self.sended_Data_Number) +" angle :"+ angle_Data)

    def MOVE(self, angle_Data):
        self.send_To_hyundai_Robot(angle_Data)
        self.writeLog(str(self.sended_Data_Number) +" angle :"+ angle_Data)

    def EXECUTE(self, parm):
        if not self.realTimeMode :
            if self.robotType == 'kawasaki':            
                self.send_To_kawasaki_Robot('E')
                self.writeLog("Data sended : E call by "+ parm)
            else:            
                self.ser.write(self.rno.encode())
                self.writeLog("Data  sended :"+ self.rno + " : "+ parm)
                self.isSerialHigh = True
        else : # 실시간제어 모드 SEND first motion
            #if self.robotType == 'kawasaki':            
            self.oneStepCount = 0
            self.oneStepSend()
            self.writeLog("Data sended OnePose start!")
            # else: # 현대로봇은 제외한다. 그냥 그대로           
            #    self.ser.write(self.rno.encode())
            #    self.writeLog("Data  sended :"+ self.rno)
            #    self.isSerialHigh = True            


    def SEND_SPEED(self):
        if self.robotType == 'kawasaki':            
            self.send_To_kawasaki_Robot('S')
        else:
            self.send_To_hyundai_Robot('SF')

    def EMERGENCY(self):
        if self.robotType == 'kawasaki':            
            self.send_To_kawasaki_Robot('B')
        else:
            self.send_To_hyundai_Robot('BF')

    def HOME(self):
        self.new_Product_Count = 0 # 정지 모드로 가면 카운트를 무조건 : 0으로 
        if self.robotType == 'kawasaki':
            self.send_To_kawasaki_Robot('H')
        else:
            self.send_To_hyundai_Robot('HF')

    def CAM_MODE(self):
        if self.robotType == 'kawasaki':
            self.send_To_kawasaki_Robot('C')
        else:
            self.send_To_hyundai_Robot('CF')

    def PAINTING_GUN(self, mode):
        if self.robotType == 'kawasaki':
            if mode == '1':
                self.send_To_kawasaki_Robot('1')
            else:
                self.send_To_kawasaki_Robot('2')
        else:
            if mode == '1':
                self.send_To_hyundai_Robot('1F')
            else:
                self.send_To_hyundai_Robot('2F')

    def spin(self):
        try:
            rclpy.spin(self.node)
        except KeyboardInterrupt:
            pass
        self.node.destroy_node()

    def handle_new_product(self, product_name):
        """신규 제품 처리를 위한 함수"""
        print(" handle_new_product ",product_name)
        self.new_Product_Count = 0  # 신품종
        print(f"{product_name} : {self.cond} : {self.speed}")

        if not self.load_delta_time(self.cond, product_name):
            self.repotPublish("ERROR No exist deley time delta T!")
            return False
        self.duration_sec = self.calculate_duration(self.delta_t,self.stdSpeed, self.speed)
        print("du ",self.duration_sec)
            
        self.setDelayMotionTimer(self.duration_sec)
        self.autoNew_RecordAction(product_name, self.cond)
        
        rmsg = f"품종변경: {product_name} : {self.new_Product_Count} [{self.duration_sec}sec]"
        self.speedChangeMode = False
        self.repotPublish(rmsg)
        return True

    def check_and_set_duration(self, condition, product_name):
        """속도 체크 및 duration 설정을 처리하는 함수"""
        self.duration_sec = self.calculate_duration(self.delta_t,self.stdSpeed,self.speed)
        if self.duration_sec > 0:
            self.setDelayMotionTimer(self.duration_sec)
            self.writeLog(f"{self.duration_sec} : next")
            return True
        else:
            self.writeLog(f"{self.duration_sec} ERROR")
            return False

    def process_product_cycle(self, is_new_product, product_name, product_h_type):
        """제품 사이클 처리를 위한 함수"""
        print(" ["+ product_name + "]",product_h_type)
        if not self.checkMinTime():
            self.repotPublish("최소 고리시간 OVER : skip")
            return False
            
        if is_new_product:
            if self.handle_new_product(product_name):
                return True
            else:
                self.repotPublish("ERROR : handle_new_product failed")
                return False
        else:
            if product_h_type == 2:
                print(f" 2행거타입 count = {self.new_Product_Count}")
                if (self.new_Product_Count % 2) == 0:
                    self.check_and_set_duration(self.cond, product_name)
            else:
                self.check_and_set_duration(self.cond, product_name)
            return True


def main():

    parser = argparse.ArgumentParser(description='robot manager')    
    #command_line_args = rclpy.utilities.remove_ros_args(args=sys.argv)[1:]
    parser.add_argument('--name', required=True, help='로봇이름')
    #parser.parse_args(command_line_args)
    args=sys.argv[1:]

    #args = parser.parse_args()
    robotName = args[0]
    rclpy.init()    
    rm = robotManager(robotName)
    rm.createFolder()
    rm.loadBasicMotions()
    rm.spin()
    rclpy.shutdown()
    print("robot end" + robotName)

