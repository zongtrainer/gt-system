class RcmData():
    robot_number = 0
    combined_Joint_Angle_Data = []
    client_list = {}
    robot_motions = {}
    rcm_start_time = 0
    rcm_total_start_time = 0
    #convey_speed = "7.0"
    sql_data = []
    #pc_One_Ip = "192.168.0.101"
    #curr_Pc_Ip_Adress = ""
    rcm_product_Name = ""
    
    # def data_Set_Motion_Length_Protocol(length):
    #     if (len(length) == 1):
    #         Length = '0' + length
    #     else:
    #         Length = length
    #     return Length

    def angle_data_protocol(angle_List, control_type):
        converted_Angle_To_Kawasaki_Protocol = []
        for angle in angle_List:
            if (control_type):
                converted_Angle_To_Kawasaki_Protocol.append(RcmData.angle_data_float_to_string(angle, 1))
            else:
                converted_Angle_To_Kawasaki_Protocol.append(RcmData.angle_data_float_to_string(angle, 0))

        return converted_Angle_To_Kawasaki_Protocol

    def angle_data_float_to_string(angles_List_Deg_Float, control_type):
        angle_List_Deg_Str = []
        if(control_type):
            for angle_List_Deg_Float in angles_List_Deg_Float:  # Round off from third decimal places to discard the negligible
                angle_List_Deg_Float = round(angle_List_Deg_Float, 2)

                if (angle_List_Deg_Float == 0):  # If rounded result is 0, It returns string as +000.000 that is fixed.
                    angle_List_Deg_Float = "+0000.00"

                elif angle_List_Deg_Float > 0:  # If rounded result is positive number
                    if angle_List_Deg_Float >= 1000:
                        angle_List_Deg_Float = "+" + str(angle_List_Deg_Float)
                    elif angle_List_Deg_Float >= 100:
                        angle_List_Deg_Float = "+0" + str(angle_List_Deg_Float)
                    elif angle_List_Deg_Float >= 10:
                        angle_List_Deg_Float = "+00" + str(angle_List_Deg_Float)
                    else:
                        angle_List_Deg_Float = "+000" + str(angle_List_Deg_Float)

                else:  # If rounded result is negative number
                    angle_List_Deg_Float = angle_List_Deg_Float * -1
                    if angle_List_Deg_Float >= 1000:
                        angle_List_Deg_Float = "-" + str(angle_List_Deg_Float)
                    elif angle_List_Deg_Float >= 100:
                        angle_List_Deg_Float = "-0" + str(angle_List_Deg_Float)
                    elif angle_List_Deg_Float >= 10:
                        angle_List_Deg_Float = "-00" + str(angle_List_Deg_Float)
                    else:
                        angle_List_Deg_Float = "-000" + str(angle_List_Deg_Float)

                splited_Angle_Data_By_Point = angle_List_Deg_Float.split(".")[1]  # If the number below zero is 0 or 00, add 0 after that.
                if len(splited_Angle_Data_By_Point) == 1:
                    angle_List_Deg_Float = angle_List_Deg_Float + "0"
                angle_List_Deg_Str.append(angle_List_Deg_Float)

        else:
            for angle_List_Deg_Float in angles_List_Deg_Float:          # Round off from third decimal places to discard the negligible
                angle_List_Deg_Float = round(angle_List_Deg_Float, 3)

                if (angle_List_Deg_Float == 0):                         # If rounded result is 0, It returns string as +000.000 that is fixed.
                    angle_List_Deg_Float = "+000.000"

                elif angle_List_Deg_Float > 0:                          # If rounded result is positive number
                    if angle_List_Deg_Float >= 100:
                        angle_List_Deg_Float = "+" + str(angle_List_Deg_Float)
                    elif angle_List_Deg_Float >= 10:
                        angle_List_Deg_Float = "+0" + str(angle_List_Deg_Float)
                    else:
                        angle_List_Deg_Float = "+00" + str(angle_List_Deg_Float)

                else:                                                   # If rounded result is negative number
                    angle_List_Deg_Float = angle_List_Deg_Float * -1
                    if angle_List_Deg_Float >= 100:
                        angle_List_Deg_Float = "-" + str(angle_List_Deg_Float)
                    elif angle_List_Deg_Float >= 10:
                        angle_List_Deg_Float = "-0" + str(angle_List_Deg_Float)
                    else:
                        angle_List_Deg_Float = "-00" + str(angle_List_Deg_Float)

                splited_Angle_Data_By_Point = angle_List_Deg_Float.split(".")[1] # If the number below zero is 0 or 00, add 0 after that.
                if len(splited_Angle_Data_By_Point) == 1:
                    angle_List_Deg_Float = angle_List_Deg_Float + "00"
                elif len(splited_Angle_Data_By_Point) == 2:
                    angle_List_Deg_Float = angle_List_Deg_Float + "0"
                angle_List_Deg_Str.append(angle_List_Deg_Float)

        return angle_List_Deg_Str

    def calculate_robot_speed(robot_Speed):
        speed = str(robot_Speed)
        if (robot_Speed < 10):
            speed = "000" + str(robot_Speed)
        elif (robot_Speed < 100):
            speed = "00" + str(robot_Speed)
        elif (robot_Speed < 1000):
            speed = "0" + str(robot_Speed)
        else:
            speed = str(robot_Speed)

        return speed

    def combine_angle_data_kawasaki(moving_cmd, control_type, data_list, gripper, speed, length):
        RcmData.combined_Joint_Angle_Data = []
        number = 0
        #length = len(angle_data)
        for data in data_list:
            pose_data = "R"
            if (moving_cmd):
                if (number == 0 or number == length - 1):
                    pose_data += 'J'
                else:
                    pose_data += 'L'
            else:
                pose_data += 'J'

            if (control_type):
                pose_data += 'I'
            else:
                pose_data += 'F'

            pose_data += ''.join(data)
            
            if (number == length - 1):
                gripper = '0'
            else:
                gripper = '1'

            converted_Robot_Speed = RcmData.calculate_robot_speed(speed[number])
            pose_data += (gripper + converted_Robot_Speed) # str(gripper[number])
            RcmData.combined_Joint_Angle_Data.append(pose_data)
            number += 1

    def combine_angle_data_hyundai(moving_cmd, control_type, data_list, gripper, speed, length):
        RcmData.combined_Joint_Angle_Data = []
        number = 0
        #length = len(angle_data)
        for data in data_list:
            pose_data = "R"
            if (moving_cmd):
                if (number == 0 or number == length - 1):
                    pose_data += 'P'
                else:
                    pose_data += 'L'
            else:
                pose_data += 'P'

            if (control_type):
                pose_data += 'I'
            else:
                pose_data += 'F'

            pose_data += ''.join(data)
            converted_Robot_Speed = RcmData.calculate_robot_speed(speed[number])

            if (number == length - 1):
                gripper = '0'
                motion_status = "E" # 58개
            else:
                gripper = '1'
                motion_status = "P"
            pose_data += (gripper + converted_Robot_Speed + motion_status + "F") # 58개
            #pose_data += (gripper + converted_Robot_Speed + "F") # 57개
            RcmData.combined_Joint_Angle_Data.append(pose_data)
            number += 1
# ==================================================================================================================== #