"""An input that hears what the Mac plays: a Core Audio process tap in a device.

Apple's guide: https://developer.apple.com/documentation/coreaudio/capturing-system-audio-with-core-audio-taps
"""

import struct
import time

from CoreAudio import (
    AudioHardwareCreateAggregateDevice,
    AudioHardwareCreateProcessTap,
    AudioHardwareDestroyAggregateDevice,
    AudioHardwareDestroyProcessTap,
    AudioObjectGetPropertyData,
    AudioObjectGetPropertyDataSize,
    AudioObjectPropertyAddress,
    CATapDescription,
    kAudioAggregateDeviceIsPrivateKey,
    kAudioAggregateDeviceNameKey,
    kAudioAggregateDeviceTapListKey,
    kAudioAggregateDeviceUIDKey,
    kAudioHardwarePropertyDevices,
    kAudioObjectPropertyElementMaster,
    kAudioObjectPropertyScopeGlobal,
    kAudioObjectSystemObject,
    kAudioSubTapUIDKey,
)

# Core Audio lists a new device a moment after it made it.
LISTED_SECONDS = 2.0


def add_loopback(name: str) -> None:
    """Add the input. macOS removes it when this process ends."""
    everything = CATapDescription.alloc().initMonoGlobalTapButExcludeProcesses_([])
    everything.setPrivate_(True)
    uid = everything.UUID().UUIDString()
    status, tap = AudioHardwareCreateProcessTap(everything, None)
    _check(status, "make a tap")
    try:
        status, device = AudioHardwareCreateAggregateDevice(
            {
                kAudioAggregateDeviceNameKey.decode(): name,
                kAudioAggregateDeviceUIDKey.decode(): uid,
                kAudioAggregateDeviceIsPrivateKey.decode(): True,
                kAudioAggregateDeviceTapListKey.decode(): [
                    {kAudioSubTapUIDKey.decode(): uid}
                ],
            },
            None,
        )
        _check(status, "make a device")
        try:
            _wait_until_listed(device)
        except Exception:
            AudioHardwareDestroyAggregateDevice(device)
            raise
    except Exception:
        AudioHardwareDestroyProcessTap(tap)
        raise


def _wait_until_listed(device: int) -> None:
    deadline = time.monotonic() + LISTED_SECONDS
    while device not in _devices():
        if time.monotonic() > deadline:
            raise RuntimeError("Core Audio did not list the new device")
        time.sleep(0.01)


def _devices() -> tuple[int, ...]:
    address = AudioObjectPropertyAddress(
        kAudioHardwarePropertyDevices,
        kAudioObjectPropertyScopeGlobal,
        kAudioObjectPropertyElementMaster,
    )
    status, size = AudioObjectGetPropertyDataSize(
        kAudioObjectSystemObject, address, 0, (), None
    )
    _check(status, "count its devices")
    status, size, data = AudioObjectGetPropertyData(
        kAudioObjectSystemObject, address, 0, (), size, None
    )
    _check(status, "list its devices")
    return struct.unpack(f"={size // 4}I", data[:size])


def _check(status: int, action: str) -> None:
    if status:
        raise RuntimeError(f"Core Audio could not {action}: OSStatus {status}")
