#!/usr/bin/env python3
# -*- coding: utf-8 -*-
##############################################################################
# Imports
##############################################################################

import argparse
import py_trees_ros
import rclpy
import rclpy.parameter
import sensor_msgs.msg as sensor_msgs
import sys

##############################################################################
# Class
##############################################################################


class Cam(object):

    def __init__(self):
        # node
        self.node = rclpy.create_node(
            node_name="cam",
            parameter_overrides=[
                rclpy.parameter.Parameter('streamming', rclpy.parameter.Parameter.Type.BOOL, False),
            ],
            automatically_declare_parameters_from_overrides=True
        )
        # publishers
        not_latched = False  # latched = True
        self.publishers = py_trees_ros.utilities.Publishers(
            self.node,
            [
                ('sense', "~/sense", sensor_msgs.SenseState, not_latched),
            ]
        )

        # initialisations
        self.cam = sensor_msgs.CameraInfo()

        self.timer = self.node.create_timer(
            timer_period_sec=0.2,
            callback=self.update_and_publish
        )

    def update_and_publish(self):
        # parameters
        sensing = self.node.get_parameter("sensing").value


        self.publishers.state.publish(msg=self.battery)

    def shutdown(self):
        # currently complains with:
        #  RuntimeWarning: Failed to fini publisher: rcl node implementation is invalid, at /tmp/binarydeb/ros-dashing-rcl-0.7.5/src/rcl/node.c:462
        # Q: should rlcpy.shutdown() automagically handle descruction of nodes implicitly?
        self.node.destroy_node()


def main():

    rclpy.init()  # picks up sys.argv automagically internally
    cam = Cam()
    try:
        rclpy.spin(cam.node)
    except KeyboardInterrupt:
        pass
    cam.shutdown()
    rclpy.shutdown()
