##############################################################################
# Imports
##############################################################################

import py_trees
from gt import utilities
import rcl_interfaces.msg as rcl_msgs
import rcl_interfaces.srv as rcl_srvs
import rclpy
import std_msgs.msg as std_msgs

##############################################################################
# Behaviours
##############################################################################

class FlashLedStrip(py_trees.behaviour.Behaviour):
    def __init__(
            self,
            name: str,
            topic_name: str="/led_strip/command",
            colour: str="red"
    ):
        super(FlashLedStrip, self).__init__(name=name)
        self.topic_name = topic_name
        self.colour = colour

    def setup(self, **kwargs):
        self.logger.debug("{}.setup()".format(self.qualified_name))
        try:
            self.node = kwargs['node']
        except KeyError as e:
            error_message = "didn't find 'node' in setup's kwargs [{}][{}]".format(self.qualified_name)
            raise KeyError(error_message) from e  # 'direct cause' traceability

        self.publisher = self.node.create_publisher(
            msg_type=std_msgs.String,
            topic=self.topic_name,
            qos_profile= utilities.qos_profile_latched()
        )
        self.feedback_message = "publisher created"

    def update(self) -> py_trees.common.Status:
        self.logger.debug("%s.update()" % self.__class__.__name__)
        self.publisher.publish(std_msgs.String(data=self.colour))
        self.feedback_message = "flashing {0}".format(self.colour)
        return py_trees.common.Status.RUNNING

    def terminate(self, new_status: py_trees.common.Status):
        self.logger.debug(
            "{}.terminate({})".format(
                self.qualified_name,
                "{}->{}".format(self.status, new_status) if self.status != new_status else "{}".format(new_status)
            )
        )
        self.publisher.publish(std_msgs.String(data=""))
        self.feedback_message = "cleared"


class ScanContext(py_trees.behaviour.Behaviour):
    def __init__(self, name):
        super().__init__(name=name)
        self.cached_context = None

    def setup(self, **kwargs):
        self.logger.debug("%s.setup()" % self.__class__.__name__)
        # ros2 node
        try:
            self.node = kwargs['node']
        except KeyError as e:
            error_message = "didn't find 'node' in setup's kwargs [{}][{}]".format(self.qualified_name)
            raise KeyError(error_message) from e  # 'direct cause' traceability

        # parameter service clients
        self.parameter_clients = {
            'get_safety_sensors': self.node.create_client(
                rcl_srvs.GetParameters,
                '/safety_sensors/get_parameters'
            ),
            'set_safety_sensors': self.node.create_client(
                rcl_srvs.SetParameters,
                '/safety_sensors/set_parameters'
            )
        }
        for name, client in self.parameter_clients.items():
            if not client.wait_for_service(timeout_sec=3.0):
                raise RuntimeError("client timed out waiting for server [{}]".format(name))
    # 초기화 : 재설정 하고 set/get 매개변수를 호출함.  dead lock을 방지함.
    def initialise(self):
        self.logger.debug("%s.initialise()" % self.__class__.__name__)
        self.cached_context = None  # 유지하고 있던 상태정보 클리어
        # kickstart get/set parameter chain
        self._send_get_parameter_request()
    # 초기화 이후 상태변경
    def update(self) -> py_trees.common.Status:
        self.logger.debug("%s.update()" % self.__class__.__name__)
        all_done = False

        # wait for get_parameter to return
        if self.cached_context is None:
            if self._process_get_parameter_response():
                self._send_set_parameter_request(value=True)
            return py_trees.common.Status.RUNNING

        # wait for set parameter to return  : 안끝났으면 진행중 표시
        if not all_done:
            if self._process_set_parameter_response():
                all_done = True
            return py_trees.common.Status.RUNNING

        # just spin around, wait for an interrupt to trigger terminate
        return py_trees.common.Status.RUNNING

    def terminate(self, new_status: py_trees.common.Status):
        self.logger.debug("%s.terminate(%s)" % (self.__class__.__name__, "%s->%s" % (self.status, new_status) if self.status != new_status else "%s" % new_status))
        if (
            new_status == py_trees.common.Status.INVALID and
            self.cached_context is not None
           ):
            self._send_set_parameter_request(value=self.cached_context)
            # don't worry about the response, no chance to catch it anyway

    def _send_get_parameter_request(self):
        request = rcl_srvs.GetParameters.Request()  # noqa
        request.names.append("enabled")
        self.get_parameter_future = self.parameter_clients['get_safety_sensors'].call_async(request)

    def _process_get_parameter_response(self) -> bool:
        if not self.get_parameter_future.done():
            return False
        if self.get_parameter_future.result() is None:
            self.feedback_message = "failed to retrieve the safety sensors context"
            self.node.get_logger().error(self.feedback_message)
            # self.node.get_logger().info('Service call failed %r' % (future.exception(),))
            raise RuntimeError(self.feedback_message)
        if len(self.get_parameter_future.result().values) > 1:
            self.feedback_message = "expected one parameter value, got multiple [{}]".format("/safety_sensors/enabled")
            raise RuntimeError(self.feedback_message)
        value = self.get_parameter_future.result().values[0]
        if value.type != rcl_msgs.ParameterType.PARAMETER_BOOL:  # noqa
            self.feedback_message = "expected parameter type bool, got [{}]{}]".format(value.type, "/safety_sensors/enabled")
            self.node.get_logger().error(self.feedback_message)
            raise RuntimeError(self.feedback_message)
        self.cached_context = value.bool_value
        return True

    def _send_set_parameter_request(self, value: bool):
        request = rcl_srvs.SetParameters.Request()  # noqa
        parameter = rcl_msgs.Parameter()
        parameter.name = "enabled"
        parameter.value.type = rcl_msgs.ParameterType.PARAMETER_BOOL  # noqa
        parameter.value.bool_value = value
        request.parameters.append(parameter)
        self.set_parameter_future = self.parameter_clients['set_safety_sensors'].call_async(request)

    def _process_set_parameter_response(self) -> bool:
        if not self.get_parameter_future.done():
            return False
        if self.set_parameter_future.result() is not None:
            self.feedback_message = "reconfigured the safety sensors context"
        else:
            self.feedback_message = "failed to reconfigure the safety sensors context"
            self.node.get_logger().error(self.feedback_message)
            # self.node.get_logger().info('service call failed %r' % (future.exception(),))
        return True
