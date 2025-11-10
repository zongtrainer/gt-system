import os
#import pyrealsense2 as rs
import numpy as np
# from threading import *
from PyQt5.QtCore import Qt, pyqtSignal, QObject, QThread
import time
import datetime
import math
import cv2
class SensorSignal(QObject):
    color_signal = pyqtSignal(np.ndarray)
    start_signal = pyqtSignal(str)

class dSensor(QThread):
    def __init__(self, parent=None):
        super(self.__class__, self).__init__(parent)
        self.dssg = SensorSignal()
        self.frame_idx = 0
        self.f_no = 0
        self.ply_f_no = 0
        self.working = False
        self.bFileWrite = False
        self.plyFileWrite = False
        self.save_dir = "./img/"
        self.save_dir_ply = ""
        self.aviWrite = False
        self.aviNum = 0
        self.delta_t = 60
        self.file_no = 0
        self.stop_watch_flag = True
        self.listSaveNode = []
        self.save_flag = True
        self.cam_setting()
        print('dsensor init*')

    def __del__(self):
        print("rcm cam .....end thread.")
        #self.wait()


    def addNode(self, nodeT):  # NodeThread append list
        nodeT.start()
        self.listSaveNode.append(nodeT)

    def cam_setting(self):
        self.working = False
        print('run')



    # main Thread
    def run(self):
        print("cam start")
        self.working = True
     
   

    
    def setFileNO(self,fileno):
        self.file_no = fileno

    def stop(self):
        self.working = False
        self.frame_idx = 0
   

    def reset(self):
        self.start_datetime = None
        self.end_datetime = None
        self.stop_watch_flag = False
        self.f_no = 0

    def timer_start(self):
        self.reset()
        self.stop_watch_flag = True
        self.start_datetime = datetime.datetime.now()

    def timer_stop(self):
        self.end_datetime = datetime.datetime.now()
        return self.get_elapsed_seconds()

    def get_elapsed_seconds(self):
        assert isinstance(self.start_datetime, datetime.datetime), 'call start() first'
        assert isinstance(self.end_datetime, datetime.datetime), 'call end() fist'
        # Return the total number of seconds contained in the duration
        # Equivalent to td / timedelta(seconds=1)
        return (self.end_datetime - self.start_datetime).total_seconds()
