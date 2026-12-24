"""An audio input that hears what the computer plays."""

import logging
import sys


def add_loopback(name: str, *, logger: logging.Logger | None = None) -> bool:
    """Add an audio input that hears everything the Mac plays.

    It is an ordinary Core Audio input with one channel, which only this process
    sees and which goes when the process ends. Call this once, before PortAudio
    (sounddevice, PyAudio) starts: it looks for devices only then.

    Adding it asks the user nothing. Opening it does, and waits for the answer:
    macOS asks whether the app may record the system's audio. The app needs an
    NSAudioCaptureUsageDescription in its Info.plist. If it has none, as most
    terminals, or if the user says no, the input is silent, without an error.

    Args:
        name: What to call the input.
        logger: Logger instance. If None, creates default logger.

    Returns:
        Whether there is such an input now. Always False on other systems, which
        have their own (WASAPI loopback, PulseAudio monitors), and before
        macOS 14.2.

    Example:
        >>> add_loopback("System Audio [Loopback]")
        >>> import sounddevice
    """
    if sys.platform != "darwin":
        return False
    _logger = logger or logging.getLogger(__name__)
    try:
        from ._platform import macos_loopback
    except ImportError as e:
        _logger.info(f"Hearing what the Mac plays needs macOS 14.2 or newer: {e}")
        return False
    try:
        macos_loopback.add_loopback(name)
    except Exception:
        # An app can do without this input, so it must not stop the app.
        _logger.warning("No input hears what the Mac plays", exc_info=True)
        return False
    return True
