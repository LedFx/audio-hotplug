"""Tests for the input that hears what a Mac plays."""

import logging
import struct
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import audio_hotplug
from audio_hotplug import _platform, add_loopback

MODULE = "audio_hotplug._platform.macos_loopback"
NAME = "Test [Loopback]"
TAP, DEVICE, SPEAKERS = 7, 8, 3


@pytest.fixture
def core_audio(monkeypatch):
    """A Core Audio that lists the new device on the second look."""
    description = Mock()
    description.UUID().UUIDString.return_value = "the-tap"
    listed = [[SPEAKERS], [SPEAKERS, DEVICE]]

    def get_size(object_id, address, qualifier_size, qualifier, size):
        assert qualifier == ()  # PyObjC refuses None
        return 0, 64

    def get_data(object_id, address, qualifier_size, qualifier, size, data):
        assert qualifier == ()
        ids = listed.pop(0) if len(listed) > 1 else listed[0]
        data = struct.pack(f"={len(ids)}I", *ids)
        return 0, len(data), data

    core_audio = SimpleNamespace(
        AudioHardwareCreateAggregateDevice=Mock(return_value=(0, DEVICE)),
        AudioHardwareCreateProcessTap=Mock(return_value=(0, TAP)),
        AudioHardwareDestroyAggregateDevice=Mock(return_value=0),
        AudioHardwareDestroyProcessTap=Mock(return_value=0),
        AudioObjectGetPropertyData=Mock(side_effect=get_data),
        AudioObjectGetPropertyDataSize=Mock(side_effect=get_size),
        AudioObjectPropertyAddress=Mock(),
        CATapDescription=Mock(),
        kAudioAggregateDeviceIsPrivateKey=b"private",
        kAudioAggregateDeviceNameKey=b"name",
        kAudioAggregateDeviceTapListKey=b"taps",
        kAudioAggregateDeviceUIDKey=b"uid",
        kAudioHardwarePropertyDevices=1,
        kAudioObjectPropertyElementMaster=0,
        kAudioObjectPropertyScopeGlobal=2,
        kAudioObjectSystemObject=1,
        kAudioSubTapUIDKey=b"uid",
        description=description,
        listed=listed,
    )
    alloc = core_audio.CATapDescription.alloc.return_value
    alloc.initMonoGlobalTapButExcludeProcesses_.return_value = description
    monkeypatch.setitem(sys.modules, "CoreAudio", core_audio)
    monkeypatch.setattr(sys, "platform", "darwin")
    # Import it anew, with this test's Core Audio.
    monkeypatch.delitem(sys.modules, MODULE, raising=False)
    monkeypatch.delattr(_platform, "macos_loopback", raising=False)
    return core_audio


def test_the_input_reads_a_tap_that_only_this_process_sees(core_audio):
    assert add_loopback(NAME) is True

    core_audio.description.setPrivate_.assert_called_once_with(True)
    settings, _ = core_audio.AudioHardwareCreateAggregateDevice.call_args.args
    assert settings == {
        "name": NAME,
        "uid": "the-tap",
        "private": True,
        "taps": [{"uid": "the-tap"}],
    }


def test_it_waits_until_core_audio_lists_the_input(core_audio):
    """PortAudio lists what Core Audio does when it starts, which may be next."""
    add_loopback(NAME)
    assert core_audio.AudioObjectGetPropertyData.call_count == 2


def test_an_old_macos_has_no_such_input(core_audio, caplog):
    del core_audio.AudioHardwareCreateProcessTap
    with caplog.at_level(logging.INFO):
        assert add_loopback(NAME) is False
    assert "macOS 14.2" in caplog.text


def test_nothing_stays_when_the_tap_fails(core_audio, caplog):
    core_audio.AudioHardwareCreateProcessTap.return_value = (-50, 0)
    assert add_loopback(NAME) is False
    assert "-50" in caplog.text
    core_audio.AudioHardwareCreateAggregateDevice.assert_not_called()
    core_audio.AudioHardwareDestroyProcessTap.assert_not_called()


def test_the_tap_goes_when_the_device_fails(core_audio):
    core_audio.AudioHardwareCreateAggregateDevice.return_value = (-50, 0)
    assert add_loopback(NAME) is False
    core_audio.AudioHardwareDestroyProcessTap.assert_called_once_with(TAP)
    core_audio.AudioHardwareDestroyAggregateDevice.assert_not_called()


def test_an_error_of_the_bridge_does_not_stop_the_app(core_audio):
    core_audio.AudioObjectGetPropertyData.side_effect = TypeError("a C array")
    assert add_loopback(NAME) is False
    core_audio.AudioHardwareDestroyAggregateDevice.assert_called_once_with(DEVICE)
    core_audio.AudioHardwareDestroyProcessTap.assert_called_once_with(TAP)


def test_both_go_when_the_device_is_never_listed(core_audio, monkeypatch):
    monkeypatch.setattr(f"{MODULE}.LISTED_SECONDS", 0.05)
    core_audio.listed[:] = [[SPEAKERS]]
    assert add_loopback(NAME) is False
    core_audio.AudioHardwareDestroyAggregateDevice.assert_called_once_with(DEVICE)
    core_audio.AudioHardwareDestroyProcessTap.assert_called_once_with(TAP)


@pytest.mark.parametrize("platform", ["linux", "win32"])
def test_other_systems_have_their_own(monkeypatch, platform):
    monkeypatch.setattr(sys, "platform", platform)
    monkeypatch.setitem(sys.modules, "CoreAudio", None)
    assert add_loopback(NAME) is False


def test_it_is_exported():
    assert "add_loopback" in audio_hotplug.__all__


@pytest.mark.skipif(sys.platform != "darwin", reason="Requires macOS CoreAudio")
def test_native_input():
    """Add one to the real Core Audio, which needs no permission; opening it would.

    In a process of its own: the input stays until its process ends."""
    code = f"from audio_hotplug import add_loopback; assert add_loopback({NAME!r})"
    subprocess.run([sys.executable, "-c", code], check=True, timeout=60)
