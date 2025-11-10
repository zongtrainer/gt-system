#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import rclpy
import py_trees.console as console
import std_msgs.msg as std_msgs
import sensor_msgs.msg as sensor_msgs
import sys
import os
import threading
import uuid
import time
import datetime
from socket import *
from gt import utilities
from gt.RCM.plc_client import PlcClient
from gt.RCM import JsonLoader
from gt.RCM.rcm_sql_booth import RcmSqlBooth
from gt.RCM.rcm_sql_loading_booth import RcmSqlLoading
from gt.RCM.rcm_data import RcmData as rd
from gt.RCM.rcm_flag import RCM_Flag as rf
import numpy as np
import serial

##############################################################################;;
import csv
from gt.mod.gui.sql_controller import MysqlController

prev_conveyor_speed = ""
conveyor_speed = ""
sensor_speed_mm = ""
sensor_speed_ms = ""
sensor_01 = ""
sensor_02 = ""
sensor_03 = ""
sensor_04 = ""
data_in_check = False
data = []
isDB_Conn = False
speed_mode = False

##############################################################################
# Class
##############################################################################
class hook(object):
    product = ''
    workRecord = 0
    
    def __init__(self, idx):
        self.id  = idx
        self.first = True
        self.second = False
        self.third = False
    
    def setDestination(self, name, second, third):
        self.product = name
        self.second = second
        self.third = third

    def isLife(self):
        if self.workRecord > 1 :
            return False
        else :
            return True

    def getInfo(self):
        info = self.product + " : "+ str(self.id)
        return info
    

class plc_node(object):
    thread_rcm = None
    _my_name = 'PLC'
    speed_mode = False
    speed = 7.0
    old_speed  = 7.0
    velocity = 0
    speedAVG = 7.0
    speedList = []
    sensor1 = 0
    sensor2 = 0
    sensor3 = 0
    sensor4 = 0
   
    old_sensor1 = 0
    old_sensor2 = 0
    old_sensor3 = 0
    old_sensor4 = 0
    partID1 = 0
    partID2 = 0
    partID3 = 0
    product_name1 = "None"
    product_name2 = "None"
    product_name3 = "None"
    kaNo = 0
    old_kaNo = 0
    wwNo = 0
    old_wwNo = 0
    tsNo = 0
    old_tsNo = 0
    unknown = 0
    unknown_old = 0
    tick_count = 0


    booth_ka_state = True
    booth_ww_state = False
    booth_ts_state = False
    hookList = []
    hook_count = 0
    logFileName  =''
    Q = 1e-5  # 프로세스 노이즈 공분산
    R = 0.1**2  # 측정 노이즈 공분산
    x_est_prev = 0.0
    P_est_prev = 1.0
    speed_data = []
    window_size = 30

    def __init__(self):
        self.PLC_address1 = "D0011"
        self.PLC_address2 = "D1011"
        self.PLC_address3 = "D2011"
        self.received_plc = bytearray()
        self.read_InVokeID = "0001"
        self.read_data1 = bytearray()
        self.read_data2 = bytearray()
        self.read_data3 = bytearray()
        self.wData = ""
        self.gbuf = ""
        self.wTmpStr = ""
        self.write_data = bytearray()
        self.word_write_data = []
        self.plc_data_list = []
        self.product_code = ""
        self.sensorNo = -1        
        self.rcm_sql_booth = RcmSqlBooth(1)
        self.old_p_name1 = "N"
        self.old_p_name2 = "None"
        self.old_p_name3 = "None"
        self.reportTxt = ""
        self._filePointer = None
        not_latched = False  # latched = True

        self.clientConn1 = False 
        self.clientClosed1 = False
        self.clientConn2 = False 
        self.clientClosed2 = False
        self.clientConn3 = False 
        self.clientClosed3 = False
      
        self.lastSensorNo = -1
        
        self.first_old_time = time.time()
        self.second_old_time = time.time()
        self.third_old_time = time.time()
        self.forth_old_time = time.time()

        self.togggle = True
        self.hsignal = 0
        self.oldHsignal = 0
        self.createFolder()
        self.node = rclpy.create_node(
            node_name=self._my_name,
            parameter_overrides=[
                rclpy.parameter.Parameter('conveyor_speed', rclpy.parameter.Parameter.Type.DOUBLE, 7.0),
                rclpy.parameter.Parameter('product_name', rclpy.parameter.Parameter.Type.STRING,"None" ),
                rclpy.parameter.Parameter('sensor_first', rclpy.parameter.Parameter.Type.INTEGER, 0 ),
                rclpy.parameter.Parameter('motion_condition', rclpy.parameter.Parameter.Type.INTEGER, 2),
            ],
            automatically_declare_parameters_from_overrides=True
        )
        self.publishers = utilities.Publishers(
            self.node,
            [
                ('speed', "~/speed", std_msgs.Float32, not_latched),
                ('sensor1', "~/sensor1", std_msgs.Int16, not_latched),
                ('sensor2', "~/sensor2", std_msgs.Int16, not_latched),
                ('sensor3', "~/sensor3", std_msgs.Int16, not_latched),
                ('sensor4', "~/sensor4", std_msgs.Int16, not_latched),  
                ('sensorH', "~/sensorH", std_msgs.Int16, not_latched),                                
                ('report', "~/report", std_msgs.String, not_latched)
            ]
        )
        self.timer = self.node.create_timer(
            timer_period_sec=0.1,
            callback=self.update_and_publish
        )        
        self.initialize_speed_logging()
        self.run_plc_Thread1()
        self.run_plc_Thread2()
        self.run_plc_Thread3()


    def createFolder(self):
        to_date = datetime.datetime.now().strftime("%Y%m%d")   
        new_dir = '/home/mgt/worklog/'+to_date+ '/'
        if not os.path.exists(new_dir):
            os.mkdir(new_dir)
        
        self.f_path = new_dir
        now = time.localtime()
        str_time = '%02d%02d%02d' % (now.tm_hour, now.tm_min, now.tm_sec)
        self.logFileName = self.f_path+'/PLC_NODE_'+ str_time + '.log'
        with open(self.logFileName,'w') as file:
            file.write('start PLC node log mgt\n')

    def repotPublish(self, msgdata):
        self.reportTxt = msgdata
        message = std_msgs.String(data=msgdata)
        self.writeLog(" report " +msgdata)
        self.publishers.report.publish(message)

    def update_and_publish(self):          
        self.log_speed_data()
            
        # 기존 발행 코드
        self.publishers.speed.publish(std_msgs.Float32(data=self.speedAVG))
  
        if self.togggle:
            self.publishers.sensorH.publish(std_msgs.Int16(data=self.hsignal)) 
            self.togggle = False
        else:
            self.togggle = True  


    
    def mov_average(self, data, window_size):
        cumsum = np.cumsum(np.insert(data, 0, 0)) 
        return (cumsum[window_size:] - cumsum[:-window_size]) / float(window_size)

    def speed_filter(self, speed, max_length):
        diff = abs(speed - self.old_speed)               
        f_sp = speed
        self.speed_data.append(speed)
        length = len(self.speed_data)
        # 데이터 길이 제한
        if length > max_length:            
            self.speed_data = self.speed_data[-max_length:]
        length = len(self.speed_data)
        #filtering speed calculation
        f_sp = speed
        if length == max_length:           
            f_sp = self.mov_average(self.speed_data, max_length)[-1]
        
        if self.tick_count < max_length and length > 100 :
            f_sp = self.mov_average(self.speed_data, 100)[-1]
            
        if diff > 0.61:
            f_sp = speed  
            self.speed_data = []
            self.tick_count = 0
        self.tick_count += 1
            
        #print("diff = ", diff, "speed = ", speed, "f_sp = ", f_sp)
        self.old_speed = speed 
            
        return round(f_sp,2)

    def initialize_speed_logging(self):
        """속도 변화 감지 및 로깅 시스템 초기화"""
        # 로그 디렉토리 설정
        self.speed_log_dir = '/home/mgt/worklog/speed_logs/'
        if not os.path.exists(self.speed_log_dir):
            os.makedirs(self.speed_log_dir)
        
        # 오늘 날짜의 로그 파일명 설정
        today = datetime.datetime.now().strftime("%Y%m%d")
        self.speed_log_file = os.path.join(self.speed_log_dir, f'speed_log_{today}.csv')
        
        # 속도 변화 감지용 변수
        self.last_logged_speed = None
        self.last_logged_filtered_speed = None
        self.min_speed_change = 0.05  # 최소 로깅할 속도 변화량
        
        # 마지막 로깅 시간
        self.last_log_time = time.time()
        self.force_log_interval = 300  # 5분마다 강제 로깅
        
        # 오늘 로그 파일 헤더 설정
        if not os.path.exists(self.speed_log_file):
            with open(self.speed_log_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['timestamp', 'raw_speed', 'filtered_speed', 'hour', 'minute', 'duration_sec'])
        
        self.writeLog("Speed change logging system initialized")

   
            
    def log_speed_data(self):
        """속도 변화가 감지될 때만 로깅"""
        current_time = time.time()
        now = datetime.datetime.now()
        
        # 속도 변화 감지 또는 강제 로깅 시간 도달
        speed_changed = False
        if self.last_logged_speed is None:
            # 첫 로깅
            speed_changed = True
        else:
            # 유의미한 속도 변화 감지
            raw_change = abs(self.speed - self.last_logged_speed)
            filtered_change = abs(self.speedAVG - self.last_logged_filtered_speed)
            
            if raw_change > 0.001:
                speed_changed = True
        
        # 5분마다 강제 로깅
        force_log = (current_time - self.last_log_time) >= self.force_log_interval
        
        # 속도 변화 감지되었거나 강제 로깅 시간이 되었을 때 로깅
        if speed_changed or force_log:
            timestamp = now.strftime("%Y-%m-%d %H:%M:%S")
            hour = now.hour
            minute = now.minute
            
            # 마지막 로깅 이후 경과 시간 (초)
            duration = 0
            if self.last_log_time is not None:
                duration = round(current_time - self.last_log_time, 2)
            
            # CSV 파일에 데이터 추가
            with open(self.speed_log_file, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([timestamp, self.speed, self.speedAVG, hour, minute, duration])
            
            # 디버그 로그
            if speed_changed and self.last_logged_speed is not None:
                self.writeLog(f"Speed changed: {self.last_logged_speed}->{self.speed} " 
                            f"(filtered: {self.last_logged_filtered_speed}->{self.speedAVG}, "
                            f"duration: {duration}s)")
            elif force_log:
                self.writeLog(f"Forced speed log: {self.speed} (filtered: {self.speedAVG})")
            
            # 상태 업데이트
            self.last_logged_speed = self.speed
            self.last_logged_filtered_speed = self.speedAVG
            self.last_log_time = current_time

    def writeLog(self, txt):
        with open(self.logFileName,'a') as file:
            now = datetime.datetime.now()                        
            file.write(now.strftime("%H:%M:%S.%f")+' '+txt+'\n') 

    def spin(self):
        try:
            rclpy.spin(self.node)
        except KeyboardInterrupt:
            pass
        self.node.destroy_node()

    def checkOnOFF(self,index, src ):
        #print(index)
        if src == 1 :         
            self.lastSensorNo  = index
        else :
            return -1
        


    def run_plc_Thread1(self):
        self.repotPublish("run_plc_Thread first")
        thread_rcm1 = threading.Thread(target=self.run_RCM1)
        thread_rcm1.daemon = True
        thread_rcm1.start()

    def run_RCM1(self):
        self.repotPublish(self._my_name + " plcNode start 1" )
        while self.clientClosed1 == False:
            try:
                if (self.clientConn1 == False):
                    self.client_socket1 = socket(AF_INET, SOCK_STREAM)
                    self.client_socket1.connect(("192.168.0.2", 2004))  # 포트 2004 고정                        
                    self.clientConn1 = True
                    ##########최초 PLC에 읽기 요청###############################################################################
                    self.plc_read_command1(self.read_InVokeID, self.PLC_address1, 10) #어드레스 0000부터 100워드 읽기                    
                    self.client_socket1.sendall(self.read_data1)
                    time.sleep(0.02)
                    self.recv1()
                time.sleep(0.03)
            except:
                print(" client Disconnected from PLC : run_RCM1")
                self.clientConn1 = False
                #self.clientClosed1 = True
        self.repotPublish(self._my_name + " plcNode END 1 : exit!!!" )
        
            
    def recv1(self):                
        while (self.clientClosed1 == False):
            try:
                if (self.clientConn1 == True):
                    plc_data_list1 = []
                    received_plc = self.client_socket1.recv(1024)
                    #   INVOKE ID  / 상태 / 에러코드 확인
                    if (len(received_plc) < 30):  # 디버깅 필요
                        wStatus = self.byte_to_hex_str(self.read_data[27]) + self.byte_to_hex_str(self.read_data[26])
                        wErrorCode = self.byte_to_hex_str(self.read_data[29]) + self.byte_to_hex_str(self.read_data[28])
                        print("received byte has an Error : ", len(received_plc) + "bytes")
                        if (wStatus != "0000"):
                            print("Data amount Error:", wStatus)  # 변수 연속 읽기
                            self.read_data = bytearray()
                            received_plc = None
                            self.clientConn == False
                        if (wErrorCode != "0007"):
                            print("Address Error:", wErrorCode)  # %DB0000
                            self.read_data = bytearray()
                            received_plc = None
                            self.clientConn == False
                    else:
                        recvSize = len(received_plc)
                        for i in range(32,recvSize,2):
                            wHighIndex = i + 1
                            wLowIndex = i + 0                            
                            self.wTmpStr = self.wTmpStr + self.byte_to_hex_str(
                                received_plc[wHighIndex]) + self.byte_to_hex_str(received_plc[wLowIndex])
                                                   
                        for i in range(0, len(self.wTmpStr), 4):
                            plc_data_list1.append(self.wTmpStr[i:i + 4]) 
                        self.wTmpStr = ""
                        self.gbuf = ""
                        #print(" data size = "+ str(len(self.plc_data_list)))
                        if received_plc is not None:                              
                            self.recv_From_PLC1(plc_data_list1) 
                            #time.sleep(0.01) 
                        else:
                            print("---self.received_plc is  None ")
                    #다음번 읽기 요청
                    self.plc_read_command1(self.read_InVokeID, self.PLC_address1, 10)
                    self.client_socket1.sendall(self.read_data1)
                time.sleep(0.01)
                
            except:
                time.sleep(0.01)                   
                self.clientConn1 = False
                break

            

    def run_plc_Thread2(self):
        self.repotPublish("run_plc_Thread second ")
        #self.publishers.report.publish(std_msgs.String(data="PLC2 Open :: "+ self._my_name))
        thread_rcm2 = threading.Thread(target=self.run_RCM2)
        thread_rcm2.daemon = True
        thread_rcm2.start()

    def run_RCM2(self):
        self.repotPublish(self._my_name + " plcNode start 2" )
        while self.clientClosed2 == False:
            try:
                if (self.clientConn2 == False):
                    self.client_socket2 = socket(AF_INET, SOCK_STREAM)
                    self.client_socket2.connect(("192.168.0.2", 2004))  # 포트 2004 고정                        
                    self.clientConn2 = True
                    self.clientClosed2 = False
                    self.plc_read_command2(self.read_InVokeID, self.PLC_address2, 10) #어드레스 0000부터 100워드 읽기                    
                    self.client_socket2.sendall(self.read_data2)
                    time.sleep(0.02)
                    self.recv2()
                time.sleep(0.03)
            except:
                self.clientConn2 = False
                print("connection fail run RCM2")
        self.repotPublish(self._my_name + " plcNode END 2 : exit!!!" )
            
    def recv2(self):        
        while (self.clientClosed2 == False):
            try:
                if (self.clientConn2 == True):
                    plc_data_list2 = []
                    received_plc = self.client_socket2.recv(1024)
                    #   INVOKE ID  / 상태 / 에러코드 확인
                    if (len(received_plc) < 30):  # 디버깅 필요
                        wStatus = self.byte_to_hex_str(self.read_data2[27]) + self.byte_to_hex_str(self.read_data2[26])
                        wErrorCode = self.byte_to_hex_str(self.read_data2[29]) + self.byte_to_hex_str(self.read_data2[28])
                        print("received byte has an Error : ", len(received_plc) + "bytes")
                        if (wStatus != "0000"):
                            print("Data amount Error:", wStatus)  # 변수 연속 읽기
                            self.read_data2 = bytearray()
                            received_plc = None
                            self.clientConn2 == False
                        if (wErrorCode != "0007"):
                            print("Address Error:", wErrorCode)  # %DB0000
                            self.read_data2 = bytearray()
                            received_plc = None
                            self.clientConn2 == False
                    else:
                        recvSize = len(received_plc)
                        for i in range(32,recvSize,2):
                            wHighIndex = i + 1
                            wLowIndex = i + 0                            
                            self.wTmpStr = self.wTmpStr + self.byte_to_hex_str(
                                received_plc[wHighIndex]) + self.byte_to_hex_str(received_plc[wLowIndex])
                                                   
                        for i in range(0, len(self.wTmpStr), 4):
                            plc_data_list2.append(self.wTmpStr[i:i + 4]) 
                        self.wTmpStr = ""
                        self.gbuf = ""
                        if received_plc is not None:                              
                            self.recv_From_PLC2(plc_data_list2)  
                            #time.sleep(0.01)
                        else:
                            print("---self.received_plc is  None ")
                    #다음번 읽기 요청
                    self.plc_read_command2(self.read_InVokeID, self.PLC_address2, 10)
                    self.client_socket2.sendall(self.read_data2)
                time.sleep(0.01)
            
            except:                
                time.sleep(0.01)
                self.clientConn2 = False
                break

    def run_plc_Thread3(self):
        self.repotPublish("run_plc_Thread Third ")
        #self.publishers.report.publish(std_msgs.String(data="PLC3 Open :: "+ self._my_name))
        thread_rcm = threading.Thread(target=self.run_RCM3)
        thread_rcm.daemon = True
        thread_rcm.start()

    def run_RCM3(self):
        self.repotPublish(self._my_name + " plcNode start 3" )
        while self.clientClosed3 == False:
            try:
                if (self.clientConn3 == False):
                    self.client_socket3 = socket(AF_INET, SOCK_STREAM)
                    self.client_socket3.connect(("192.168.0.2", 2004))  # 포트 2004 고정                        
                    self.clientConn3 = True
                    self.clientClosed3 = False
                    self.plc_read_command3(self.read_InVokeID, self.PLC_address3, 10) #어드레스 0000부터 100워드 읽기                    
                    self.client_socket3.sendall(self.read_data3)
                    time.sleep(0.02)
                    self.recv3()
                time.sleep(0.02)
            except:
                print(" client Disconnected from PLC sensor3")
                self.clientConn3 = False
                #self.clientClosed3 = True
        self.repotPublish(self._my_name + " plcNode END3 : exit!!!" )
            
    def recv3(self):        
        while (self.clientClosed3 == False):
            try:
                if (self.clientConn3 == True):
                    plc_data_list3 = []
                    received_plc = self.client_socket3.recv(1024)
                    #   INVOKE ID  / 상태 / 에러코드 확인
                    if (len(received_plc) < 30):  # 디버깅 필요
                        wStatus = self.byte_to_hex_str(self.read_data3[27]) + self.byte_to_hex_str(self.read_data3[26])
                        wErrorCode = self.byte_to_hex_str(self.read_data3[29]) + self.byte_to_hex_str(self.read_data3[28])
                        print("received byte has an Error : ", len(received_plc) + "bytes")
                        if (wStatus != "0000"):
                            print("Data amount Error:", wStatus)  # 변수 연속 읽기
                            self.read_data3 = bytearray()
                            received_plc = None
                            self.clientConn3 == False
                        if (wErrorCode != "0007"):
                            print("Address Error:", wErrorCode)  # %DB0000
                            self.read_data3 = bytearray()
                            received_plc = None
                            self.clientConn3 == False
                    else:
                        recvSize = len(received_plc)
                        for i in range(32,recvSize,2):
                            wHighIndex = i + 1
                            wLowIndex = i + 0                            
                            self.wTmpStr = self.wTmpStr + self.byte_to_hex_str(
                                received_plc[wHighIndex]) + self.byte_to_hex_str(received_plc[wLowIndex])
                                                   
                        for i in range(0, len(self.wTmpStr), 4):
                            plc_data_list3.append(self.wTmpStr[i:i + 4]) 
                        self.wTmpStr = ""
                        self.gbuf = ""
                        if received_plc is not None:                              
                            self.recv_From_PLC3(plc_data_list3) 
                            time.sleep(0.01) 
                        else:
                            print("---self.received_plc is  None ")
                    #다음번 읽기 요청
                    self.plc_read_command3(self.read_InVokeID, self.PLC_address3, 10)
                    self.client_socket3.sendall(self.read_data3)        
                time.sleep(0.02)
            except:                 
                self.clientConn3 = False
                time.sleep(0.01) 
                break

  
            
  

    def recv_From_PLC1(self, data_from_plc):       
        self.kaNo = int(data_from_plc[0], 16) 
        if self.kaNo != self.old_kaNo :
            text = " , kaNo, " +str(self.kaNo ) + "," + str(self.old_kaNo) 
            self.writeLog(text) 
            print(text)
            self.old_kaNo = self.kaNo

        idx = int(data_from_plc[1], 16)  # 1. product information 1Byte        
        if idx > 0 and idx < 1000 :
            partid_rows = self.rcm_sql_booth.load_partID_by_idx(idx)
            self.product_name1 = partid_rows[0][0]            
            #print(self.product_name1)            
        self.sensor1 = int(data_from_plc[2], 16)  # 2. start point signal ###### int(self.plc_data_list[i], 16))        
        self.publishers.sensor1.publish(std_msgs.Int16(data=self.sensor1))
        
        self.speed = round(int(data_from_plc[3], 16) / 100,3)  

        self.sensor4 = int(data_from_plc[5], 16)   # 예비신호
        self.publishers.sensor4.publish(std_msgs.Int16(data=self.sensor4))
        global conveyor_speed
        conveyor_speed = str(self.speed) 

        if self.speed > 7.2 :  # 7.0 이상의 값이 온적이 있음.
            self.writeLog(" (received data) over speed =  " +str(self.speed ) )
            self.speed = 7.2
        
        self.speedAVG = self.speed_filter(self.speed, 150) 
        #self.tick_count += 1  
        
        if self.sensor1 == 1 and self.old_sensor1 == 0:
            timediff = time.time()- self.first_old_time
            self.writeLog(" first, " +str(self.sensor1 ) + "," + str(round(timediff,2)) + " ," +str(self.speed) + " , "+str(self.speedAVG) ) 
            self.first_old_time = time.time()
        if self.sensor4 == 1 and self.old_sensor4 == 0:
            timediff = time.time()- self.forth_old_time
            self.writeLog(" forth, " +str(self.sensor4 ) + "," + str(round(timediff,2)) + " ," +str(self.speed) + " , "+str(self.speedAVG) ) 
            self.forth_old_time = time.time()        
        self.old_sensor4 = self.sensor4 
        self.old_sensor1 = self.sensor1  



    def recv_From_PLC2(self, data_from_plc):     
        self.wwNo = int(data_from_plc[0], 16) 
        if self.wwNo != self.old_wwNo :
            text = " , wwNo, " +str(self.wwNo ) + "," + str(self.old_wwNo)
            self.writeLog(text) 
            print(text)            
            self.old_wwNo = self.wwNo          
        idx = int(data_from_plc[1], 16)  # 1. product information 1Byte
        if idx > 0 and idx < 1000 :
            partid_rows = self.rcm_sql_booth.load_partID_by_idx(idx)
            self.product_name2 = partid_rows[0][0]                              
        self.sensor2 = int(data_from_plc[2], 16)  # 2. start point signal ###### int(self.plc_data_list[i], 16))    
        self.publishers.sensor2.publish(std_msgs.Int16(data=self.sensor2))
        if self.sensor2 == 1 and self.old_sensor2 ==0:
            timediff = time.time()- self.second_old_time            
            self.writeLog(" second, " +str(self.sensor2 ) + "," + str(round(timediff,2)) + " ," +str(self.speed) + " , "+str(self.speedAVG) ) 
            self.second_old_time = time.time()
        self.old_sensor2 = self.sensor2               

    def recv_From_PLC3(self, data_from_plc):      
        self.tsNo = int(data_from_plc[0], 16) 
        if self.tsNo != self.old_tsNo :
            text = " , tsNo, " +str(self.tsNo ) + "," + str(self.old_tsNo)
            self.writeLog(text) 
            print(text)
            self.old_tsNo = self.tsNo                   
        idx = int(data_from_plc[1], 16)  # 1. product information 1Byte        
        if idx > 0 and idx < 1000 :
            partid_rows = self.rcm_sql_booth.load_partID_by_idx(idx)
            self.product_name3 = partid_rows[0][0]                        
        self.sensor3 = int(data_from_plc[2], 16)  # 2. start point signal ###### int(self.plc_data_list[i], 16))  
        self.publishers.sensor3.publish(std_msgs.Int16(data=self.sensor3))      
        if self.sensor3 == 1 and self.old_sensor3 ==0:
            timediff = time.time()- self.third_old_time
            self.writeLog(" third" +str(self.sensor3 ) + " ,  ,  ," + str(round(timediff,2)))   
            self.third_old_time =  time.time()    
        self.old_sensor3 = self.sensor3   

    def plc_read_command1(self, read_invokeID, read_address, read_word_length):
        #print("read command ["  + read_invokeID +"]")        
        read_temp_address = 0
        read_LS_address = ""
        read_hex_address = ""
        read_int_temp = 0
        read_temp_str = ""
        read_LS_address_length = ""
        read_read_length = ""
        read_data_area = ""
        ##############################################################################
        #print(" 일반 어드레스를 LS프로토콜의 어드레스로 변경한다.")
        ##############################################################################
        #print(" ----- " + read_address)
        read_temp_address = int(read_address[1:]) * 2
        #print(" ----- " + str(read_temp_address))
        read_LS_address = "%DB" + f'{read_temp_address:04d}'
        #print("read_LS_address:",read_LS_address)
        read_hex_address = self.string_to_hex(read_LS_address)  
        
        ##############################################################################
        #print("  LS 프로토콜의 어드레스 길이")
        ##############################################################################
        #read_int_temp = len(read_LS_address)
        read_int_temp = "0000" + str(hex(len(read_LS_address))[2:])
        read_temp_str = read_int_temp[-4:]
        # print("read_temp_str", read_temp_str)
        read_LS_address_length = read_temp_str[-2:] + read_temp_str[:2]
        #print("length", read_LS_address_length)
        ##############################################################################
        # ex)어드레스가 D2000 인데 바이트로 읽어오기 때문에 D4000 으로 입력한다.
        ##############################################################################
        read_word_length = "0000" + str(hex(read_word_length * 2)[2:])
        read_read_length = read_word_length[-4:]
        # print("read_read_length",read_read_length)

        read_data_area = read_LS_address_length + read_hex_address + read_read_length[-2:] + read_read_length[:2]
        #print("read_data_area", read_data_area)
        read_int_temp = len(read_data_area) / 2
        read_int_temp = int(read_int_temp)
        ##############################################################################
        #print("Header")
        ##############################################################################
        self.read_data1 = bytearray(20 + 8 + read_int_temp)
        self.read_data1[0] = int(hex(ord("L")), 16)
        self.read_data1[1] = int(hex(ord("S")), 16)
        self.read_data1[2] = int(hex(ord("I")), 16)
        self.read_data1[3] = int(hex(ord("S")), 16)
        self.read_data1[4] = int(hex(ord("-")), 16)
        self.read_data1[5] = int(hex(ord("X")), 16)
        self.read_data1[6] = int(hex(ord("G")), 16)
        self.read_data1[7] = int(hex(ord("T")), 16)
        self.read_data1[8] = 0  # 10바이트 맞추기 위해
        self.read_data1[9] = 0  # 10바이트 맞추기 위해
        self.read_data1[10] = 0  # 클라이언트 -> 서버 = 0x00
        self.read_data1[11] = 0  # 클라이언트 -> 서버 = 0x00
        self.read_data1[12] = int('0xa0', 16)  # 예약영역을 통해 XGK/XGI/XGR 시리즈임을 판단합니다.
        self.read_data1[13] = int('0x33', 16)  # 클라이언트(HMI) -> 서버(PLC) : 0x33
        self.read_data1[14] = int(read_invokeID[2:4], 16)  # Invoke ID
        self.read_data1[15] = int(read_invokeID[:2], 16)  # Invoke ID
        self.read_data1[16] = 8 + read_int_temp  # Length (2)
        self.read_data1[17] = 0
        self.read_data1[18] = 0  # Bit0~3 : FEnet I/F 모듈의 슬롯(Slot) 번호 / Bit4~7 : FEnet I/F 모듈의 베이스(Base) 번호
        self.read_data1[19] = self.LS_ethernet_byte_checksum(self.read_data1, 0, 18)  # Checksum
        ##############################################################################
        #print("Data")
        ############################################################################## 
        self.read_data1[20] = int('0x54', 16)  # 명령어      (읽기 요구)
        self.read_data1[21] = 0  # 명령어      (읽기 요구)
        self.read_data1[22] = int('0x14', 16)  # 데이터 타입 (연속 읽기)
        self.read_data1[23] = 0  # 데이터 타입 (연속 읽기)
        self.read_data1[24] = 0  # 예약영역
        self.read_data1[25] = 0  # 예약영역
        self.read_data1[26] = int('0x01', 16)  # 블럭수
        self.read_data1[27] = 0  # 블럭수
        for i in range(read_int_temp):
            #print("read_data_area",read_data_area[i * 2:i * 2 + 2])
            self.read_data1[28 + i] = int(read_data_area[i * 2:i * 2 + 2], 16)
        #print("self.read_data", self.read_data.hex())
    def plc_read_command2(self, read_invokeID, read_address, read_word_length):
        #print("read command ["  + read_invokeID +"]")        
        read_temp_address = 0
        read_LS_address = ""
        read_hex_address = ""
        read_int_temp = 0
        read_temp_str = ""
        read_LS_address_length = ""
        read_read_length = ""
        read_data_area = ""
        ##############################################################################
        #print(" 일반 어드레스를 LS프로토콜의 어드레스로 변경한다.")
        ##############################################################################
        #print(" ----- " + read_address)
        read_temp_address = int(read_address[1:]) * 2
        #print(" ----- " + str(read_temp_address))
        read_LS_address = "%DB" + f'{read_temp_address:04d}'
        #print("read_LS_address:",read_LS_address)
        read_hex_address = self.string_to_hex(read_LS_address)  
        
        ##############################################################################
        #print("  LS 프로토콜의 어드레스 길이")
        ##############################################################################
        #read_int_temp = len(read_LS_address)
        read_int_temp = "0000" + str(hex(len(read_LS_address))[2:])
        read_temp_str = read_int_temp[-4:]
        # print("read_temp_str", read_temp_str)
        read_LS_address_length = read_temp_str[-2:] + read_temp_str[:2]
        #print("length", read_LS_address_length)
        ##############################################################################
        # ex)어드레스가 D2000 인데 바이트로 읽어오기 때문에 D4000 으로 입력한다.
        ##############################################################################
        read_word_length = "0000" + str(hex(read_word_length * 2)[2:])
        read_read_length = read_word_length[-4:]
        # print("read_read_length",read_read_length)

        read_data_area = read_LS_address_length + read_hex_address + read_read_length[-2:] + read_read_length[:2]
        #print("read_data_area", read_data_area)
        read_int_temp = len(read_data_area) / 2
        read_int_temp = int(read_int_temp)
        ##############################################################################
        #print("Header")
        ##############################################################################
        self.read_data2 = bytearray(20 + 8 + read_int_temp)
        self.read_data2[0] = int(hex(ord("L")), 16)
        self.read_data2[1] = int(hex(ord("S")), 16)
        self.read_data2[2] = int(hex(ord("I")), 16)
        self.read_data2[3] = int(hex(ord("S")), 16)
        self.read_data2[4] = int(hex(ord("-")), 16)
        self.read_data2[5] = int(hex(ord("X")), 16)
        self.read_data2[6] = int(hex(ord("G")), 16)
        self.read_data2[7] = int(hex(ord("T")), 16)
        self.read_data2[8] = 0  # 10바이트 맞추기 위해
        self.read_data2[9] = 0  # 10바이트 맞추기 위해
        self.read_data2[10] = 0  # 클라이언트 -> 서버 = 0x00
        self.read_data2[11] = 0  # 클라이언트 -> 서버 = 0x00
        self.read_data2[12] = int('0xa0', 16)  # 예약영역을 통해 XGK/XGI/XGR 시리즈임을 판단합니다.
        self.read_data2[13] = int('0x33', 16)  # 클라이언트(HMI) -> 서버(PLC) : 0x33
        self.read_data2[14] = int(read_invokeID[2:4], 16)  # Invoke ID
        self.read_data2[15] = int(read_invokeID[:2], 16)  # Invoke ID
        self.read_data2[16] = 8 + read_int_temp  # Length (2)
        self.read_data2[17] = 0
        self.read_data2[18] = 0  # Bit0~3 : FEnet I/F 모듈의 슬롯(Slot) 번호 / Bit4~7 : FEnet I/F 모듈의 베이스(Base) 번호
        self.read_data2[19] = self.LS_ethernet_byte_checksum(self.read_data2, 0, 18)  # Checksum
        ##############################################################################
        #print("Data")
        ############################################################################## 
        self.read_data2[20] = int('0x54', 16)  # 명령어      (읽기 요구)
        self.read_data2[21] = 0  # 명령어      (읽기 요구)
        self.read_data2[22] = int('0x14', 16)  # 데이터 타입 (연속 읽기)
        self.read_data2[23] = 0  # 데이터 타입 (연속 읽기)
        self.read_data2[24] = 0  # 예약영역
        self.read_data2[25] = 0  # 예약영역
        self.read_data2[26] = int('0x01', 16)  # 블럭수
        self.read_data2[27] = 0  # 블럭수
        for i in range(read_int_temp):
            #print("read_data_area",read_data_area[i * 2:i * 2 + 2])
            self.read_data2[28 + i] = int(read_data_area[i * 2:i * 2 + 2], 16)
        #print("self.read_data", self.read_data.hex())
    def plc_read_command3(self, read_invokeID, read_address, read_word_length):
        #print("read command ["  + read_invokeID +"]")        
        read_temp_address = 0
        read_LS_address = ""
        read_hex_address = ""
        read_int_temp = 0
        read_temp_str = ""
        read_LS_address_length = ""
        read_read_length = ""
        read_data_area = ""
        ##############################################################################
        #print(" 일반 어드레스를 LS프로토콜의 어드레스로 변경한다.")
        ##############################################################################
        #print(" ----- " + read_address)
        read_temp_address = int(read_address[1:]) * 2
        #print(" ----- " + str(read_temp_address))
        read_LS_address = "%DB" + f'{read_temp_address:04d}'
        #print("read_LS_address:",read_LS_address)
        read_hex_address = self.string_to_hex(read_LS_address)  
        
        ##############################################################################
        #print("  LS 프로토콜의 어드레스 길이")
        ##############################################################################
        #read_int_temp = len(read_LS_address)
        read_int_temp = "0000" + str(hex(len(read_LS_address))[2:])
        read_temp_str = read_int_temp[-4:]
        # print("read_temp_str", read_temp_str)
        read_LS_address_length = read_temp_str[-2:] + read_temp_str[:2]
        #print("length", read_LS_address_length)
        ##############################################################################
        # ex)어드레스가 D2000 인데 바이트로 읽어오기 때문에 D4000 으로 입력한다.
        ##############################################################################
        read_word_length = "0000" + str(hex(read_word_length * 2)[2:])
        read_read_length = read_word_length[-4:]
        # print("read_read_length",read_read_length)

        read_data_area = read_LS_address_length + read_hex_address + read_read_length[-2:] + read_read_length[:2]
        #print("read_data_area", read_data_area)
        read_int_temp = len(read_data_area) / 2
        read_int_temp = int(read_int_temp)
        ##############################################################################
        #print("Header")
        ##############################################################################
        self.read_data3 = bytearray(20 + 8 + read_int_temp)
        self.read_data3[0] = int(hex(ord("L")), 16)
        self.read_data3[1] = int(hex(ord("S")), 16)
        self.read_data3[2] = int(hex(ord("I")), 16)
        self.read_data3[3] = int(hex(ord("S")), 16)
        self.read_data3[4] = int(hex(ord("-")), 16)
        self.read_data3[5] = int(hex(ord("X")), 16)
        self.read_data3[6] = int(hex(ord("G")), 16)
        self.read_data3[7] = int(hex(ord("T")), 16)
        self.read_data3[8] = 0  # 10바이트 맞추기 위해
        self.read_data3[9] = 0  # 10바이트 맞추기 위해
        self.read_data3[10] = 0  # 클라이언트 -> 서버 = 0x00
        self.read_data3[11] = 0  # 클라이언트 -> 서버 = 0x00
        self.read_data3[12] = int('0xa0', 16)  # 예약영역을 통해 XGK/XGI/XGR 시리즈임을 판단합니다.
        self.read_data3[13] = int('0x33', 16)  # 클라이언트(HMI) -> 서버(PLC) : 0x33
        self.read_data3[14] = int(read_invokeID[2:4], 16)  # Invoke ID
        self.read_data3[15] = int(read_invokeID[:2], 16)  # Invoke ID
        self.read_data3[16] = 8 + read_int_temp  # Length (2)
        self.read_data3[17] = 0
        self.read_data3[18] = 0  # Bit0~3 : FEnet I/F 모듈의 슬롯(Slot) 번호 / Bit4~7 : FEnet I/F 모듈의 베이스(Base) 번호
        self.read_data3[19] = self.LS_ethernet_byte_checksum(self.read_data3, 0, 18)  # Checksum
        ##############################################################################
        #print("Data")
        ############################################################################## 
        self.read_data3[20] = int('0x54', 16)  # 명령어      (읽기 요구)
        self.read_data3[21] = 0  # 명령어      (읽기 요구)
        self.read_data3[22] = int('0x14', 16)  # 데이터 타입 (연속 읽기)
        self.read_data3[23] = 0  # 데이터 타입 (연속 읽기)
        self.read_data3[24] = 0  # 예약영역
        self.read_data3[25] = 0  # 예약영역
        self.read_data3[26] = int('0x01', 16)  # 블럭수
        self.read_data3[27] = 0  # 블럭수
        for i in range(read_int_temp):
            #print("read_data_area",read_data_area[i * 2:i * 2 + 2])
            self.read_data3[28 + i] = int(read_data_area[i * 2:i * 2 + 2], 16)
        #print("self.read_data", self.read_data.hex())
  
    def string_to_hex(self, address):
        return_val = ""
        for i in range(len(address)):
            return_val = return_val + str(hex(ord(address[i:i + 1])))[2:]
        return return_val

    def LS_ethernet_byte_checksum(self, read_data, start_index, end_index):
        check_sum = 0
        for i in range(start_index, end_index):
            check_sum = check_sum + read_data[i]
            if check_sum > 255:
                check_sum = check_sum - 256
        return check_sum

    def byte_to_hex_str(self, pData):
        str_hex = hex(pData)
        if (len(str_hex) < 4):
            str_hex_ = str_hex[2:]
            str_hex_ = "0" + str_hex_
        else:
            str_hex_ = str_hex[2:]
        # print("str_hex_",str_hex_)
        return str_hex_


### Main #
def main():
    rclpy.init()    
    pn = plc_node()    
    pn.spin()
    rclpy.shutdown()
    print("plc end")

