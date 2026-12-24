"""Audio device hotplug detection library.

Detects when audio devices are added, removed, or changed on
Windows, macOS, and Linux. Provides a simple callback-based API
with debouncing to prevent event storms. On macOS, it can also add an
input that hears what the computer plays.
"""

from ._base import AudioDeviceMonitor
from .loopback import add_loopback
from .monitor import create_monitor

__version__ = "0.3.0"  # x-release-please-version
__all__ = ["add_loopback", "create_monitor", "AudioDeviceMonitor"]
