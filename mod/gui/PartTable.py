
from PyQt5.QtWidgets import QTableWidget,QHeaderView,QListWidget,QTableWidgetItem,QWidget,QVBoxLayout, QHBoxLayout,QLabel
from PyQt5.QtGui import QPixmap, QFont
from PyQt5.QtCore import QDir, Qt, QRect, QSize
import json

from numpy import True_
from  .sql_controller import MysqlController

class PartListWgt(QTableWidget):
    def __init__(self,parents):
        QTableWidget.__init__(self,parents)
        QTableWidget.setRowCount(self,240)
        QTableWidget.setColumnCount(self,3)
        QTableWidget.setHorizontalHeaderLabels(self,['행거번호','제품코드','제품이름'])
        QTableWidget.horizontalHeader(self).setSectionResizeMode(2,QHeaderView.Stretch)
        self.itemCount = 1
        self.isDB_Conn = False
        self.sql = MysqlController() #DB 연결
        self.isDB_conn  = self.sql.isDB_conn
        
    def updateData(self):
        self.itemCount = 1
        result = self.sql.take_product_name_pcode()
        if result is not None:
            for row_data in result:
                QTableWidget.setItem(self,self.itemCount-1,0, QTableWidgetItem(str(row_data[0])))
                QTableWidget.setItem(self,self.itemCount-1,1, QTableWidgetItem(row_data[1]))
                QTableWidget.setItem(self,self.itemCount-1,2, QTableWidgetItem(row_data[2]))
                self.itemCount = self.itemCount +1
                
        else :
            print("updateData is result None!")    
            
    def selectRow(self, rowIdx):
        QTableWidget.setCurrentCell(self,rowIdx,1)

        
    def add_items(self, itData):
        item = QTableWidgetItem() #   QListWidgetItem
        item.setSizeHint(QSize(200, 50)) #   QListWidgetItem  
        self.itemClicked.connect(self.item_click)
        
 
    def item_click(self, item):
        print(" item clicked "  + str(self.itemCount))    
        
    def addMessage(self, msg):
        msgList = msg.split(',')
        if len(msgList)  == 4:
            itemNo = int( msgList[1])
            QTableWidget.setItem(self,itemNo,1,QTableWidgetItem(msgList[2]))
            QTableWidget.setItem(self,itemNo,2,QTableWidgetItem(msgList[3] +':'+ msgList[0]))
            
        
            