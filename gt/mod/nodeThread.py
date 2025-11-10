import rclpy

# from threading import *
from PyQt5.QtCore import Qt, pyqtSignal, QObject, QThread

from gt import trees
from gt import exceptions

class nodeThread(QThread):
    snapshotstr = pyqtSignal(str, name="snapshot")
    def __init__(self, parent=None):
        super(self.__class__, self).__init__(parent)        
        self.channel = None
        self.topic_name = None
        self.blackboard_data = True
        self.blackboard_activity = True
        self.snapshot_period = 0.1
        self.statistics = False
        self.mode = trees.WatcherMode.SNAPSHOTS
        self.tree_watcher = trees.Watcher(
                namespace_hint=None,
                topic_name=self.topic_name,
                parameters=trees.SnapshotStream.Parameters(
                    blackboard_data=self.blackboard_data,
                    blackboard_activity=self.blackboard_activity,
                    snapshot_period=self.snapshot_period
                ),
                mode=self.mode,
                statistics=self.statistics,
            )

    def setChannel (self, topic):
        self.channel = topic
        print(self.channel)

    def stop(self):        
        rclpy.shutdown()

    # main Thread 
    def run(self):
        
        try:            
            print("node thread  run ")
            self.channel = self.tree_watcher.setup(timeout_sec=5.0)
            self.snapshotstr.emit(str(self.channel))
            
        except exceptions.NotFoundError as e:
            print( "\nERROR: {}\n".format(str(e)))
            #sys.exit(1)
        # setup discovery finds duplicates
        except exceptions.MultipleFoundError as e:
            print( "\nERROR: {}\n".format(str(e)) )           
        except exceptions.TimedOutError as e:
            print("\nERROR: {}\n".format(str(e)) )
            #sys.exit(1)        
        executor = rclpy.executors.SingleThreadedExecutor()
        executor.add_node(node=self.tree_watcher.node)
        #rclpy.init(args=None)
        print("rclpy.init()")
        try:
            while True:
                if not rclpy.ok():
                    break        
                snapshot = self.tree_watcher.snapshot
                if snapshot is not None:
                    self.snapshotstr.emit(snapshot)
                else :
                    self.snapshotstr.emit("snapshot is None!!!!")
                executor.spin_once(timeout_sec=0.1)
        except KeyboardInterrupt:
            pass
        finally:
            self.tree_watcher.shutdown()
            rclpy.shutdown()