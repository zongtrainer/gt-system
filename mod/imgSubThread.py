import rclpy
import cv2
import os
import numpy as np
# from threading import *
from PyQt5.QtCore import Qt, pyqtSignal, QObject, QThread
from std_msgs.msg import String

from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from cv_bridge import CvBridge, CvBridgeError
from sensor_msgs.msg import CameraInfo, Image

class r2NodeSub(Node):
    def __init__(self, signal, channel):
        super().__init__('minimal_subscriber')
        print('subscribe channel :: ' +channel)
        self.subscription = self.create_subscription(
            Image,
            channel,
            self.listener_callback,
            qos_profile_sensor_data)
        self.subscription  # prevent unused variable warning
        self.br = CvBridge()
        self.dssg = signal

    def listener_callback(self, msg):
        self.cv_image = self.br.imgmsg_to_cv2(msg, "bgr8")
        self.dssg.color_signal.emit(self.cv_image)
        # 
        #mesg = str(msg.width) + ' '+ msg.encoding
        #self.dssg.header_signal.emit(mesg)
      
class SensorSignal(QObject):
    color_signal = pyqtSignal(np.ndarray)
    header_signal = pyqtSignal(str)


class imgSubThread(QThread):
    def __init__(self, parent=None):
        super(self.__class__, self).__init__(parent)
        self.dssg = SensorSignal()
        self.channel = None
        self.frame_idx = 0
        self.f_no = 0
        self.working = True
        self.rnode = None

    def setChannel (self, topic):
        self.channel = topic
        print(self.channel)

    def stop(self):
        if self.rnode is not None:
            self.rnode.destroy_node()
            rclpy.shutdown()

    # main Thread 
    def run(self):
        print('node Thread running (rclpy.spin)' +self.channel)
        #rclpy.init(args=None)
        if self.channel is not None:            
            self.rnode  = r2NodeSub(self.dssg,self.channel)
            rclpy.spin(self.rnode )
            self.rnode .destroy_node()
        rclpy.shutdown()
