import json

class JsonLoader :

    def __init__(self):
        #print("json loader init")
        pass

    def load_data(self,filename):
        path = filename +".json"
        with open(path) as json_file:
            json_data = json.load(json_file)
        return json_data
    

    def writeFile(self):
        f=open('t2.txt','w')
        # write 함수를 이용해서 파일에 텍스트 쓰기
        f.write('writewritewrite\n')
        f.write('파이썬 파일 입출력 포스팅\n')
        # 파일 닫기
        # f.close()
