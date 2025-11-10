import pymysql
from . import JsonLoader

class RcmSqlLoading():
    def __init__(self):
        self.sql_json = JsonLoader.JsonLoader()
        json_data = self.sql_json.load_data("mgt")
        self.host = json_data['db_loading']['ip']
        self.id = json_data['db_loading']['id']
        self.password = json_data['db_loading']['password']
        self.db_name = json_data['db_loading']['db_name']
        self.table_name = json_data['db_loading']['table_name']
        self.cursor = None

    def connect_To_DB(self):
        try:
            conn = pymysql.connect(host=self.host, user=self.id, password=self.password, db=self.db_name, charset='utf8')
        except Exception as e:
            print("Error connect DB  : {}".format(e))
        #print(">>>>>>>>>>> db_connect ok")
        return conn

    def load_product_code(self, idx):
        result = None
        conn = self.connect_To_DB()
        self.cursor = conn.cursor()
        try :
            sql = 'SELECT product_code FROM '+ self.table_name + ' WHERE idx=%s'
            self.cursor.execute(sql, idx)
            rows = self.cursor.fetchall()
            #print(rows[0][0])
            result = rows[0][0]
        finally :
            pass
        conn.close()
        return result

    def load_num_per_hanger(self, idx):
        result = None
        conn = self.connect_To_DB()
        self.cursor = conn.cursor()
        try :
            sql = 'SELECT num_per_hanger FROM '+ self.table_name + ' WHERE idx=%s'
            self.cursor.execute(sql, idx)
            rows = self.cursor.fetchall()
            print(rows[0][0])
            result = rows[0][0]
        finally :
            pass
        conn.close()
        return result