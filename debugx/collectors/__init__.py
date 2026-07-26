"""Registry mapping collector names to their implementation classes.

:data:`ALL_COLLECTORS` defines both the set of collectors that exist and
the order they are instantiated in (execution itself is concurrent, so
order here only affects deterministic tie-breaks / display order).
"""

from __future__ import annotations

from debugx.collectors.cpu import CPUCollector
from debugx.collectors.disk import DiskCollector
from debugx.collectors.docker import DockerCollector
from debugx.collectors.environment import EnvironmentCollector
from debugx.collectors.exception import ExceptionCollector
from debugx.collectors.git import GitCollector
from debugx.collectors.kubernetes import KubernetesCollector
from debugx.collectors.logs import LogsCollector
from debugx.collectors.memory import MemoryCollector
from debugx.collectors.modules import ModulesCollector
from debugx.collectors.network import NetworkCollector
from debugx.collectors.operating_system import OperatingSystemCollector
from debugx.collectors.packages import PackagesCollector
from debugx.collectors.ports import PortsCollector
from debugx.collectors.processes import ProcessesCollector
from debugx.collectors.project import ProjectCollector
from debugx.collectors.python_info import PythonInfoCollector
from debugx.collectors.runtime import RuntimeCollector
from debugx.collectors.stacktrace import StacktraceCollector
from debugx.collectors.threads import ThreadsCollector
from debugx.core.collector import Collector

ALL_COLLECTORS: tuple[type[Collector], ...] = (
    PythonInfoCollector,
    OperatingSystemCollector,
    PackagesCollector,
    CPUCollector,
    MemoryCollector,
    DiskCollector,
    RuntimeCollector,
    ThreadsCollector,
    ModulesCollector,
    EnvironmentCollector,
    GitCollector,
    DockerCollector,
    KubernetesCollector,
    NetworkCollector,
    PortsCollector,
    ProcessesCollector,
    ProjectCollector,
    LogsCollector,
    StacktraceCollector,
    ExceptionCollector,
)

__all__ = ["ALL_COLLECTORS"]
