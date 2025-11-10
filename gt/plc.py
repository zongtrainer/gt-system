#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# License: BSD
#   https://raw.github.com/splintered-reality/py_trees_ros/license/LICENSE
#
##############################################################################
# Documentation
##############################################################################

"""
Getting the most out of your battery.
"""

##############################################################################
# Imports
##############################################################################

import py_trees
import rclpy.qos
import sensor_msgs.msg as sensor_msgs

from . import subscribers

##############################################################################
# Behaviours
##############################################################################


class ToBlackboard(subscribers.ToBlackboard):

    def __init__(self,
                 topic_name: str,
                 qos_profile: rclpy.qos.QoSProfile,
                 name: str=py_trees.common.Name.AUTO_GENERATED,
                 threshold: float=40.0):
        super().__init__(name=name,
                         topic_name=topic_name,
                         topic_type=sensor_msgs.BatteryState,
                         qos_profile=qos_profile,
                         blackboard_variables={"system": None},
                         clearing_policy=py_trees.common.ClearingPolicy.NEVER
                         )
        self.blackboard.register_key(
            key="system_warning",
            access=py_trees.common.Access.WRITE
        )
        self.blackboard.plc = sensor_msgs.BatteryState()
        self.blackboard.plc.speed = 0.0
        self.blackboard.battery.power_supply_status = sensor_msgs.BatteryState.POWER_SUPPLY_STATUS_UNKNOWN  # noqa
        self.blackboard.battery_low_warning = False   # decision making
        self.threshold = threshold

    def update(self) -> py_trees.common.Status:

        self.logger.debug("%s.update()" % self.__class__.__name__)
        status = super(ToBlackboard, self).update()
        if status != py_trees.common.Status.RUNNING:
            # we got something
            if self.blackboard.battery.percentage > self.threshold + 5.0:
                self.blackboard.battery_low_warning = False
            elif self.blackboard.battery.percentage < self.threshold:
                    self.blackboard.battery_low_warning = True
                    # TODO: make this throttled
                    self.node.get_logger().error("{}: battery level is low!".format(self.name))
            # else don't do anything in between - i.e. avoid the ping pong problems

            self.feedback_message = "Battery level is low" if self.blackboard.battery_low_warning else "Battery level is ok"
        return status
