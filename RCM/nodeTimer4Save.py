# 테스트용 센서
# 정해진 폴더에서 하나씩 영상을 읽어서 보낸다.
import os
from sqlite3 import Timestamp
import numpy as np
# from threading import *
from PyQt5.QtCore import Qt, pyqtSignal, QObject, QThread
import cv2
import os, errno
import time
import datetime
import math
import datetime

fileExt = '.png'

class SensorSignal(QObject):
    color_signal = pyqtSignal(np.ndarray)
    start_signal = pyqtSignal(str)

class nodeTimer4Save(QThread):
    def __init__(self, parent=None):
        super(self.__class__, self).__init__(parent)
       
        self.frame_idx = 0
        self.f_no = 0
        self.working = True
        self.runMode = False
        self.bFileWrite = False
        self.save_dir = ''       
        self.img_index = 0
        self.max_fileNo = 0
        self.img_cexist = False
        self.img_dexist = False   
        self.born = None 
        self.type = ''
        self.value= 0.0
        self.name = ''    
        self.interval = 0.01
        self.life = 10  # default 10 seconds
        self.age = 0
        self.convey_speed = 0
        

    def __del__(self):
        pass
        #print("node timer .....end thread.")
        #self.wait()

    def setRun(self, mode):
        self.runMode = mode

    def set(self, name, life,  convey_speed):
        self.born = datetime.datetime.now()
        self.name = name        
        self.convey_speed = convey_speed
        self.img_cexist = True        
        self.life = life
        

    def setInterval(self, iv):
        self.interval = iv
    
    def setImage( self, img, idx):
        #get time
        try:
            os.makedirs(self.save_path)

        except OSError as e:
            if e.errno != errno.EEXIST:
                raise
        filename = self.name+'_' + str(self.img_cindex)+'.png'
        timetxt = str(self.age)
        conveytxt = "convey speed : " + str(self.convey_speed) + "m/m"
        cv2.putText(img,timetxt,(10,100+ idx*30),cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,128),2,cv2.LINE_AA)
        cv2.putText(img, conveytxt, (850, 700), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 128), 2, cv2.LINE_AA)
        cv2.imwrite(os.path.join(self.save_dir, filename), img)
        self.img_cindex = self.img_cindex + 1
    
    def toString(self):
        return self.name + " " + str(self.life)
      
    def checkAge(self):
        if self.life - self.age > 0 :
            return True
        else :
            return False
    
    def getSpeed(self):
        return self.convey_speed
    
    def checkDiff(self):
        return round(self.life - self.age,3)

    def getLife(self):
        return self.life
        
    def run(self):
        start_time = time.time()
        while self.working :
            time.sleep(self.interval)
            self.age = time.time() - start_time

            if not self.runMode:
                continue

    def stop(self):
        self.working = False
        self.frame_idx = 0

    def resume(self) :
        self.working = True
        

