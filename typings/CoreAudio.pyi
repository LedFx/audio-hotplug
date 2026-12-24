"""The CoreAudio listener, device and tap APIs used by this project (PyObjC's C bridge).

Reference: test_audiohardware.py, test_audiohardwaretapping.py and
test_catapdescription.py in pyobjc-framework-CoreAudio/PyObjCTest
in https://github.com/ronaldoussoren/pyobjc.
"""

from collections.abc import Callable, Mapping, Sequence
from typing import Protocol

class AudioObjectPropertyAddress:
    mSelector: int
    mScope: int
    mElement: int
    def __init__(self, mSelector: int, mScope: int, mElement: int) -> None: ...

# The opaque callback arguments are never dereferenced by this package.
AudioObjectPropertyListenerProc = Callable[[int, int, object, object], int]
kAudioHardwarePropertyDevices: int
kAudioObjectPropertyElementMaster: int
kAudioObjectPropertyScopeGlobal: int
kAudioObjectSystemObject: int

def AudioObjectAddPropertyListener(
    object_id: int,
    address: AudioObjectPropertyAddress,
    listener: AudioObjectPropertyListenerProc,
    client_data: None,
) -> int: ...
def AudioObjectRemovePropertyListener(
    object_id: int,
    address: AudioObjectPropertyAddress,
    listener: AudioObjectPropertyListenerProc,
    client_data: None,
) -> int: ...

# An output argument is passed as None, and returned after the status.
def AudioObjectGetPropertyDataSize(
    object_id: int,
    address: AudioObjectPropertyAddress,
    qualifier_size: int,
    qualifier: tuple[()],
    size: None,
) -> tuple[int, int]: ...
def AudioObjectGetPropertyData(
    object_id: int,
    address: AudioObjectPropertyAddress,
    qualifier_size: int,
    qualifier: tuple[()],
    size: int,
    data: None,
) -> tuple[int, int, bytes]: ...

kAudioAggregateDeviceIsPrivateKey: bytes
kAudioAggregateDeviceNameKey: bytes
kAudioAggregateDeviceTapListKey: bytes
kAudioAggregateDeviceUIDKey: bytes
kAudioSubTapUIDKey: bytes

def AudioHardwareCreateAggregateDevice(
    description: Mapping[str, str | bool | Sequence[Mapping[str, str]]],
    device: None,
) -> tuple[int, int]: ...
def AudioHardwareDestroyAggregateDevice(device: int) -> int: ...

class _NSUUID(Protocol):
    def UUIDString(self) -> str: ...

class CATapDescription:
    @classmethod
    def alloc(cls) -> CATapDescription: ...
    def initMonoGlobalTapButExcludeProcesses_(
        self, processes: Sequence[int]
    ) -> CATapDescription: ...
    def setPrivate_(self, private: bool) -> None: ...
    def UUID(self) -> _NSUUID: ...

# From macOS 14.2.
def AudioHardwareCreateProcessTap(
    description: CATapDescription, tap: None
) -> tuple[int, int]: ...
def AudioHardwareDestroyProcessTap(tap: int) -> int: ...
