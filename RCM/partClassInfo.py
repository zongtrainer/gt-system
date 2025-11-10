import MysqlController

class partClass():
    def __init__(self, name):
        self.cname = name
        self.w = 0
        self.h = 0
        self.rno = 0
        #self.sa = [50, 0, 580, 500]  # start area 1
        #self.tw = [50, 0, 580, 500]  # tracking window 1
    
    def setRno(self,rno):
        self.rno = rno
        if self.rno == 1:
            #self.sa = [480, 10, 900, 500]  # start area 1
            self.sa = [320, 10, 900, 500]  # start area 1
            self.tw = [320, 10, 900, 500]  # start area 1
        else :
            self.sa = [50, 10, 580, 500]  # start area 1
            self.tw = [50, 10, 580, 500]  # start area 1

    def rectContains(self, rect, pt):
        logic = rect[0] < pt[0] < rect[2] and rect[1] < pt[1] < rect[3]
        return logic

    def isStartArea(self, pt):
        return self.rectContains(self.sa, pt)

    def getTW(self):
        return self.tw

    def setTW(self, rect):
        self.tw = rect

    def setSA(self, rect):
        self.sa = rect

    def getSA(self):
        return self.sa

    def __getitem__(self, key):
        return getattr(self, key)

    def __setitem__(self, key, value):
        return setattr(self, key, value)

    def toStr(self):
        return str(self.sa) + ' : ' + str(self.tw)


class partClassInfo():

    def __init__(self):
        self.rno = 0
        self.product_key, self.product_value = None,None
        

    def setRno(self,rno) :
        self.rno = rno
        self.db = MysqlController.MysqlController()
        self.db.setRno(rno)
        #self.db.db_connect()

    def getClass(self, cname):
        self.product_list = {}
        result = self.db.load_product_data(cname)

        if result is not None and len(result) > 0:
            width = result[0][2] 
            height = result[0][3]
            start = result[0][4] 
            end = result[0][5] 
            ready = result[0][6] 
            
            self.product_key = cname
            self.product_value = partClass(cname)
            self.product_value.setRno(self.rno)

            self.product_value['w'] = width
            self.product_value['h'] = height

            self.product_value['start'] = start
            self.product_value['end'] = end
            self.product_value['ready'] = ready

            self.product_list[self.product_key] = self.product_value

        return self.product_list.get(cname)

    def getPartInfo(self, cname):
        # 기본레이아웃정보 , x,y,w,h
        # 시작인식영역
        clstemp = self.db.get(cname)
        return clstemp
