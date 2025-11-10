import base64
import sys
sys.path.append("/home/mgt/anaconda3/envs/mgt/lib/python3.8/site-packages")
import pymysql
import io
import numpy as np
import cv2
from gt.RCM import JsonLoader
from gt.RCM.rcm_flag import RCM_Flag as rf

class RcmSqlBooth():
    def __init__(self, line_num):  
        self.isDBconn = False   
        self.conn  = None   
        self.line_num = line_num
        self.sql_json = JsonLoader.JsonLoader()
        json_data = self.sql_json.load_data("mgt")
        self.host = json_data['db_booth']['ip']
        self.id = json_data['db_booth']['id']
        self.password = json_data['db_booth']['password']
        self.db_name = json_data['db_booth']['db_name']

        self.pi_table = 'Part_info'
        self.pf_table = 'part_feature'
        self.motion_table = 'motion_data_'
        self.log_Table = 'sys_log'

        self.charset = 'utf8'
       #행거매칭 테이블 불러와서 제품 이름 가져오기
        self.hl_table = 'hanger_list'
        
        
        
    def connect_To_DB(self):
        try:            
            self.conn = pymysql.connect(host=self.host, user=self.id, password=self.password, db=self.db_name, charset=self.charset)
            self.isDBconn = True

        except Exception as e:
                print("Error connect DB  : {}".format(e))
        
        return self.conn

    def load_Product_Names(self, lidx):
        result = None
        conn = self.connect_To_DB()
        self.cursor = conn.cursor()
        pn = []        
        try :
            sql = 'SELECT part_id FROM hanger_list WHERE hanger_no={} '.format(str(lidx))
            self.cursor.execute(sql)
            #print(sql)
            rows = self.cursor.fetchall()
            pn = rows[0][0]
            #print(pn)
            conn.commit()
        except Exception as e:
            print("Error load_Product_Names DB  : {}".format(e))
        conn.close()
        return pn

    # 이미지를 쿼리 해오는 함수
    def select_image(self,idx):
        img_array = None
        conn = self.connect_To_DB()
        if conn is None :
            return img_array
        
        self.cursor = conn.cursor()
        try:
            sql = """SELECT IMAGE_DATA FROM hanger_list WHERE hanger_no=%s """
            self.cursor.execute(sql,idx)
            rows = self.cursor.fetchall()
            img_str = rows[0][0]

            img_bytes = base64.b64decode(img_str)
            img_bytes = io.BytesIO(img_bytes).read()
            img_bytes = np.frombuffer(img_bytes, dtype=np.uint8)
            img_array = cv2.imdecode(img_bytes,cv2.IMREAD_COLOR)            
        except Exception as e:
            print("error find before number  : {}".format(e))
        return img_array

    def load_partID_by_idx(self, idx):
        result = None
        conn = self.connect_To_DB()
        self.cursor = conn.cursor()
        try:
            sql = 'SELECT Part_id, Part_name FROM ' + self.pi_table + ' WHERE idx=%s'  
            #print(sql)      
            if self.isDBconn :
                self.cursor.execute(sql,idx)
                rows = self.cursor.fetchall()
            # rows 정보
            # rows[0][0] 제품 코드
            # rows[0][1] 제품 명
                result = rows
                    
        except Exception as e:
            #print("Error load_partID_by_idx DB  : {}".format(e))
            pass
        conn.close()
        return result

    def load_motion_all_data(self, cond, part_id):
        result = None
        conn = self.connect_To_DB()
        self.cursor = conn.cursor()
        try:
            sql = 'SELECT S_time, speed FROM ' + self.motion_table + ' WHERE Robot_id="'"{}"'" and cond="'"{}"'" and Part_id="'"{}"'"'.format(self.line_num, cond, part_id)
            self.cursor.execute(sql)
            rows = self.cursor.fetchall()
            if not rows:
                return None
            result = rows
        except Exception as e:
            print("Error load_motion_all_data DB  : {}".format(e))
        conn.close()
        return result
    
    def getHangerType(self, part_id):
        result = None
        conn = self.connect_To_DB()
        self.cursor = conn.cursor()
        try:            
            sql = 'SELECT distinct Hang_Type FROM mgt.Part_info WHERE Part_id="'"{}"'"'.format(part_id)
            #print(sql)
            self.cursor.execute(sql)
            rows = self.cursor.fetchall()
            result = rows
            if not rows:
                return None
            print(result)
        except Exception as e:
            print("Error getHangerType DB  : {}".format(e))
        conn.close()
        return result        

    def load_Robot_Motion_Names(self, condi):
        list_Value = []
        conn = self.connect_To_DB()
        self.cursor = conn.cursor()
        try :
            sql = 'SELECT DISTINCT Part_id FROM ' + self.motion_table + ' WHERE cond="'"{}"'"'.format(condi)
            #print(sql)
            self.cursor.execute(sql)
            rows = self.cursor.fetchall()
            for row in rows:
                list_Value.append(list(row)[0])
                #print(list(row)[0])
        except Exception as e:
            print("Error load_Robot_Motion_Names DB  : {}".format(e))
        conn.close()
        return list_Value

    def load_motion_data(self, part_id, cond):
        conn = self.connect_To_DB()
        self.cursor = conn.cursor()
        try:
            sql = 'SELECT Part_id, motion FROM ' + self.motion_table + \
                  ' WHERE Part_id="'"{}"'" and Robot_id="'"{}"'" and cond="'"{}"'"'.format(part_id, self.line_num, cond)
            #print(sql)
            self.cursor.execute(sql)
            rows = self.cursor.fetchall()
            result = rows[0][1]  # 2로 변경

        except Exception as e:
            print("Error load_motion_data DB  : {}".format(e))
            result = None
        conn.close()
        return result

    def load_product_code_list(self):
        product_code_list = []
        conn = self.connect_To_DB()
        cursor = conn.cursor()
        try:
            sql = 'SELECT Part_id FROM {}.{}'.format(self.db_name, self.pi_table)
            cursor.execute(sql)
            rows = cursor.fetchall()
            for row in rows:
                product_code_list.append(list(row)[0])
        except Exception as e:
            print("Error load_product_code_list DB  : {}".format(e))
        conn.close()
        return product_code_list
    
    def findLocationHangerList(self,location):
        conn = self.connect_To_DB()
        self.cursor = conn.cursor()
        hn = -1
        try:
            sql = """SELECT hanger_no FROM hanger_list WHERE location_idx=%s """
            self.cursor.execute(sql,location)
            rows = self.cursor.fetchall()
            hn = rows[0][0]
            #print(hn)
            conn.commit()
        except Exception as e:
            print("Error hanger_list DB : {}".format(e))
        conn.close()
        return hn
    
    def updateLocationHangerList(self,idx,location): # idx : 행거번호,  location : 부스 위치 1=로딩  92:수동부스
        conn = self.connect_To_DB()
        self.cursor = conn.cursor()
        hn = -1
        try:
            sql = """SELECT hanger_no FROM hanger_list WHERE location_idx=%s """
            self.cursor.execute(sql,location)
            rows = self.cursor.fetchall()
            hn = rows[0][0]
        except Exception as e:
            print("Error find before number : {}".format(e))
            
        try:        
            if hn > -1 :                
                sql = """UPDATE hanger_list SET location_idx=%s WHERE hanger_no=%s """
                args = ( '0' ,hn)
                self.cursor.execute(sql,args)
                conn.commit()
            sql = """UPDATE hanger_list SET location_idx=%s WHERE hanger_no=%s """
            args = (location,idx)
            self.cursor.execute(sql,args)
            conn.commit()            
        except Exception as e:
            print("Error updateLocationHangerList DB : {}".format(e))
        conn.close()

#######################################################################################################################################
# 안 쓰는 함수
#######################################################################################################################################

    def load_motion_name(self, columnName):
        conn = self.connect_To_DB()
        cursor = conn.cursor()
        sql = 'select product_Name, motion_Data from {}.{} where product_Name="'"{}"'";'.format(self.db_name, self.table, columnName)
        cursor.execute(sql)
        rows = cursor.fetchall()
        name_value = rows[0][0]
        conn.close()
        return name_value




    def save_Log_Data_To_DB(self, date, time, product_Name, velocity, painting):
        conn = self.connect_To_DB()
        cursor = conn.cursor()
        sql = 'insert into {}.{}(date, time, product_Name, velocity, painting)VALUES("'"{}"'", "'"{}"'", "'"{}"'", "'"{}"'", "'"{}"'")'.format(self.db_name, self.log_Table, date, time, product_Name, velocity, painting)
        cursor.execute(sql)
        conn.commit()
        conn.close()

    def load_start_location(self, columnName):
        conn = self.connect_To_DB()
        cursor = conn.cursor()
        sql = 'select product_Name, start_time from {}.{} where product_Name="'"{}"'";'.format(self.db_name, self.table, columnName)
        cursor.execute(sql)
        rows = cursor.fetchall()
        start_location_value = rows[0][1] #2로 변경???
        conn.close()
        return start_location_value


    def load_product_code(self, idx):
        print("a")
        result = ""
        conn = self.connect_To_DB()
        self.cursor = conn.cursor()
        try :
            sql = 'select product_code from {}.{} where idx=%s;'.format(self.db_name, self.name_table)
            self.cursor.execute(sql, idx)
            rows = self.cursor.fetchall()
            print("rows",rows[0][0]) #######tuple!!!!
            result = rows
            print("result", result)
        finally :
            pass
        conn.close()

        return result