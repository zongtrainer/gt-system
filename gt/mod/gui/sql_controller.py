import pymysql
import sys
import cv2
import numpy as np
import base64
from gt.mod.gui import JsonLoader


class MysqlController:
    def __init__(self):
        self.sql_json = JsonLoader.JsonLoader()
        json_data = self.sql_json.load_data("mgt")
        self.host = json_data['db_loading']['ip']
        self.id = json_data['db_loading']['id']
        self.pw = json_data['db_loading']['password']
        self.db_name = json_data['db_booth']['db_name']
        self.db_table = json_data['db_booth']['table_name']
        self.rno = 0
        self.isDB_conn = False
        self.charset = 'utf8'
        
        self.conn = self.connect_To_DB()
        if self.conn is not None :
            self.isDB_conn = True

    def connect_To_DB(self): 
        conn = None       
        try:            
            conn = pymysql.connect(host=self.host, user=self.id, password=self.pw, db=self.db_name, charset=self.charset)
            self.isDBconn = True

        except Exception as e:
                print("Error connect DB  : {}".format(e))
        
        return conn

    def db_disconnect(self):
        if self.conn is not None:
            self.isDB_conn = False                        
            self.conn.close()


    def take_product_name_pcode(self):  
        result = None              
        try :
            self.conn = self.connect_To_DB()  
            if self.conn is not None:      
                cursor = self.conn.cursor()
                sql = 'SELECT hanger_no, part_id, part_info FROM hanger_list'
                #print(sql)
                cursor.execute(sql)
                result = cursor.fetchall()
            else :
                print(" conn is None")
        except :
            print("db connection error")
        #self.conn.close()
        
        return result
    
    def get_last_row(self):  
        result = None              
        try :
            self.conn = self.connect_To_DB()  
            if self.conn is not None:      
                cursor = self.conn.cursor()
                sql = "SELECT hanger_no, part_id, part_info, load_time FROM mgt.hanger_list ORDER BY load_time DESC LIMIT 1"
                #print(sql)
                cursor.execute(sql)
                result = cursor.fetchone()
            else :
                print(" conn is None")
        except :
            print("db connection error")
        #self.conn.close()
        
        return result