#!/usr/bin/env python3
# -*- coding: utf-8 -*-

##############################################################################
# Imports
##############################################################################
import operator
import sys

import launch
import launch_ros
import py_trees
import gt.trees
from gt import utilities
import py_trees.console as console
import py_trees_ros_interfaces.action as py_trees_actions  # noqa
import py_trees_ros_interfaces.srv as py_trees_srvs  # noqa
import rclpy
import std_msgs.msg as std_msgs

from . import behaviours
from . import mod
import typing

##############################################################################
# Launcher
##############################################################################

def generate_launch_nodes() -> typing.List[launch_ros.actions.Node]:
    """
    Generate an action node for launch.

    Returns:
        a list of the mod robot ros nodes as actions for launch
   
        
        
    """
    launch_nodes = []
    launch_nodes.append(
        launch_ros.actions.Node(
            package='gt',
            name='fursysCM',
            executable='n-fursysCM',
            output='screen',
            emulate_tty=True,
        )
    )        
    launch_nodes.append(
        launch_ros.actions.Node(
            package='gt',
            name='PLC',
            executable='n-PLC',
            output='screen',
            emulate_tty=True,
        )
    )
    launch_nodes.append(
        launch_ros.actions.Node(
            package='gt',
            name='R_KA1',
            executable='n-robotM',
            output='screen',
            emulate_tty=True,
            arguments='1'
        )
    )
    launch_nodes.append(
        launch_ros.actions.Node(
            package='gt',
            name='R_KA2',
            executable='n-robotM',
            output='screen',
            emulate_tty=True,
            arguments='2'
        )
    )
    launch_nodes.append(
        launch_ros.actions.Node(
            package='gt',
            name='R_WW1',
            executable='n-robotM',
            output='screen',
            emulate_tty=True,
            arguments='3'
        )
    )
    launch_nodes.append(
        launch_ros.actions.Node(
            package='gt',
            name='R_WW2',
            executable='n-robotM',
            output='screen',
            emulate_tty=True,
            arguments='4'
        )
    )    
    launch_nodes.append(
        launch_ros.actions.Node(
            package='gt',
            name='R_TS1',
            executable='n-robotM',
            output='screen',
            emulate_tty=True,
            arguments='5'
        )
    )    
    launch_nodes.append(
        launch_ros.actions.Node(
            package='gt',
            name='R_TS2',
            executable='n-robotM',
            output='screen',
            emulate_tty=True,
            arguments='6'
        )
    )    
             
    launch_nodes.append(
        launch.actions.LogInfo(msg=["Will be good result!!!!!!!!!! MagentaRobotics INC"])
    )
    return launch_nodes

def generate_launch_description():
    return launch.LaunchDescription(
        generate_launch_nodes()
        #+
        #[
        #    launch_ros.actions.Node(
        #        package='gt',
        #        executable="t0",
        #        output='screen',
        #        emulate_tty=True,
        #    )
        #]
    )

##############################################################################
# Root create : main listener :구독자들..  대시보드에 표시 함.
##############################################################################
def gt_create_root() -> py_trees.behaviour.Behaviour:
    root = py_trees.composites.Parallel(
        name="Genta for Wall Paint",
        policy=py_trees.common.ParallelPolicy.SuccessOnAll(synchronise=False)
    )

    topics2bb = py_trees.composites.Sequence("Topics2BB")
    conveyor2bb = gt.subscribers.EventToBlackboard(
        name="PLC2BB",
        topic_name="/dashboard/conveyor",
        qos_profile=gt.utilities.qos_profile_unlatched(),
        variable_name="event_scan_button"
    )
    paint2bb = gt.subscribers.EventToBlackboard(
        name="Paint2BB",
        topic_name="/dashboard/paint",
        qos_profile=gt.utilities.qos_profile_unlatched(),
        variable_name="event_paint_button"
    )    
    cancel2bb = gt.subscribers.EventToBlackboard(
        name="Cancel2BB",
        topic_name="/dashboard/cancel",
        qos_profile=gt.utilities.qos_profile_unlatched(),
        variable_name="event_cancel_button"
    )
    system2bb = gt.battery.ToBlackboard(
        name="conveyor2BB",
        topic_name="/conveyor/state",
        qos_profile=gt.utilities.qos_profile_unlatched(),
        threshold=20.0
    )
    tasks = py_trees.composites.Selector("Tasks")
    flash_red = behaviours.FlashLedStrip(
        name="Flash Red",
        colour="red"
    )

    # Emergency Tasks  : 비상상황 : 배터리 방전
    def check_system_blackboard(blackboard: py_trees.blackboard.Blackboard) -> bool:
        return blackboard.battery_low_warning

    system_emergency = py_trees.decorators.EternalGuard(
        name="system error ?",
        condition=check_system_blackboard,
        blackboard_keys={"system_warning"},
        child=flash_red
    )

    # Fallback task  ::  대기 상태
    idle = py_trees.behaviours.Running(name="Idle")

    root.add_child(topics2bb)
    topics2bb.add_children([conveyor2bb, paint2bb, cancel2bb, system2bb])
    root.add_child(tasks)
    tasks.add_children([system_emergency, idle])
    return root


class FursysApplicationTree(gt.trees.BehaviourTree):

    def __init__(self):
        super().__init__(
            root=gt_create_root(),
            unicode_tree_debug=False
        )
        self.add_post_tick_handler(
            self.prune_application_subtree_if_done
        )

    def setup(self, timeout: float):
        super().setup(timeout=timeout)
        self._report_service = self.node.create_service(
            srv_type=py_trees_srvs.StatusReport,
            srv_name="~/report",
            callback=self.deliver_status_report,
            qos_profile=rclpy.qos.qos_profile_services_default
        )

        self._job_subscriber2 = self.node.create_subscription(
            msg_type=std_msgs.Empty,
            topic="/dashboard/paint",
            callback=self.receive_paint_job,
            qos_profile= utilities.qos_profile_unlatched()
        )

    def receive_paint_job(self):
        print('receive_incoming_job')

    def deliver_status_report(
            self,
            unused_request: py_trees_srvs.StatusReport.Request,  # noqa
            response: py_trees_srvs.StatusReport.Response  # noqa
         ):
        # last result value or none
        last_result = self.blackboard_exchange.blackboard.get(name="scan_result")
        if self.busy():
            response.report = "executing"
        elif self.root.tip().has_parent_with_name("Battery Emergency"):
            response.report = "battery [last result: {}]".format(last_result)
        else:
            response.report = "idle ----[last result: {}]".format(last_result)
        return response
    # 가지치기 작업 : 작업이 완료되었거나 중단된 경우 tree를 삭제 한다.
    def prune_application_subtree_if_done(self, tree):
        if self.busy():
            job = self.priorities.children[-2]
            # finished
            if job.status == py_trees.common.Status.SUCCESS or job.status == py_trees.common.Status.FAILURE:
                self.node.get_logger().info("{0}: finished [{1}]".format(job.name, job.status))
                for node in job.iterate():
                    node.shutdown()
                tree.prune_subtree(job.id)

    def busy(self):

        return len(self.priorities.children) == 2

    @property
    def priorities(self) -> py_trees.composites.Selector:
        return self.root.children[-1]


def main():

    rclpy.init(args=None)
    tree = FursysApplicationTree()
    try:
        tree.setup(timeout=10)
    except gt.exceptions.TimedOutError as e:
        console.logerror(console.red + "failed to setup the tree, aborting [{}]".format(str(e)) + console.reset)
        tree.shutdown()
        rclpy.shutdown()
        sys.exit(1)
    except KeyboardInterrupt:
        # not a warning, nor error, usually a user-initiated shutdown
        console.logerror("tree setup interrupted")
        tree.shutdown()
        rclpy.shutdown()
        sys.exit(1)

    tree.tick_tock(period_ms=1000.0)

    try:
        rclpy.spin(tree.node)
    except KeyboardInterrupt:
        pass

    tree.shutdown()
    rclpy.shutdown()
    print("fursys main")
