from PyQt5 import QtGui
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout,QGroupBox,QLabel
from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
from PyQt5.QtMultimediaWidgets import QVideoWidget
from PyQt5.QtGui import QPixmap, QImage, QColor,QDrag,QFont
from PyQt5.QtCore import QUrl,QRect,Qt
import urllib.request
import requests
import cv2
import numpy as np
import time
import threading
class VideoWindow(QGroupBox):
    
    def __init__(self, parent):
        super().__init__(parent)
        self.mode = True  # play

        video_url = 'http://127.0.0.1:5000/video_feed'
        stream = None
        self.byte_stream = b''
        self.retry_cnt = 0
        self.max_retries = 10
        # 비디오 플레이어와 위젯 설정
        #self.mediaPlayer = QMediaPlayer(None, QMediaPlayer.VideoSurface)
        #videoWidget = QVideoWidget()

        self.image_label1 = QLabel()  # 
        self.image_label1.setGeometry(QRect(0,0, 640, 480))
        self.image_label1.setPixmap(QtGui.QPixmap("m.png"))
        self.image_label1.setObjectName("imgView")
        self.image_label1.setStyleSheet(
            "color: #41E881; border-style: solid; border-width: 2px; border-color: #67E841; border-radius: 5px; ")
        
        # 레이아웃 설정
        layout = QVBoxLayout()
        layout.addWidget(self.image_label1)
        self.setLayout(layout)

        #self.mediaPlayer.setVideoOutput(videoWidget)

    def setURL(self, urlStr):
        # HTTP 스트림 URL 설정
        print(" VideoWindow :setURL " + urlStr)
        self.video_url = urlStr
        #self.stream = urllib.request.urlopen(urlStr)
        self.stream = requests.get(urlStr,stream=True)
        self.mode = True
        if self.stream.status_code == 200:
            print(" VideoWindow : play "+ urlStr)
        else :
            print( " stream  is None!!! " + str(self.stream.status_code ))

    def setMode(self, mode):
        self.mode = mode

    def start(self):
        self.thread_server = threading.Thread(target=self.play)
        self.thread_server.daemon = True
        self.thread_server.start()
    
    def stop(self):
        self.mode = False



    def convert_cv_qt640(self, frame):
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        convert_to_Qt_format = QtGui.QImage(rgb_image.data, w, h, bytes_per_line, QtGui.QImage.Format_RGB888)
        return QPixmap.fromImage(convert_to_Qt_format.scaled(640, 480,Qt.KeepAspectRatio))  

    def play(self):
        while self.mode:
            #chunk = self.stream.read(1024)
            for chunk in self.stream.iter_content(chunk_size=1024):
                self.byte_stream += chunk
                a = self.byte_stream.find(b'\xff\xd8') #jpg START
                b = self.byte_stream.find(b'\xff\xd9') #jpg END
                if a != -1 and b != -1 :
                    jpg = self.byte_stream[a:b+2]
                    self.byte_stream = self.byte_stream[b+2:]
                    img = np.frombuffer(jpg,dtype=np.uint8)
                    frame = cv2.imdecode(img, cv2.IMREAD_COLOR)
                    if frame is not None: 
                        qt_img = self.convert_cv_qt640(frame)        
                        self.image_label1.setPixmap(qt_img)
                    else :
                        print("Fail to decord image")
            time.sleep(0.05)
