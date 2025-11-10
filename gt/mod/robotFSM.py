#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import time

class robotFSM(object):
    def __init__(self, name):
        self.myName = name
        self.state = 0
        self.runningTime = time.time() 
        self.motionCount  = 0
        self.life = 0
        self.count = ''

    def idle(self):
        self.state = 0
        self.runningTime = time.time() 
    
    def finishAndTime(self, data):
        read_count = int(data)
        if self.state  > 1 : # record mode
            if read_count == self.motionCount :
                self.state = 0
                retMsg = " record ok "
            else :
                self.state = 3  #retry mode
                retMsg = "Error :"+ str(read_count) + "-" + str(self.motionCount)
        elif self.state == 1:
            retMsg = " run"
            self.state = 0
        else :
            retMsg = " what"
            self.state = 0
        return self.getAge(), retMsg
    
    def getAge(self):
        return round(time.time() - self.runningTime,2)
    
    def running(self, life, count):
        self.state = 1 
        self.runningTime = time.time() 
        self.life = life
        self.count = count

    def am_I_idle(self):
        if self.state == 0 :
            return True
        else :
            return False
    
    def am_I_running(self):
        if self.state == 1 :
            return True
        else :
            return False
    def am_I_Recording(self):
        if self.state == 2 :
            return True
        else :
            return False
    def am_I_Error(self):
        if self.state == -1 :
            return True
        else :
            return False        
    def motionRecording(self,count):
        self.state = 2
        self.motionCount = count
        self.runningTime = time.time() 
        self.life = round( (count * 0.4) +1)
        
    def error(self):
        self.state = -1
        #self.runningTime = time.time() 
        #self.life = 0
        
    
    def timeToDie(self):
        if self.state == 0:
            return False
        age = self.getAge()
        #print("age="+str(age) + " life="+str(self.life) +" "+ self.myState())  
        if self.getAge() > self.life :
            print("age="+str(age) + " life="+str(self.life) +" "+ self.myState())
            return True
        else :
            return False

    def isSpeedChangeTime(self, hangerState):
        if self.state == 0 :
            return True
        else :
            return False
    
    def myState(self):
        if self.state == 1 :
            return "running"
        elif self.state == 2 :
            return "recording"
        elif self.state == 0 :
            return "Idlening"
        else :
            return str(self.state)





