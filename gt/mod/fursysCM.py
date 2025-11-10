#!/usr/bin/env python3
# -*- coding: utf-8 -*-
##############################################################################
# Imports
##############################################################################
import functools
from turtle import back

from yaml import emit
#from gt.mod.treeWatcherThread import treeWatcherThread
import rcl_interfaces.msg as rcl_msgs
import rcl_interfaces.srv as rcl_srvs
import rclpy
import signal
import sensor_msgs.msg as sensor_msgs
import std_msgs.msg as std_msgs
import sys
import threading
import datetime
import os
import time
from gt import utilities

import PyQt5.QtCore as qt_core
import PyQt5.QtWidgets as qt_widgets

from gt.mod.imgSubThread import imgSubThread
# To use generated files instead of loading ui's directly
from gt.mod.gui import fursysMain


##############################################################################
# 제어 모듈 : 센서 데이터를 취합하여 UI에 표시하고 dB에 데이터를 저장한다.
#   -로봇제어 명령 퍼블리셔 채널 생성 : 실제 명령은 로봇메니져나 UI에 버튼으로
#   -각센서정보 수신하는 구독채널 생성 : UI에 EMIT하여 도시 한다.
##############################################################################
class Backend(qt_core.QObject):

    update_message = qt_core.pyqtSignal(str, name="update_message") 
    update_k1 = qt_core.pyqtSignal(str, name="update_k1")  
    update_k2 = qt_core.pyqtSignal(str, name="update_k2")  
    update_w1 = qt_core.pyqtSignal(str, name="update_w1")  
    update_w2 = qt_core.pyqtSignal(str, name="update_w2")  
    update_t1 = qt_core.pyqtSignal(str, name="update_t1")  
    update_t2 = qt_core.pyqtSignal(str, name="update_t2")   
    update_time_first = qt_core.pyqtSignal(int,int, name="update_time_first") 
    update_time_second = qt_core.pyqtSignal(int,int, name="update_time_second")   
    update_time_third = qt_core.pyqtSignal(int,int, name="update_time_third") 
    update_time_forth = qt_core.pyqtSignal(int,int, name="update_time_forth")  
    update_time_hanger = qt_core.pyqtSignal(int, name="update_time_hanger")           
    safety_sensors_enabled_changed = qt_core.pyqtSignal(bool, name="safetySensorsEnabledChanged")
    conveyor_speed = qt_core.pyqtSignal(float, name="conveyorSpeedChanged")
    conveyor_status_changed = qt_core.pyqtSignal(float, name="conveyorStatusChanged")

    def __init__(self, wind):
        super().__init__()

        self.ui = wind
        self.node = rclpy.create_node("fursysCM")

        self.shutdown_requested = False
        self.last_conveyor_status = None 
        self.last_safety_sensors_enabled_status = None

        self.old_product1= "OLD"
        self.old_product2= "OLD"
        self.old_product3= "OLD"
        self.old_sensor1 = 0
        self.old_sensor2 = 0
        self.old_sensor3 = 0
        self.old_sensor4 = 0
        self.f_sensor_time = 0
        self.s_sensor_time = 0
        self.t_sensor_time = 0
        self.ff_sensor_time = 0
        self.old_speed = 0
        self.first_count = 0
        self.second_count = 0
        self.thrid_count = 0
        self.forth_count = 0
        self.f_path = ''
        self.logFileName = ''
        self.first_old_time = 0        
        self.second_old_time = 0        
        self.third_old_time = 0
        self.forth_old_time = 0
        self.hangerSignal = -1
        self.oldHangerSignal = -1

        self.curHangerNo = 0 # 현재 수동부스 기준(로봇위치) 행거 번호
        
        not_latched = False  # latched = True
        self.publishers = utilities.Publishers(
            self.node,
            [                
                ('ka1', "~/command/KA1", std_msgs.String, not_latched),
                ('ka2', "~/command/KA2", std_msgs.String, not_latched),
                ('ww1', "~/command/WW1", std_msgs.String, not_latched),
                ('ww2', "~/command/WW2", std_msgs.String, not_latched),     
                ('ts1', "~/command/TS1", std_msgs.String, not_latched),
                ('ts2', "~/command/TS2", std_msgs.String, not_latched), 
                ('kdp1', "/DB/product1", std_msgs.String, not_latched), 
                ('kdp2', "/DB/product2", std_msgs.String, not_latched), 
                ('kdp3', "/DB/product3", std_msgs.String, not_latched), 
                ('zi', "/zivid_command", std_msgs.String, not_latched),
                ('cam', "/cam_command", std_msgs.String, not_latched),                                        
            ]
        )

        latched = True
        unlatched = False
        self.subscribers = utilities.Subscribers(
            self.node,
            [
                ("report", "/tree/report", std_msgs.String, unlatched, self.reality_report_callback),
                ("detect", "/LOAD/detect", std_msgs.String, unlatched, self.loadDetect_callback),
                ("reportK1", "/R_KA1/report", std_msgs.String, unlatched, self.k1_callback),
                ("reportK2", "/R_KA2/report", std_msgs.String, unlatched, self.k2_callback),
                ("reportW1", "/R_WW1/report", std_msgs.String, unlatched, self.w1_callback),
                ("reportW2", "/R_WW2/report", std_msgs.String, unlatched, self.w2_callback),     
                ("reportT1", "/R_TS1/report", std_msgs.String, unlatched, self.t1_callback),
                ("reportT2", "/R_TS2/report", std_msgs.String, unlatched, self.t2_callback),                             
                ("reportPLC", "/PLC/report", std_msgs.String, unlatched, self.plc_report_callback),
                ("reportPLC_sensor1", "/PLC/sensor1", std_msgs.Int16, unlatched, self.signal_callback1),
                ("reportPLC_sensor2", "/PLC/sensor2", std_msgs.Int16, unlatched, self.signal_callback2),
                ("reportPLC_sensor3", "/PLC/sensor3", std_msgs.Int16, unlatched, self.signal_callback3),
                ("reportPLC_sensor4", "/PLC/sensor4", std_msgs.Int16, unlatched, self.signal_callback4),
                ("reportPLC_speed", "/PLC/speed", std_msgs.Float32, unlatched, self.speed_callback),
                ("reportPLC_hanger", "/PLC/sensorH", std_msgs.Int16, unlatched, self.hanger_callback),                
                ("reportPLC_product", "/DB/product1", std_msgs.String, unlatched, self.pName_db_callback1),                
                ("reportPLC_product", "/DB/product2", std_msgs.String, unlatched, self.pName_db_callback2),
                ("reportPLC_product", "/DB/product3", std_msgs.String, unlatched, self.pName_db_callback3)                
            ]
        )
    def createFolder(self):
        to_date = datetime.datetime.now().strftime("%Y%m%d")   
        new_dir = '/home/mgt/worklog/'+to_date+ '/'
        if not os.path.exists(new_dir):
            os.mkdir(new_dir)
        
        self.f_path = new_dir
        now = time.localtime()
        str_time = '%02d%02d%02d' % (now.tm_hour, now.tm_min, now.tm_sec)
        self.logFileName = self.f_path+'/CM_'+ str_time + '.log'
        with open(self.logFileName,'w') as file:
            file.write('start CM mgt\n')
        
            
    def writeLog(self, txt):
        try :
            with open(self.logFileName,'a') as file:
                now = datetime.datetime.now()                        
                file.write(now.strftime("%H:%M:%S.%f")+' '+txt+'\n') 
        except Exception as e:
            print(f"Error writeLog: {e}")  
            
    def spin(self):
        print("backend spin")       
        while rclpy.ok() and not self.shutdown_requested:            
            rclpy.spin_once(self.node, timeout_sec=0.01)
        self.node.destroy_node()
    
    def reality_report_callback(self, msg):
        try :
            text = " tree" + msg.data             
            self.update_message.emit(text)
            self.writeLog(text)
        except Exception as e:
            print(f"Error reality_report_callback: {e}")  

    def loadDetect_callback(self, msg):
        try :
            text = " LOAD " + msg.data    
            #self.ui.listWidget.addMessage(msg.data)                 
            self.writeLog(text)
        except Exception as e:
            print(f"Error loadDetect_callback: {e}")          

    def hanger_callback(self, msg):
        self.update_time_hanger.emit(self.hangerSignal) 
        self.curHangerNo = self.curHangerNo + 1
        self.oldHangerSignal = self.hangerSignal
            
        
    def k1_callback(self, msg):
        try:
            text = msg.data
            print(text)
            self.update_k1.emit(text)                
            self.writeLog("KA1 :"+text)
        except Exception as e:
            print(f"Error k1_callback: {e}")               

    def k2_callback(self, msg):
        try :
            text = msg.data
            self.update_k2.emit(text)     
            self.writeLog("KA2 :"+text)   
        except Exception as e:
            print(f"Error k2_callback: {e}")   
            
    def w1_callback(self, msg):        
        try :
            text = msg.data
            self.update_w1.emit(text)                
            self.writeLog(" WW1 :"+text)
        except Exception as e:
            print(f"Error w1_callback: {e}")               

    def w2_callback(self, msg):
        try :
            text = msg.data
            self.update_w2.emit(text)                    
            self.writeLog("WW2 :"+text)
        except Exception as e:
            print(f"Error w2_callback: {e}")   
        
    def t1_callback(self, msg):        
        try :
            text = msg.data
            self.update_t1.emit(text)               
            self.writeLog("TS1 :"+text)
        except Exception as e:
            print(f"Error t1_callback: {e}")   

    def t2_callback(self, msg):
        try :
            text = msg.data
            self.update_t2.emit(text)                    
            self.writeLog("TS2 :"+text)
        except Exception as e:
            print(f"Error t2_callback: {e}")   

    def terminate_ros_spinner(self):
        self.node.get_logger().info("ros backend -> shutdown requested")
        self.update_message.emit("ros backend -> shutdown requested")
        self.shutdown_requested = True
        self.writeLog(" ros backend -> shutdown requested ")
        
    def plc_report_callback(self,msg):
        try :        
            #print("receice form plc")
            report = msg.data
            self.update_message.emit(report)
            self.writeLog("PLC :"+report)
        except Exception as e:
            print(f"Error plc_report_callback: {e}")            

  
                
    def speed_callback(self, msg):
        try :                
            if msg.data != self.old_speed :
                self.ui.setSpeed(float(msg.data))
                if abs(self.old_speed - float(msg.data)) > 0.5 :
                    self.update_message.emit("Speed Change "+str(msg.data))
                    self.writeLog("Speed Change "+str(msg.data))
                self.old_speed = msg.data
        except Exception as e:
            print(f"Error speed_callback: {e}")
            
            
    def pName_db_callback1(self, msg):        
        pass
        #print("pName_db_callback1 : "  +msg.data)

    def pName_db_callback2(self, msg):
        print("pName_db_callback2 : "  +msg.data)

    def pName_db_callback3(self, msg):
        print("pName_db_callback3 : "  +msg.data)

    def signal_callback1(self, msg):
        try :
           
            if msg.data == self.old_sensor1:
                return 
            else :
                self.old_sensor1 = msg.data 
        
            if msg.data == 1:
                self.ui.firstSensor(True)      
                self.update_time_first.emit(2,self.hangerSignal)                            
                self.first_count = self.first_count + 1 
                if self.first_count > 1:
                    text= str(self.first_count)+" ::  " + f"{time.time()- self.f_sensor_time:.5f} Sec"
                else :
                    text = " start !"
                self.update_message.emit("First Sensor  : " + text)                     
                self.writeLog("First Sensor  : " + text)
                self.f_sensor_time = time.time()
            else:
                self.ui.firstSensor(False)
        except Exception as e:
            print(f"Error signal_callback1: {e}")                

    def signal_callback2(self, msg):
        #self.update_message.emit(msg.data)
        try :                           
            if msg.data == self.old_sensor2:
                return 
            else :
                self.old_sensor2 = msg.data 
        
            if msg.data == 1:
                self.ui.secondSensor(True)
                self.update_time_second.emit(2,self.hangerSignal)  
                self.second_count = self.second_count + 1 
                if self.second_count > 1:
                    text= str(self.second_count)+" ::  " + f"{time.time()- self.s_sensor_time:.5f} Sec"
                else :
                    text = " start !"
                self.update_message.emit("second Sensor  on " + text)
                self.writeLog("second Sensor  : " + text)     
                self.s_sensor_time = time.time()
            else:
                self.ui.secondSensor(False)
        except Exception as e:
            print(f"Error signal_callback2: {e}") 
         

    def signal_callback3(self, msg):
        try :
            
            if msg.data == self.old_sensor3:
                return 
            else :
                self.old_sensor3 = msg.data 
            
            if msg.data == 1:
                self.ui.thridSensor(True)
                self.update_time_third.emit(2,self.hangerSignal)
                self.thrid_count = self.thrid_count + 1 
                if self.thrid_count > 1:
                    text= str(self.thrid_count)+" ::  " + f"{time.time()- self.t_sensor_time:.5f} Sec"
                else :
                    text = " start !"            
                self.update_message.emit("thrid Sensor  on " + text)    
                self.writeLog("thrid Sensor  : " + text)  
                self.t_sensor_time = time.time()   
            else:
                self.ui.thridSensor(False)
        except Exception as e:
            print(f"Error signal_callback3: {e}")

    def signal_callback4(self, msg):
        try :            
            if msg.data == self.old_sensor4:
                return 
            else :
                self.old_sensor4 = msg.data 
            
            if msg.data == 1:
                self.ui.forthSensor(True)
                self.update_time_third.emit(2,self.hangerSignal)
                self.forth_count = self.forth_count + 1 
                if self.forth_count > 1:
                    text= str(self.forth_count)+" ::  " + f"{time.time()- self.t_sensor_time:.5f} Sec"
                else :
                    text = " start !"            
                self.update_message.emit("forth_count Sensor  on " + text)    
                self.writeLog("forth_count Sensor  : " + text)  
                self.t_sensor_time = time.time()   
            else:
                self.ui.forthSensor(False)
        except Exception as e:
            print(f"Error signal_callback4: {e}")

    def systemShutdown(self):
        pass
    
    def captureZividCamera(self):
        print("capture start zivid")
        msg = std_msgs.String()
        msg.data = "zivid on both"   
        if self.publishers.zi is not None :
            self.publishers.zi.publish(msg) 
        else :
            print (" publiser zi is None!")

    def captureIntelCamera(self):
        print("capture start intel ")
        self.ui.set_video1_check()
        self.ui.set_video2_check()
        msg = std_msgs.String()
        msg.data = "ALL : 3d"   
        if self.publishers.cam is not None :
            self.publishers.cam.publish(msg) 
        else :
            print (" publiser cam is None!")
    
    def resetData(self):
        self.ui.rcm_k1.cmdPublish("RESET")
        self.ui.rcm_k2.cmdPublish("RESET")
        self.ui.rcm_w1.cmdPublish("RESET")
        self.ui.rcm_w2.cmdPublish("RESET")
        self.ui.rcm_t1.cmdPublish("RESET")
        self.ui.rcm_t2.cmdPublish("RESET")
        self.writeLog("RESET ") 
   
##############################################################################
# Main
##############################################################################

def main():
    # picks up sys.argv automagically internally
    rclpy.init()

    # the players
    app = qt_widgets.QApplication(sys.argv)
    main_window = fursysMain.fursysMain()
    backend = Backend(main_window.ui)
    backend.createFolder()
    #nt =  treeWatcherThread()
    #nt.snapshotstr.connect(main_window.ui.update_snap) 
    #nt.start()
 
    # sigslots for backend 
    #backend.conveyor_speed.connect(main_window.ui.load_data_from_plc)
    backend.update_message.connect(main_window.ui.update_msg)
    backend.update_k1.connect(main_window.ui.update_msg_k1)
    backend.update_k2.connect(main_window.ui.update_msg_k2)
    backend.update_w1.connect(main_window.ui.update_msg_w1)
    backend.update_w2.connect(main_window.ui.update_msg_w2)
    backend.update_t1.connect(main_window.ui.update_msg_t1)
    backend.update_t2.connect(main_window.ui.update_msg_t2)
    backend.update_time_first.connect(main_window.ui.update_first)
    backend.update_time_second.connect(main_window.ui.update_second)
    backend.update_time_third.connect(main_window.ui.update_third)
    backend.update_time_hanger.connect(main_window.ui.update_hanger)
    # sigslots for mainwindow     
    main_window.ui.setPublisher(backend.publishers)
    main_window.ui.z_capture_enabled.connect(backend.captureZividCamera)
    main_window.ui.c_capture_enabled.connect(backend.captureIntelCamera)
    main_window.ui.system_shutdown_enalbled.connect(backend.terminate_ros_spinner)
    main_window.ui.system_resetData_enalbled.connect(backend.resetData)

    # sig interrupt handling
    def on_shutdown(unused_signal, unused_frame):
        print("[dashboard] shutting down!")
        main_window.close()
        print("[dashboard] window closed")

    signal.signal(signal.SIGINT, on_shutdown)

    # qt ... up
    try :
        ros_thread = threading.Thread(target=backend.spin)
        ros_thread.start()
        
        main_window.show()
        result = app.exec_()

        # shutdown
        backend.node.get_logger().info("shutdown")
        #ros_thread.join()
        rclpy.shutdown()
        print("system down!!@!!")
        sys.exit(result)
    except Exception as e:
        print(f"Error Fursys CM : {e}")
