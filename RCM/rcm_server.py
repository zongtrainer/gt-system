from PyQt5.QtCore import pyqtSignal, QObject, pyqtSlot, Qt
import time
import threading
import socket
import datetime
from . import JsonLoader
from .rcm_sql_booth import RcmSqlBooth
from .rcm_sql_loading_booth import RcmSqlLoading
from .rcm_data import RcmData as rd
from .rcm_flag import RCM_Flag as rf
from . import rcm_cam
from . import nodeTimer4Save

path = './img_date/'


class RcmServerSignal(QObject):
    server_signal = pyqtSignal(str)
    red_alarm_signal = pyqtSignal(str)
    yellow_alarm_signal = pyqtSignal(str)
    green_alarm_signal = pyqtSignal(str)
    robot_start_signal = pyqtSignal(str)


class RcmServer(threading.Thread):
    def __init__(self, line_num):
        super(RcmServer, self).__init__()
        self._stop = threading.Event()
        self.lock = threading.Lock()  # 스레드락
        self.rcm_server_signal = RcmServerSignal()
        self.rcm_sql = RcmSqlBooth(rd.robot_number)
        self.loading_booth_data = RcmSqlLoading()
        self.rcm_server_json = JsonLoader.JsonLoader()
        self.rcm_cam = rcm_cam.dSensor()
        self.rcm_cam.start()

        json_data = self.rcm_server_json.load_data("mgt")
        self.host = json_data['connect']['ip']
        self.port = json_data['connect']['port']
        self.robot_number = line_num
        self.clients = {}  # 접속된 클라이언트 리스트
        self.client_Count = 0  # client의 수
        self.sended_Data_Number = 0
        self.motionRowNumber = 0
        self.check_Count = 100
        self.send_Waiting_Order = None
        self.motion_count = 0
        self.thread_server = None
        self.thread_client_Conn_Check = None
        self.recv_thread = None
        self.product_name = ""
        self.num_per_hanger = ""
        self.hanger_count = 0
        self.end_State = ""
        self.product_Static_Speed = "7.0"
        self.robot_Log_Count = 3  # count = 3 정상, count = 2 비정상, count = 1 대기(정상, 비정상인지 판단할 준비)
        # self.plc_data = []
        self.convey_speed = "7.0"
        self.start_time = None  # type 확인 후 변경
        self.old_Process_Value = 0
        self.old_Product_Name = ""
        self.old_Product_Velocity = 0
        self.cnt = 1
        self.time_check = 0
        # self.total_time = 0.0
        self.end_time = 0
        self.total_end_time = 0
        self.rcm_start_time = 0
        self.control_green = False
        self.old_start_signal = 0

        self.paint_Count = 0
        self.repeat_Count = 0
        self.repetition = 1
        self.new_Product_Count = 0
        self.cam_file_no = 0

    def server_init(self):
        # Server Init###########################################################
        # self.host = "192.168.0.101"
        # self.port = 9999
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        # print("a :", self.host, "b : ", self.port)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(3)
        self.max_bytes = 2048  # 최대 수신 데이터
        if (rf.FLAG_RECV_FROM_PLC_STOP == True):
            self.server_socket.close()
            print("RCM Server Closed")
        #######################################################################

    def stop(self):
        print("stop")
        self._stop.set()

    def run_Thread(self):
        # 서버 스레드 스타트
        self.thread_server = threading.Thread(target=self.server)
        self.thread_server.daemon = True
        self.thread_server.start()
        # 클라이언트 접속 여부 확인 스레드
        self.thread_client_Conn_Check = threading.Thread(target=self.client_Conn_Check)
        self.thread_client_Conn_Check.daemon = True
        self.thread_client_Conn_Check.start()
        time.sleep(0.1)
        # robot에 대기명령 내리는 스레드
        self.send_Waiting_Order = threading.Thread(target=self.send_Waiting_Order_To_Robot)
        self.send_Waiting_Order.daemon = True
        self.send_Waiting_Order.start()

    def server(self):
        print("┌───────────────────────┐")
        print("│ RCM server is opened. │")
        print("└───────────────────────┘")
        if (rf.FLAG_SERVER_CLOSED == False):
            try:
                rf.FLAG_SERVER_OPEN = True
                self.accept_Client()
            except Exception as e:
                print("Server has an error : ", e)
                rf.FLAG_SERVER_CLOSED = True
                rf.FLAG_SERVER_OPEN = False     
        else:
            print("Server Close")

    def accept_Client(self):
        try:
            self.clients = {}
            while (rf.FLAG_SERVER_CLOSED == False):
                client_socket, addr = self.server_socket.accept()
                print('accept', addr)
                deviceName = client_socket.recv(1024).decode("utf-8")
                self.add_Client(deviceName, client_socket, addr)

                # 각 클라이언트의 디바이스 명으로 각각의 recv 스레드 생성
                self.recv_thread = threading.Thread(target=self.recv, args=(client_socket, addr, deviceName))
                self.recv_thread.daemon = True
                self.recv_thread.start()
                rf.FLAG_SEND_ANGLE_DATA_TO_ROBOT = False
        except Exception as e:
            print("accept_Client : ", e)

    # 클라이언트 생존 여부 확인
    def client_Conn_Check(self):
        check_Count = 0
        while (rf.FLAG_SERVER_CLOSED == False):
            devices = self.clients.keys()
            # try:
            if devices:
                for device in devices:
                    if device == "ROBOT" and "ROBOT" not in rd.client_list:
                        rd.client_list[device] = self.client_Count
                        print("Connect Client : ", rd.client_list)
                        self.client_Count += 1
                    elif device == "ROBOT\0" and "ROBOT\0" not in rd.client_list:
                        rd.client_list[device] = self.client_Count
                        print("Connect Client : ", rd.client_list)
                        self.client_Count += 1

            if check_Count == self.check_Count:
                if len(rd.client_list) != 0:
                    print("Connect Client : ", rd.client_list)
                    rf.FLAG_CONNECT_SUCCESS = True
                else:
                    print("Not Connected")
                    rf.FLAG_CONNECT_SUCCESS = True
                check_Count = 0
            check_Count += 1

            # except Exception as e:
            #     print("client_Conn_Check : ", e)
            time.sleep(0.1)

    def send_Waiting_Order_To_Robot(self):
        print(" > Sending standby command to Kawasaki is started.\n")
        while (rf.FLAG_SERVER_CLOSED == False):
            # try:
            # print("self.motionRowNumber4",self.motionRowNumber)
            if (rf.FLAG_THREAD_SENDING_STATE == False):
                if (rf.FLAG_SEND_ANGLE_DATA_TO_ROBOT == False):
                    if 'ROBOT' in rd.client_list:
                        pass
                time.sleep(0.2)
            else:
                if (rf.FLAG_START_SENDING_JOINT_ANGLE_DATA == True):
                    while (self.repeat_Count <= self.repetition):
                        if (rf.FLAG_HOME == True):
                            rf.FLAG_HOME = False
                            break
                        elif (self.repeat_Count == self.repetition):
                            rf.FLAG_START_SENDING_JOINT_ANGLE_DATA = False
                            rf.FLAG_THREAD_SENDING_STATE = False
                            rf.FLAG_MOTION_EXECUTED = False
                            rf.FLAG_SIMULATION = False
                            self.repeat_Count = 0
                            self.cnt = 1
                            break
                        else:
                            if self.sended_Data_Number > (self.motionRowNumber - 1):
                                if rf.FLAG_ROBOT_MOTION_DONE == True:
                                    rf.FLAG_ROBOT_MOTION_DONE = False
                                    self.robot_Log_Count = 3
                                    # self.save_Log_Data_Of_Robot(self.product_name, self.product_Static_Speed, 'O')
                                    self.sended_Data_Number = 0
                                    self.repeat_Count += 1
                                    self.motion_count = 0
                                    rf.FLAG_SIMULATION = False
                                    print("1 : ")
                            elif (self.robot_number == 1 or self.robot_number == 2):  # 가와사키
                                self.JMOVE(rd.combined_Joint_Angle_Data[self.sended_Data_Number])
                                self.sended_Data_Number += 1
                            elif (self.robot_number >= 3):  # 현대로봇
                                self.MOVE(rd.combined_Joint_Angle_Data[self.sended_Data_Number])
                                self.sended_Data_Number += 1
                            elif (self.sended_Data_Number > (
                                    self.motionRowNumber - 1) and rf.FLAG_ROBOT_MOTION_DONE == False):
                                # print("4 : ")
                                pass
                            time.sleep(0.02)  # Speed that send data to robot.

    def recv_From_PLC(self, data_from_plc):
        if (rf.FLAG_CONNECT_SUCCESS == True):  # 로봇 연결 됐을 때
            if (rf.FLAG_RECV_FROM_PLC_STOP == False):

                idx = int(data_from_plc[0], 16)  # 1. product information 1Byte
                self.product_name = self.loading_booth_data.load_product_code(idx)  # old_pcode = pcode
                # self.num_per_hanger = self.loading_booth_data.load_num_per_hanger(idx)

                start_signal = int(data_from_plc[2], 16)  # 2. start point signal ###### int(self.plc_data_list[i], 16))
                self.convey_speed = int(data_from_plc[3], 16) / 100
                # print("rf.FLAG_CUT_RECEIVE : ",rf.FLAG_CUT_RECEIVE)
                if (rf.FLAG_CUT_RECEIVE == False):
                    # print("FLAG_START_SENDING_JOINT_ANGLE_DATA : ",rf.FLAG_START_SENDING_JOINT_ANGLE_DATA)
                    if (rf.FLAG_START_SENDING_JOINT_ANGLE_DATA == False):
                        if self.old_start_signal == 0 and start_signal == 1:  # 고리가 start 센서를 건드리는 순간    1 or 0
                            self.rcm_cam.file_no = self.rcm_cam.file_no + 1

                            # print("self.old_Product_Name",self.old_Product_Name)
                            timestr = datetime.datetime.now().strftime('%H:%M:%S')
                            if (self.old_Product_Name != self.product_name):
                                self.robot_Log_Count = 1
                                self.new_Product_Count = 0
                                print("\n===================================")
                                print("New product : ", self.product_name + " : " + str(timestr))
                                print("===================================\n")
                                rf.FLAG_FIRST_MOTION = True
                                self.run_robot_with_combined_data(self.convey_speed)  # 로봇 대기 모션으로 진입
                                self.new_Product_Count += 1

                            elif (self.old_Product_Name == self.product_name):
                                self.robot_Log_Count = 1
                                print("\n===================================")
                                print("Recognized product : ", self.product_name + " : " + str(timestr))
                                print("===================================\n")
                                rf.FLAG_FIRST_MOTION = False
                                self.run_robot_with_combined_data(self.convey_speed)  # 로봇 대기 모션으로 진입

                            rf.FLAG_MOTION_START = True
                            rf.FLAG_TIME_CHECK = True
                            self.time_check = time.time()
                            #########################################
                            # 함수 실행
                            self.rcm_start_time = self.rcm_sql.load_start_location(self.product_name)
                            ntS = nodeTimer4Save.nodeTimer4Save()
                            iName = 'n' + str(self.rcm_cam.file_no)
                            life = float(self.rcm_start_time)
                            ntS.set(iName, life, path, self.convey_speed)

                            self.rcm_cam.addNode(ntS)
                            self.rcm_server_signal.server_signal.emit('nt:' + iName + ' life=' + str(life) + ' start')
                            self.old_Product_Name = self.product_name
                            self.old_Product_Velocity = self.convey_speed

                        rf.FLAG_MOTION_START = False

                self.old_start_signal = start_signal

    def startRobotByPLC(self, data):
        timestr = datetime.datetime.now().strftime('%H:%M:%S')
        if (rf.FLAG_FIRST_MOTION == False):
            print("===================================")
            print(" Robot executed ")
            print("===================================\n")

        self.rcm_start_time = time.time()
        print(data + " * " + timestr + "* new_Product_Count= " + str(self.new_Product_Count))
        if (self.new_Product_Count == 1):

            rf.FLAG_START_SENDING_JOINT_ANGLE_DATA = True  # send_Waiting_Order_To_Robot에서 모션 send 시작 Flag
            rf.FLAG_MOTION_EXECUTED = True
            rf.FLAG_SEND_ANGLE_DATA_TO_ROBOT = False

            rf.FLAG_THREAD_SENDING_STATE = True
            self.new_Product_Count += 1
        else:
            try:
                self.EXECUTE()
                self.new_Product_Count += 1  # 현대로봇의 경우 생각해보기
            except Exception as e:
                print("Error occurred during Execute : {}".format(e))

    def recv(self, client, addr, deviceName):
        while (rf.FLAG_SERVER_CLOSED == False):
            try:
                recv_data = client.recv(self.max_bytes)

                ### DISCONNECTION # ========================================================================================== #
                if rf.FLAG_ROBOT_DISCONNECTED == True and deviceName == 'ROBOT':
                    rf.FLAG_ROBOT_DISCONNECTED = False
                    rf.FLAG_SEND_ANGLE_DATA_TO_ROBOT = True
                    self.old_Product_Name = ""
                    self.old_Process_Value = 0
                    self.product_Static_Speed = "7.0"
                    self.data_Reset()
                    print("Disconnected by - ", deviceName, ':', addr[0], ':', addr[1])
                    self.del_Client(deviceName)
                    client.close()
                    break

                elif rf.FLAG_ROBOT_DISCONNECTED == True and deviceName == 'ROBOT\0':
                    rf.FLAG_ROBOT_DISCONNECTED = False
                    rf.FLAG_SEND_ANGLE_DATA_TO_ROBOT = True
                    self.old_Product_Name = ""
                    self.old_Process_Value = 0
                    self.product_Static_Speed = "7.0"
                    self.data_Reset()
                    print("Disconnected by - ", deviceName, ':', addr[0], ':', addr[1])
                    self.del_Client(deviceName)
                    client.close()
                    break
                ### ROBOT # ================================================================================================== #
                if deviceName == 'ROBOT':
                    buffer = recv_data.decode()

                    if (len(buffer) == 0):
                        pass
                    else:
                        print("Received data from Kawasaki")
                        print(" >", buffer)
                        if (buffer == '1'):
                            rf.FLAG_FIRST_MOTION = False
                            print("first pass !!\n")
                        elif (buffer == "R"):
                            self.rcm_server_signal.red_alarm_signal.emit("R")

                        elif (buffer == "Y"):
                            self.rcm_server_signal.yellow_alarm_signal.emit("Y")

                        elif (buffer == "G"):
                            self.rcm_server_signal.green_alarm_signal.emit("G")
                        else:
                            self.total_end_time = time.time()
                            if (rf.FLAG_RECV_FROM_PLC_STOP == False):  # 로봇 자동 동작
                                print("a", f"{self.total_end_time - self.rcm_start_time:.5f} sec")
                                if (rf.FLAG_SIMULATION == True):
                                    self.rcm_server_signal.server_signal.emit(
                                        "Manual Cycle Time : " + f"{self.total_end_time - rd.rcm_total_start_time:.5f} Sec")
                                else:
                                    self.rcm_server_signal.server_signal.emit(
                                        "Auto Cycle Time : " + f"{self.total_end_time - self.rcm_start_time:.5f} Sec")

                            else:  # 로봇 수동 동작
                                print("b", f"{self.total_end_time - rd.rcm_total_start_time:.5f} sec")
                                self.rcm_server_signal.server_signal.emit("AAAA")

                                self.rcm_server_signal.server_signal.emit(
                                    "Manual Cycle Time : " + f"{self.total_end_time - rd.rcm_total_start_time:.5f} Sec")
                            rd.rcm_total_start_time = self.total_end_time
                            rf.FLAG_ROBOT_MOTION_DONE = True
                            if (self.new_Product_Count > 0):
                                rf.FLAG_MOTION_EXECUTED = False

                ### 현대 ROBOT # ================================================================================================== #
                elif deviceName == 'ROBOT\0':  # 단위모션 전체 모션 측정
                    buffer = recv_data.decode()
                    if (len(buffer) == 0):
                        pass
                    else:
                        print("Received data from Hyundai")
                        print(">", buffer)
                        if (buffer == '1'):
                            rf.FLAG_FIRST_MOTION = False
                            print("first pass !!\n")
                        elif (buffer[0] == "R"):
                            pass
                        elif (buffer[0] == "A"):
                            self.rcm_server_signal.red_alarm_signal.emit("R")

                        elif (buffer[0] == "Y"):
                            self.rcm_server_signal.yellow_alarm_signal.emit("Y")

                        elif (buffer[0] == "G"):
                            self.rcm_server_signal.green_alarm_signal.emit("G")
                            # self.control_green = True
                            # print("a1")
                        else:
                            self.total_end_time = time.time()
                            if (rf.FLAG_RECV_FROM_PLC_STOP == False):  # 로봇 자동 동작
                                print("a :", str(self.cnt), ":", f"{self.total_end_time - self.rcm_start_time:.5f} sec")
                                if (rf.FLAG_SIMULATION == True):

                                    self.rcm_server_signal.server_signal.emit("Manual Cycle Time" + str(
                                        self.cnt) + ":" + f"{self.total_end_time - rd.rcm_total_start_time:.5f} Sec")
                                else:
                                    self.rcm_server_signal.server_signal.emit("Auto Cycle Time" + str(
                                        self.cnt) + ":" + f"{self.total_end_time - self.rcm_start_time:.5f} Sec")

                            else:  # 로봇 수동 동작
                                print("b : ", str(self.cnt), ":",
                                      f"{self.total_end_time - rd.rcm_total_start_time:.5f} sec")
                                self.rcm_server_signal.server_signal.emit("Manual Cycle Time" + str(
                                    self.cnt) + ":" + f"{self.total_end_time - rd.rcm_total_start_time:.5f} Sec")
                            rd.rcm_total_start_time = self.total_end_time
                            rf.FLAG_ROBOT_MOTION_DONE = True
                            self.cnt += 1
                            if (self.new_Product_Count > 0):
                                rf.FLAG_MOTION_EXECUTED = False
                else:
                    buffer = recv_data.decode()
                    print("Unknown Device Name Read : {}".format(buffer))
                    print("Unknown Device Name Disconnected by - ", addr[0], ':', addr[1])
                    client.close()
                    break

            except Exception as e:
                print("Error occurred during reception : {}".format(e))
                client.close()
                self.del_Client(deviceName)
                break

    def save_Log_Data_Of_Robot(self, product_Name, product_Static_Speed, painting):
        datetime_ = str(datetime.datetime.now())
        splited_datetime = datetime_.split(' ')
        _date = splited_datetime[0]
        _time = splited_datetime[1]
        self.rcm_sql.save_Log_Data_To_DB(_date, _time, product_Name, product_Static_Speed, painting)

    def run_robot_with_combined_data(self, speed):
        self.data_Reset()
        rd.sql_data = self.rcm_sql.load_Robot_Motion_Names(0)
        if (self.product_name in rd.sql_data):
            loaded_Motion_Data = eval(self.rcm_sql.load_motion_data(self.product_name))[1]  # 2로변경
            self.data_Load_Joint_Angle_List(loaded_Motion_Data, speed)
            # self.start_time = eval(rd.rcm_sql.load_start_location(self.product_name))[1] #### start point 주는 시점
        else:
            print("There is no motion in database\nExecute default motion.\n")
            loaded_Motion_Data = eval(self.rcm_sql.load_motion_data("DEFAULT"))[1]  # 2로변경
            self.data_Load_Joint_Angle_List(loaded_Motion_Data, speed)

    def data_Load_Joint_Angle_List(self, loaded_Motion_Data, received_Speed):
        pose_list = []
        speed_list = []
        gripper_list = []
        angle_list = []
        # ===================================================================================== #
        # NOTE : 퍼시스 안성공장 1호기 로봇 엔드 체결이 4˚가량 돌아가 있어 이를 보정해주기 위한 코드
        # joint6_Revising = False
        # if (rd.curr_Pc_Ip_Adress == rd.pc_One_Ip):
        #     joint6_Revising = True
        for joint_Angle in loaded_Motion_Data:
            # if (joint6_Revising):
            #     joint_Angle[8] = round(joint_Angle[8] - 4.0, 3)
            # ===================================================================================== #

            pose_list.append(joint_Angle[3:9])
            ### mm/s # =============================================================================================== #
            speed_ = joint_Angle[9] - float(joint_Angle[9] * (float(received_Speed) / 7.0))  # 7 > 9
            speed = round(joint_Angle[9] + speed_)
            # ======================================================================================================== #
            speed_list.append(speed)
            try:
                gripper_list.append(joint_Angle[13])
            except:
                length = len(loaded_Motion_Data)
                if self.paint_Count < length - 1:
                    gripper_list.append('1')
                elif self.paint_Count == length - 1:
                    gripper_list.append('0')
                    self.paint_Count = 0
                self.paint_Count += 1

        way_To_Robot_Move = loaded_Motion_Data[0][1]
        control_type = loaded_Motion_Data[0][2]
        angle_list = rd.angle_data_protocol(pose_list, control_type)
        gripper = gripper_list
        speed = speed_list
        self.motionRowNumber = len(angle_list)
        try:
            if (self.robot_number == 1 or self.robot_number == 2):
                rd.combine_angle_data_kawasaki(way_To_Robot_Move, control_type, angle_list, gripper, speed,
                                               self.motionRowNumber)
                # print("self.motionRowNumber3",self.motionRowNumber)
            else:
                rd.combine_angle_data_hyundai(way_To_Robot_Move, control_type, angle_list, gripper, speed,
                                              self.motionRowNumber)
            if (rf.FLAG_SIMULATION == False):
                if (self.new_Product_Count == 0 and rf.FLAG_FIRST_MOTION == True):
                    length = len(rd.combined_Joint_Angle_Data)
                    if (self.robot_number == 1 or self.robot_number == 2):  # 가와사키
                        self.JMOVE(rd.combined_Joint_Angle_Data[length - 1])
                        rf.FLAG_FIRST_MOTION = False
                    else:
                        self.MOVE(rd.combined_Joint_Angle_Data[length - 1])
                        rf.FLAG_FIRST_MOTION = False
        except:
            self.Exception()

    def Exception(self):
        print("Receiving error is occurred\nExecute default motion.\n")
        self.data_Reset()
        rd.sql_data = self.rcm_sql.load_Robot_Motion_Names(0)
        loaded_Motion_Data = eval(self.rcm_sql.load_motion_data("DEFAULT"))[1]
        self.data_Load_Joint_Angle_List(loaded_Motion_Data, '7.0')

    def data_Reset(self):
        rd.combined_Joint_Angle_Data = []

    # 전 클라이언트에게 데이터 순차 전송
    def send_To_All(self, data):
        if len(self.clients) != 0:
            for client in self.clients.values():
                client.sendall(bytes(data, encoding='utf8'))

    # 로봇에게만 데이터 전송
    def send_To_kawasaki_Robot(self, datas):
        if "ROBOT" in self.clients:
            client = self.clients.get("ROBOT")
            client.sendall(bytes(datas, encoding='utf8'))
        else:
            print("Not Connect kawasaki ROBOT")

    def send_To_hyundai_Robot(self, datas):
        if "ROBOT\0" in self.clients:
            client = self.clients.get("ROBOT\0")
            client.sendall(bytes(datas, encoding='utf8'))
        else:
            print("Not Connect hyundai ROBOT")

    # 클라이언트 추가
    def add_Client(self, deviceName, client, addr):
        self.lock.acquire()
        self.clients[deviceName] = (client)
        self.lock.release()
        print("Join Client : ", deviceName)

    # 클라이언트 삭제
    def del_Client(self, deviceName):
        try:
            self.lock.acquire()
            del self.clients[deviceName]
            del rd.client_list[deviceName]
            self.client_Count -= 1
            self.lock.release()
        except Exception as e:
            print("del_Client error", e)

    ### Kawasaki command # =============================================================================================== #
    def STANDBY(self):
        if (self.robot_number == 1 or self.robot_number == 2):
            self.send_To_kawasaki_Robot('0')
        else:
            self.send_To_hyundai_Robot('WF')

    def JMOVE(self, angle_Data):
        print("Data that MAVIZ sended :", angle_Data)
        self.send_To_kawasaki_Robot(angle_Data)

    def MOVE(self, angle_Data):
        print("Data that MAVIZ sended :", angle_Data)
        self.send_To_hyundai_Robot(angle_Data)

    def EXECUTE(self):
        if (self.robot_number == 1 or self.robot_number == 2):
            print("Data that MAVIZ sended :", 'E')
            self.send_To_kawasaki_Robot('E')
        else:
            print("Data that MAVIZ sended :", 'EF')
            self.send_To_hyundai_Robot('EF')

    def EMERGENCY(self):
        if (self.robot_number == 1 or self.robot_number == 2):
            print("Data that MAVIZ sended :", 'B')
            self.send_To_kawasaki_Robot('B')
        else:
            print("Data that MAVIZ sended :", 'BF')
            self.send_To_hyundai_Robot('BF')

    def HOME(self):
        if (self.robot_number == 1 or self.robot_number == 2):
            print("Data that MAVIZ sended :", 'H')
            self.send_To_kawasaki_Robot('H')
        else:
            print("Data that MAVIZ sended :", 'HF')
            self.send_To_hyundai_Robot('HF')

    def MOVE_BACK(self):
        if (self.robot_number == 1 or self.robot_number == 2):
            print("Data that MAVIZ sended :", 'C')
            self.send_To_kawasaki_Robot('C')
        else:
            print("Data that MAVIZ sended :", 'CF')
            self.send_To_hyundai_Robot('CF')

    def PAINTING_GUN(self):
        if (self.robot_number == 1 or self.robot_number == 2):
            if (rf.FLAG_GUN_SPRAYING_ON == True):
                print("Data that MAVIZ sended :", '1')
                self.send_To_kawasaki_Robot('1')
            else:
                print("Data that MAVIZ sended :", '2')
                self.send_To_kawasaki_Robot('2')
        else:
            if (rf.FLAG_GUN_SPRAYING_ON == True):
                print("Data that MAVIZ sended :", '1')
                self.send_To_hyundai_Robot('1')
            else:
                print("Data that MAVIZ sended :", '2')
                self.send_To_hyundai_Robot('2')

    def CONVEYSPEED(self, speed):
        if (self.robot_number == 1 or self.robot_number == 2):
            if (speed == self.product_Static_Speed):
                print("Data that MAVIZ sended :", "1")
                self.send_To_kawasaki_Robot('S' + "1")
            else:
                speed_ = float(speed) / float(self.product_Static_Speed)
                speed_result = str(round(speed_, 2))
                # speed_result = str(round(100 - speed_, 2))
                print("Data that MAVIZ sended :", speed_result)
                self.send_To_kawasaki_Robot('S' + speed_result)
        else:
            if (speed == self.product_Static_Speed):
                print("Data that MAVIZ sended :", "1")
                self.send_To_hyundai_Robot('S' + "1")
            else:
                speed_ = float(speed) / float(self.product_Static_Speed)
                speed_result = str(round(speed_, 2))
                # speed_result = str(round(100 - speed_, 2))
                print("Data that MAVIZ sended :", speed_result)
                self.send_To_hyundai_Robot('S' + speed_result)
