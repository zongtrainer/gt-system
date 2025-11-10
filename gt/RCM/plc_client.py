import threading
import time
from socket import *
# from rcm_server import RcmServer
from .rcm_sql_loading_booth import RcmSqlLoading
from .rcm_data import RcmData as rd
from .rcm_flag import RCM_Flag as rf
from . import JsonLoader
import datetime

class PlcClient(threading.Thread):
    def __init__(self, plc_addr):
        super(PlcClient, self).__init__()
        self._stop = threading.Event()
        
        self.plcNode = None
        self.client_thread = None
        self.recv_thread = None
        self.client_socket = None
        self.exception_Count = 0
        self.client_connection_check = 0
        self.PLC_address = plc_addr
        self.received_plc = bytearray()
        self.read_InVokeID = "0001"
        self.read_data = bytearray()
        self.wData = ""
        self.gbuf = ""
        self.wTmpStr = ""
        self.write_data = bytearray()
        self.word_write_data = []
        self.plc_data_list = []
        self.product_code = ""
        self.sensorNo = -1
        self.clientConn = False 
        self.clientClosed = False

    def set_plcNode(self, rcm_server, number):
        self.sensorNo = number
        self.plcNode = rcm_server

    def stop(self):
        self._stop.set()

    def clear(self):
        self._stop.clear()

    def run(self):
        self.client_thread = threading.Thread(target=self.client)
        self.client_thread.daemon = True
        self.client_thread.start()

    def client(self):    
        #print(" plc client start "+ str(self.sensorNo))    
        while (self.clientClosed == False):
            try:
                if (self.clientConn == False):
                    self.client_socket = socket(AF_INET, SOCK_STREAM)
                    self.client_socket.connect(("192.168.0.2", 2004))  # 포트 2004 고정       
                    #self.client_socket.connect(("192.168.0.4", 2004))  # 포트 2004 고정  #2라인 세팅             
                    #print("│ uccess to connect with PLC. │")                    
                    self.clientConn = True
                    self.clientClosed = False
                    self.client_connection_check = 0
                    self.recv_thread = threading.Thread(target=self.recv)
                    self.recv_thread.daemon = True
                    self.recv_thread.start()
                    #print("│ 최초 PLC에 읽기 요청# │" +self.PLC_address)  
                    ##########최초 PLC에 읽기 요청###############################################################################
                    self.plc_read_command(self.read_InVokeID, self.PLC_address, 10) #어드레스 0000부터 100워드 읽기                    
                    self.client_socket.sendall(self.read_data)
                    #print("│send all│") 
                    rf.FLAG_ROBOT_START = True
                time.sleep(0.1)
            except:
                #print(" client Disconnected from PLC")
                self.exception_Count += 1
                #if (self.exception_Count % 10 == 0):
                #    print(" client Disconnected from PLC")
                #    self.exception_Count = 0
                self.clientConn = False
                self.clientClosed = True
                self.client_connection_check += 1
            

    def recv(self):        
        while (self.clientClosed == False):
            #print(" recv > Now listening..."+str(self.sensorNo))
            try:
                #print("recv socket....")
                if (self.clientConn == True):
                    self.plc_data_list = []
                    self.received_plc = self.client_socket.recv(1024)
                    #print("self.received_plc :",self.received_plc)
                    #print("self.received_plc length = " + str(len(self.received_plc)))
                    #   INVOKE ID  / 상태 / 에러코드 확인
                    if (len(self.received_plc) < 30):  # 디버깅 필요
                        wStatus = self.byte_to_hex_str(self.read_data[27]) + self.byte_to_hex_str(self.read_data[26])
                        wErrorCode = self.byte_to_hex_str(self.read_data[29]) + self.byte_to_hex_str(self.read_data[28])
                        print("received byte has an Error : ", len(self.received_plc) + "bytes")
                        if (wStatus != "0000"):
                            print("Data amount Error:", wStatus)  # 변수 연속 읽기
                            self.read_data = bytearray()
                            self.received_plc = None
                            self.clientConn == False
                        if (wErrorCode != "0007"):
                            print("Address Error:", wErrorCode)  # %DB0000
                            self.read_data = bytearray()
                            self.received_plc = None
                            self.clientConn == False
                    else:
                        recvSize = len(self.received_plc)
                        #print("self.received_plc length = " + str(recvSize))
                        #print(" "+self.received_plc.hex())
                        for i in range(32,recvSize,2):
                            wHighIndex = i + 1
                            wLowIndex = i + 0                            
                            self.wTmpStr = self.wTmpStr + self.byte_to_hex_str(
                                self.received_plc[wHighIndex]) + self.byte_to_hex_str(self.received_plc[wLowIndex])
                                                   
                        for i in range(0, len(self.wTmpStr), 4):
                            self.plc_data_list.append(self.wTmpStr[i:i + 4]) 
                        self.wTmpStr = ""
                        self.gbuf = ""
                        #print(" data size = "+ str(len(self.plc_data_list)))
                        if (self.received_plc is not None):
                           
                            #print("전송 정보 : ", self.received_plc.hex())
                                #timestr = datetime.datetime.now().strftime('%H:%M:%S')
                                #print("PLC 전송 정보 수신: ", timestr + " "+str(self.sensorNo))
                            if self.plcNode is not None:
                                if self.sensorNo == 1:                                    
                                    self.plcNode.recv_From_PLC1(self.plc_data_list)  
                                elif self.sensorNo == 2:                                    
                                    self.plcNode.recv_From_PLC2(self.plc_data_list)  
                                elif self.sensorNo == 3:                                    
                                    self.plcNode.recv_From_PLC3(self.plc_data_list)                                      
                            else:
                                print("---self.rcm_server is  None ")                                    
                            
                        else:
                            print("---self.received_plc is  None ")

                    self.plc_data_list = []

                    self.plc_read_command(self.read_InVokeID, self.PLC_address, 10)
                    self.client_socket.sendall(self.read_data)
                else:
                    print("@@@@@cliebt connection fail")
                time.sleep(0.1)
            
            except:
                #print("Server of PLC disconnected ")                    
                self.clientConn = False
                self.clientClosed = True
            #print("end recv")

    def plc_write_command(self, write_address, word_data_length, write_data):
        write_str_temp = ""
        write_int_temp = ""
        write_hex_address = ""

        write_data_length = ""
        write_LS_address = ""
        write_LS_address_length = ""
        write_temp_address = 0
        ##############################################################################
        #   일반 어드레스를 LS프로토콜의 어드레스로 변경한다.
        ##############################################################################
        write_temp_address = int(write_address[1:]) * 2
        #print("write_LS_address: build")
        write_LS_address = "%DB" + f'{write_temp_address:04d}'
        #print("write_LS_address:", write_LS_address)
        ##############################################################################
        #   데이터 영역을 만든다.
        ##############################################################################
        write_hex_address = self.string_to_hex(write_LS_address)

        ##############################################################################
        #   LS 프로토콜의 어드레스 길이
        ##############################################################################
        # read_int_temp = len(read_LS_address)
        write_int_temp = "0000" + str(hex(len(write_LS_address))[2:])
        write_str_temp = write_int_temp[-4:]
        print("write_str_temp", write_str_temp)
        write_LS_address_length = write_str_temp[-2:] + write_str_temp[:2]
        print("length", write_LS_address_length)
        ##############################################################################
        write_int_temp = "0000" + str(hex(word_data_length * 2)[2:])
        write_str_temp = write_int_temp[-4:]
        write_data_length = write_str_temp[-2:] + write_str_temp[:2]
        write_data_area = write_LS_address_length + write_hex_address + write_data_length
        # print("write_data_area",write_data_area)
        # print("write_data_area_float",len(write_data_area) / 2)

        ##############################################################################
        for i in range(word_data_length):
            # print("write_data",hex(int(write_data[0])))
            write_str_temp = "0000" + (hex(int(write_data[i]))[2:])
            write_str_temp = write_str_temp[-4:]
            # print("write_str_temp1111", write_str_temp[2:4] + write_str_temp[0:2])
            write_data_area = write_data_area + write_str_temp[2:4] + write_str_temp[0:2]
            # print("wDataArea111",write_data_area)
        write_int_temp = 8 + (int(len(write_data_area)) / 2)
        print("write_int_temp", hex(int(write_int_temp))[2:])
        write_str_temp = "0000" + hex(int(write_int_temp))[2:]
        write_str_temp = write_str_temp[-4:]
        print("write_str_temp", write_str_temp)
        ##############################################################################
        # Header
        ##############################################################################
        self.write_data = bytearray(20 + int(write_int_temp))
        self.write_data[0] = int(hex(ord("L")), 16)
        self.write_data[1] = int(hex(ord("S")), 16)
        self.write_data[2] = int(hex(ord("I")), 16)
        self.write_data[3] = int(hex(ord("S")), 16)
        self.write_data[4] = int(hex(ord("-")), 16)
        self.write_data[5] = int(hex(ord("X")), 16)
        self.write_data[6] = int(hex(ord("G")), 16)
        self.write_data[7] = int(hex(ord("T")), 16)
        self.write_data[8] = 0  # 10바이트 맞추기 위해
        self.write_data[9] = 0  # 10바이트 맞추기 위해
        self.write_data[10] = 0  # 클라이언트 -> 서버 = 0x00
        self.write_data[11] = 0  # 클라이언트 -> 서버 = 0x00
        self.write_data[12] = int('0xa0', 16)  # 예약영역을 통해 XGK/XGI/XGR 시리즈임을 판단합니다.
        self.write_data[13] = int('0x33', 16)  # 클라이언트(HMI) -> 서버(PLC) : 0x33
        self.write_data[14] = int(self.read_InVokeID[2:4], 16)  # Invoke ID
        self.write_data[15] = int(self.read_InVokeID[:2], 16)  # Invoke ID
        self.write_data[16] = int(write_str_temp[2:4], 16)  # Application Instruction의 바이트 크기
        self.write_data[17] = int(write_str_temp[:2], 16)  # Application Instruction의 바이트 크기
        self.write_data[18] = 0  # Bit0~3 : FEnet I/F 모듈의 슬롯(Slot) 번호 / Bit4~7 : FEnet I/F 모듈의 베이스(Base) 번호
        self.write_data[19] = self.LS_ethernet_byte_checksum(self.write_data, 0, 18)  # CheckSum
        ##############################################################################
        # Data
        ############################################################################## 
        self.write_data[20] = int('0x58', 16)  # 명령어      (쓰기 요구)
        self.write_data[21] = 0  # 명령어      (쓰기 요구)
        self.write_data[22] = int('0x14', 16)  # 데이터 타입 (연속 쓰기)
        self.write_data[23] = 0  # 데이터 타입 (연속 쓰기)
        self.write_data[24] = 0  # 예약영역
        self.write_data[25] = 0  # 예약영역
        self.write_data[26] = int('0x01', 16)  # 블럭수
        self.write_data[27] = 0  # 블럭수
        print("int(len(write_data_area) / 2)", int(len(write_data_area) / 2))
        for i in range(int(len(write_data_area) / 2)):  ####################수정 시작
            # print("write_data_area",write_data_area[i * 2:i * 2 + 2])
            self.write_data[28 + i] = int(write_data_area[i * 2:i * 2 + 2], 16)
            # print("self.write_data[28]",self.write_data[28])

        print("self.write_data", self.write_data.hex())

    def plc_read_command(self, read_invokeID, read_address, read_word_length):
        #print("read command ["  + read_invokeID +"]")        
        read_temp_address = 0
        read_LS_address = ""
        read_hex_address = ""
        read_int_temp = 0
        read_temp_str = ""
        read_LS_address_length = ""
        read_read_length = ""
        read_data_area = ""
        ##############################################################################
        #print(" 일반 어드레스를 LS프로토콜의 어드레스로 변경한다.")
        ##############################################################################
        #print(" ----- " + read_address)
        read_temp_address = int(read_address[1:]) * 2
        #print(" ----- " + str(read_temp_address))
        read_LS_address = "%DB" + f'{read_temp_address:04d}'
        #print("read_LS_address:",read_LS_address)
        read_hex_address = self.string_to_hex(read_LS_address)  
        
        ##############################################################################
        #print("  LS 프로토콜의 어드레스 길이")
        ##############################################################################
        #read_int_temp = len(read_LS_address)
        read_int_temp = "0000" + str(hex(len(read_LS_address))[2:])
        read_temp_str = read_int_temp[-4:]
        # print("read_temp_str", read_temp_str)
        read_LS_address_length = read_temp_str[-2:] + read_temp_str[:2]
        #print("length", read_LS_address_length)
        ##############################################################################
        # ex)어드레스가 D2000 인데 바이트로 읽어오기 때문에 D4000 으로 입력한다.
        ##############################################################################
        read_word_length = "0000" + str(hex(read_word_length * 2)[2:])
        read_read_length = read_word_length[-4:]
        # print("read_read_length",read_read_length)

        read_data_area = read_LS_address_length + read_hex_address + read_read_length[-2:] + read_read_length[:2]
        #print("read_data_area", read_data_area)
        read_int_temp = len(read_data_area) / 2
        read_int_temp = int(read_int_temp)
        ##############################################################################
        #print("Header")
        ##############################################################################
        self.read_data = bytearray(20 + 8 + read_int_temp)
        self.read_data[0] = int(hex(ord("L")), 16)
        self.read_data[1] = int(hex(ord("S")), 16)
        self.read_data[2] = int(hex(ord("I")), 16)
        self.read_data[3] = int(hex(ord("S")), 16)
        self.read_data[4] = int(hex(ord("-")), 16)
        self.read_data[5] = int(hex(ord("X")), 16)
        self.read_data[6] = int(hex(ord("G")), 16)
        self.read_data[7] = int(hex(ord("T")), 16)
        self.read_data[8] = 0  # 10바이트 맞추기 위해
        self.read_data[9] = 0  # 10바이트 맞추기 위해
        self.read_data[10] = 0  # 클라이언트 -> 서버 = 0x00
        self.read_data[11] = 0  # 클라이언트 -> 서버 = 0x00
        self.read_data[12] = int('0xa0', 16)  # 예약영역을 통해 XGK/XGI/XGR 시리즈임을 판단합니다.
        self.read_data[13] = int('0x33', 16)  # 클라이언트(HMI) -> 서버(PLC) : 0x33
        self.read_data[14] = int(read_invokeID[2:4], 16)  # Invoke ID
        self.read_data[15] = int(read_invokeID[:2], 16)  # Invoke ID
        self.read_data[16] = 8 + read_int_temp  # Length (2)
        self.read_data[17] = 0
        self.read_data[18] = 0  # Bit0~3 : FEnet I/F 모듈의 슬롯(Slot) 번호 / Bit4~7 : FEnet I/F 모듈의 베이스(Base) 번호
        self.read_data[19] = self.LS_ethernet_byte_checksum(self.read_data, 0, 18)  # Checksum
        ##############################################################################
        #print("Data")
        ############################################################################## 
        self.read_data[20] = int('0x54', 16)  # 명령어      (읽기 요구)
        self.read_data[21] = 0  # 명령어      (읽기 요구)
        self.read_data[22] = int('0x14', 16)  # 데이터 타입 (연속 읽기)
        self.read_data[23] = 0  # 데이터 타입 (연속 읽기)
        self.read_data[24] = 0  # 예약영역
        self.read_data[25] = 0  # 예약영역
        self.read_data[26] = int('0x01', 16)  # 블럭수
        self.read_data[27] = 0  # 블럭수
        for i in range(read_int_temp):
            #print("read_data_area",read_data_area[i * 2:i * 2 + 2])
            self.read_data[28 + i] = int(read_data_area[i * 2:i * 2 + 2], 16)
        #print("self.read_data", self.read_data.hex())

    def string_to_hex(self, address):
        return_val = ""
        for i in range(len(address)):
            return_val = return_val + str(hex(ord(address[i:i + 1])))[2:]
        return return_val

    def LS_ethernet_byte_checksum(self, read_data, start_index, end_index):
        check_sum = 0
        for i in range(start_index, end_index):
            check_sum = check_sum + read_data[i]
            if check_sum > 255:
                check_sum = check_sum - 256
        return check_sum

    def byte_to_hex_str(self, pData):
        str_hex = hex(pData)
        if (len(str_hex) < 4):
            str_hex_ = str_hex[2:]
            str_hex_ = "0" + str_hex_
        else:
            str_hex_ = str_hex[2:]
        # print("str_hex_",str_hex_)
        return str_hex_
