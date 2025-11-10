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

##############################################################################
# Launcher
##############################################################################
def generate_launch_description():
    return launch.LaunchDescription(
        mod.launch.generate_launch_nodes() +
        [
            launch_ros.actions.Node(
                package='gt',
                executable="t0",
                output='screen',
                emulate_tty=True,
            )
        ]
    )

##############################################################################
# Root create : main listener :구독자들..  대시보드에 표시 함.
##############################################################################
def gt_create_root() -> py_trees.behaviour.Behaviour:
    root = py_trees.composites.Parallel(
        name="Turch up System ",
        policy=py_trees.common.ParallelPolicy.SuccessOnAll(synchronise=False)
    )

    topics2bb = py_trees.composites.Sequence("Topics2BB")
    scan2bb = gt.subscribers.EventToBlackboard(
        name="Scan2BB",
        topic_name="/dashboard/scan",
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
    battery2bb = gt.battery.ToBlackboard(
        name="Battery2BB",
        topic_name="/battery/state",
        qos_profile=gt.utilities.qos_profile_unlatched(),
        threshold=20.0
    )
    tasks = py_trees.composites.Selector("Tasks")
    flash_red = behaviours.FlashLedStrip(
        name="Flash Red",
        colour="red"
    )

    # Emergency Tasks  : 비상상황 : 배터리 방전
    def check_battery_low_on_blackboard(blackboard: py_trees.blackboard.Blackboard) -> bool:
        return blackboard.battery_low_warning

    battery_emergency = py_trees.decorators.EternalGuard(
        name="Battery Low ?",
        condition=check_battery_low_on_blackboard,
        blackboard_keys={"battery_low_warning"},
        child=flash_red
    )

    # Fallback task  ::  대기 상태
    idle = py_trees.behaviours.Running(name="Idle")

    root.add_child(topics2bb)
    topics2bb.add_children([scan2bb, paint2bb, cancel2bb, battery2bb])
    root.add_child(tasks)
    tasks.add_children([battery_emergency, idle])
    return root
##############################################################################
# paint  작업
def create_paint_subtree() -> py_trees.behaviour.Behaviour:
    # behaviours 행동을 정의 하는 단계
    paint = py_trees.composites.Sequence(name="Paint")
    paint_or_die = py_trees.composites.Selector(name="Paint or Ref")
    ref = py_trees.composites.Sequence(name="Ref")
    failed_notification2 = py_trees.composites.Parallel(
        name="Notification2",
        policy=py_trees.common.ParallelPolicy.SuccessOnOne()
    )
    failed_flash_green = behaviours.FlashLedStrip(name="Flash Red", colour="red")
    failed_pause = py_trees.timers.Timer("Pause", duration=3.0)
    result_failed_to_bb = py_trees.behaviours.SetBlackboardVariable(
        name="Result2BB\n'failed'",
        variable_name='scan_result',
        variable_value='failed'
    )

    paint_or_be_cancelled = py_trees.composites.Selector("paint or Be Cancelled")
    cancelling2 = py_trees.composites.Sequence("Cancelling2?")
    is_cancel_requested = py_trees.behaviours.CheckBlackboardVariableValue(
        name="Cancel2?",
        check=py_trees.common.ComparisonExpression(
            variable="event_cancel",
            value=True,
            operator=operator.eq
        )
    )
    move_home_after_cancel = gt.actions.ActionClient(
        name="Move Home",
        action_type=py_trees_actions.MoveBase,
        action_name="move_base",
        action_goal=py_trees_actions.MoveBase.Goal(),  # noqa
        generate_feedback_message=lambda msg: "moving home"
    )
    result_cancelled_to_bb = py_trees.behaviours.SetBlackboardVariable(
        name="Result2BB\n'cancelled'",
        variable_name='scan_result',
        variable_value='cancelled'
    )
    move_out_and_paint = py_trees.composites.Sequence("Move Out and paint")
    move_base = gt.actions.ActionClient(
        name="Move Out Paint",
        action_type=py_trees_actions.MoveBase,
        action_name="move_base",
        action_goal=py_trees_actions.MoveBase.Goal(),  # noqa
        generate_feedback_message=lambda msg: "moving out"
    )
    paint_motion = py_trees.composites.Parallel(
        name="PaintMotion",
        policy=py_trees.common.ParallelPolicy.SuccessOnOne()
    )
    paint_context_switch = behaviours.ScanContext("Context Switch")
    paint_move = gt.actions.ActionClient(
        name="Rotate",
        action_type=py_trees_actions.Rotate,
        action_name="rotate",
        action_goal=py_trees_actions.Rotate.Goal(),  # noqa
        generate_feedback_message=lambda msg: "{:.2f}%%".format(msg.feedback.percentage_completed)
    )
    scan_flash_blue = behaviours.FlashLedStrip(name="Flash Blue", colour="blue")
    move_home_after_scan = gt.actions.ActionClient(
        name="Move Home",
        action_type=py_trees_actions.MoveBase,
        action_name="move_base",
        action_goal=py_trees_actions.MoveBase.Goal(),  # noqa
        generate_feedback_message=lambda msg: "moving home"
    )
    result_succeeded_to_bb = py_trees.behaviours.SetBlackboardVariable(
        name="Result2BB\n'succeeded'",
        variable_name='scan_result',
        variable_value='succeeded'
    )


    class SendResult(py_trees.behaviour.Behaviour):
        def __init__(self, name: str):
            super().__init__(name="Send Result")
            self.blackboard = self.attach_blackboard_client(name=self.name)
            self.blackboard.register_key(
                key="paint_result",
                access=py_trees.common.Access.READ
            )

        def update(self):
            print(console.green +
                  "********** Result: {} **********" +
                  console.reset
                  )
            return py_trees.common.Status.SUCCESS

    send_result = SendResult(name="Send Result")

    paint.add_children([paint_or_die, send_result])
    paint_or_die.add_children([paint_or_be_cancelled, ref])
    ref.add_children([failed_notification2, result_failed_to_bb])
    failed_notification2.add_children([failed_flash_green, failed_pause])    
    paint_or_be_cancelled.add_children([cancelling2, move_out_and_paint])
    cancelling2.add_children([is_cancel_requested, move_home_after_cancel, result_cancelled_to_bb])
    move_out_and_paint.add_children([move_base, paint_motion, move_home_after_scan, result_succeeded_to_bb])
    paint_motion.add_children([paint_context_switch, paint_move, scan_flash_blue])
    
    return paint

##############################################################################
# 
##############################################################################
# # 다이나믹하게 생성된 scan 작업
def create_scan_subtree() -> py_trees.behaviour.Behaviour:
    # behaviours 행동을 정의 하는 단계
    scan = py_trees.composites.Sequence(name="Scan")
    scan_or_die = py_trees.composites.Selector(name="Scan or Die")
    die = py_trees.composites.Sequence(name="Die")
    failed_notification = py_trees.composites.Parallel(
        name="Notification",
        policy=py_trees.common.ParallelPolicy.SuccessOnOne()
    )
    failed_flash_green = behaviours.FlashLedStrip(name="Flash Red", colour="red")
    failed_pause = py_trees.timers.Timer("Pause", duration=3.0)
    result_failed_to_bb = py_trees.behaviours.SetBlackboardVariable(
        name="Result2BB\n'failed'",
        variable_name='scan_result',
        variable_value='failed'
    )
    ere_we_go = py_trees.composites.Sequence(name="Ere we Go")
    undock = gt.actions.ActionClient(
        name="UnDock",
        action_type=py_trees_actions.Dock,
        action_name="dock",
        action_goal=py_trees_actions.Dock.Goal(dock=False),  # noqa
        generate_feedback_message=lambda msg: "undocking"
    )
    scan_or_be_cancelled = py_trees.composites.Selector("Scan or Be Cancelled")
    cancelling = py_trees.composites.Sequence("Cancelling?")
    is_cancel_requested = py_trees.behaviours.CheckBlackboardVariableValue(
        name="Cancel?",
        check=py_trees.common.ComparisonExpression(
            variable="event_cancel_button",
            value=True,
            operator=operator.eq
        )
    )
    move_home_after_cancel = gt.actions.ActionClient(
        name="Move Home",
        action_type=py_trees_actions.MoveBase,
        action_name="move_base",
        action_goal=py_trees_actions.MoveBase.Goal(),  # noqa
        generate_feedback_message=lambda msg: "moving home"
    )
    result_cancelled_to_bb = py_trees.behaviours.SetBlackboardVariable(
        name="Result2BB\n'cancelled'",
        variable_name='scan_result',
        variable_value='cancelled'
    )
    move_out_and_scan = py_trees.composites.Sequence("Move Out and Scan")
    move_base = gt.actions.ActionClient(
        name="Move Out",
        action_type=py_trees_actions.MoveBase,
        action_name="move_base",
        action_goal=py_trees_actions.MoveBase.Goal(),  # noqa
        generate_feedback_message=lambda msg: "moving out"
    )
    scanning = py_trees.composites.Parallel(
        name="Scanning",
        policy=py_trees.common.ParallelPolicy.SuccessOnOne()
    )
    scan_context_switch = behaviours.ScanContext("Context Switch")
    scan_rotate = gt.actions.ActionClient(
        name="Rotate",
        action_type=py_trees_actions.Rotate,
        action_name="rotate",
        action_goal=py_trees_actions.Rotate.Goal(),  # noqa
        generate_feedback_message=lambda msg: "{:.2f}%%".format(msg.feedback.percentage_completed)
    )
    scan_flash_blue = behaviours.FlashLedStrip(name="Flash Blue", colour="blue")
    move_home_after_scan = gt.actions.ActionClient(
        name="Move Home",
        action_type=py_trees_actions.MoveBase,
        action_name="move_base",
        action_goal=py_trees_actions.MoveBase.Goal(),  # noqa
        generate_feedback_message=lambda msg: "moving home"
    )
    result_succeeded_to_bb = py_trees.behaviours.SetBlackboardVariable(
        name="Result2BB\n'succeeded'",
        variable_name='scan_result',
        variable_value='succeeded'
    )
    celebrate = py_trees.composites.Parallel(
        name="Celebrate",
        policy=py_trees.common.ParallelPolicy.SuccessOnOne()
    )
    celebrate_flash_green = behaviours.FlashLedStrip(name="Flash Green", colour="green")
    celebrate_pause = py_trees.timers.Timer("Pause", duration=3.0)
    dock = gt.actions.ActionClient(
        name="Dock",
        action_type=py_trees_actions.Dock,
        action_name="dock",
        action_goal=py_trees_actions.Dock.Goal(dock=True),  # noqa
        generate_feedback_message=lambda msg: "docking"
    )

    class SendResult(py_trees.behaviour.Behaviour):
        def __init__(self, name: str):
            super().__init__(name="Send Result")
            self.blackboard = self.attach_blackboard_client(name=self.name)
            self.blackboard.register_key(
                key="scan_result",
                access=py_trees.common.Access.READ
            )

        def update(self):
            print(console.green +
                  "********** Result: {} **********".format(self.blackboard.scan_result) +
                  console.reset
                  )
            return py_trees.common.Status.SUCCESS

    send_result = SendResult(name="Send Result")

    scan.add_children([scan_or_die, send_result])
    scan_or_die.add_children([ere_we_go, die])
    die.add_children([failed_notification, result_failed_to_bb])
    failed_notification.add_children([failed_flash_green, failed_pause])
    ere_we_go.add_children([undock, scan_or_be_cancelled, dock, celebrate])
    scan_or_be_cancelled.add_children([cancelling, move_out_and_scan])
    cancelling.add_children([is_cancel_requested, move_home_after_cancel, result_cancelled_to_bb])
    move_out_and_scan.add_children([move_base, scanning, move_home_after_scan, result_succeeded_to_bb])
    scanning.add_children([scan_context_switch, scan_rotate, scan_flash_blue])
    celebrate.add_children([celebrate_flash_green, celebrate_pause])
    return scan

##############################################################################
# 

class DynamicApplicationTree(gt.trees.BehaviourTree):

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
        self._job_subscriber = self.node.create_subscription(
            msg_type=std_msgs.Empty,
            topic="/dashboard/scan",
            callback=self.receive_incoming_job,
            qos_profile= utilities.qos_profile_unlatched()
        )
        self._job_subscriber2 = self.node.create_subscription(
            msg_type=std_msgs.Empty,
            topic="/dashboard/paint",
            callback=self.receive_paint_job,
            qos_profile= utilities.qos_profile_unlatched()
        )
    def receive_paint_job(self, msg: std_msgs.Empty):
        if self.busy():
            self.node.get_logger().warning("rejecting new job, last job is still active")
        else:
            paint_subtree = create_paint_subtree()
            try:
                py_trees.trees.setup(
                    root=paint_subtree,
                    node=self.node
                )
            except Exception as e:
                console.logerror(console.red + "failed to setup the scan subtree, aborting [{}]".format(str(e)) + console.reset)
                sys.exit(1)
            self.insert_subtree(paint_subtree, self.priorities.id, 1)
            self.node.get_logger().info("inserted job paint_subtree")          
    # 작업 할당  stdmsg에 명령을 받아서 분기 해야 함.
    def receive_incoming_job(self, msg: std_msgs.Empty):
        if self.busy():
            self.node.get_logger().warning("rejecting new job, last job is still active")
        else:
            scan_subtree = create_scan_subtree()           
            try:
                py_trees.trees.setup(
                    root=scan_subtree,
                    node=self.node
                )
            except Exception as e:
                console.logerror(console.red + "failed to setup the scan subtree, aborting [{}]".format(str(e)) + console.reset)
                sys.exit(1)
            self.insert_subtree(scan_subtree, self.priorities.id, 1)
            self.node.get_logger().info("inserted job subtree")
    # 현재 작업상황 보고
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
        """
        하위트리에는 '비상상황',"대기상태" 는 필수이고 실제 작업상태가 필요 하므로
        숫자는 3이다. 따라서 작업상태가 있다는 건은 작업이 진행중이다. 
        Returns:
            :obj:`bool`: whether it is busy with a job subtree or not
        """
        return len(self.priorities.children) == 3

    @property
    def priorities(self) -> py_trees.composites.Selector:
        """
        Returns the composite (:class:`~py_trees.composites.Selector`) that is
        home to the prioritised list of tasks.
        """
        return self.root.children[-1]


def main():
    """
    일반형 메인  root tree
    """
    rclpy.init(args=None)
    tree = DynamicApplicationTree()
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
