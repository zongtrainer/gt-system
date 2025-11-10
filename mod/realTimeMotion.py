class realTimeMotion:
    def __init__(self):
        self.motion_lists = {}

    def add_motion_list(self, key, motion_list):
        self.motion_lists[key] = motion_list

    def get_motion_list(self, key):
        if key in self.motion_lists:
            return self.motion_lists[key]
        else:
            return None
        
  
    def setRealTimeMotion(self, p, c):
        print('setRealTimeMotion')
        # db에서 모션을 찾아 와야 한다. 그런데 문제는 모션이 품종마다 다르다는 것이다.
        