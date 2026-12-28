# audio-hotplug

Cross-platform audio device hotplug detection with debouncing for Windows, macOS, and Linux.

[![PyPI version](https://badge.fury.io/py/audio-hotplug.svg)](https://pypi.org/project/audio-hotplug/)
[![Python versions](https://img.shields.io/pypi/pyversions/audio-hotplug.svg)](https://pypi.org/project/audio-hotplug/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Features

- 🔌 **Cross-platform**: Works on Windows, macOS, and Linux
- ⚡ **Debouncing**: Coalesces rapid device changes to prevent callback storms
- 🔄 **Async-ready**: Supports both sync and async callbacks
- 🎯 **Focused**: Does one thing well - detects audio device topology changes
- 🪶 **Lightweight**: Minimal dependencies, platform-specific imports only when needed

## Installation

```bash
# Install with uv
uv pip install audio-hotplug

# Or with pip
pip install audio-hotplug
```

Platform-specific dependencies are installed automatically based on your OS.

## Quick Start

```python
import asyncio
from audio_hotplug import create_monitor


def on_audio_devices_changed():
    print("Audio devices changed!")


async def main():
    loop = asyncio.get_running_loop()

    # Create monitor with 200ms debounce
    monitor = create_monitor(loop=loop, debounce_ms=200)

    if monitor:
        monitor.start(on_audio_devices_changed)
        # Your application code here...
        await asyncio.sleep(60)
        monitor.stop()


asyncio.run(main())
```

## Usage

### Basic Usage (Sync Callback)

```python
from audio_hotplug import create_monitor


def handle_change():
    # Refresh your audio device list here
    print("Device list changed!")


monitor = create_monitor()
if monitor:
    monitor.start(handle_change)
```

### Async Callback

```python
import asyncio
from audio_hotplug import create_monitor


async def handle_change():
    # Async operations supported
    await notify_websocket_clients()
    print("Device list changed!")


async def main():
    loop = asyncio.get_running_loop()
    monitor = create_monitor(loop=loop)
    if monitor:
        monitor.start(handle_change)
        await asyncio.sleep(3600)
        monitor.stop()


asyncio.run(main())
```

### Custom Debouncing

```python
# Adjust debounce time (milliseconds)
monitor = create_monitor(debounce_ms=500)  # Wait 500ms after last change
```

### Custom Logging

```python
import logging

logger = logging.getLogger("my_app.audio")
monitor = create_monitor(logger=logger)
```

### Hear What a Mac Plays

Windows and Linux list the sound of the computer among the inputs (WASAPI loopback,
PulseAudio monitors). macOS does not, but from macOS 14.2 this library can add such an
input, without a driver or root:

```python
from audio_hotplug import add_loopback

add_loopback("System Audio [Loopback]")  # before PortAudio starts
import sounddevice

print(sounddevice.query_devices())
```

macOS asks the user for permission when the input is first opened, and opening it waits
for the answer. The app needs an `NSAudioCaptureUsageDescription` in its `Info.plist`.
Without one, as in most terminals, or if the user says no, the input is silent, without
an error. In a terminal, add the terminal app under "System Audio Recording Only" in the
Privacy & Security settings instead.

## How It Works

The library monitors OS-level audio device notifications:

- **Windows**: Uses Core Audio API (`IMMNotificationClient`) via `pycaw`
- **macOS**: Uses CoreAudio property listeners via `pyobjc-framework-CoreAudio`, and a
  [process tap](https://developer.apple.com/documentation/coreaudio/capturing-system-audio-with-core-audio-taps)
  for `add_loopback()`
- **Linux**: Uses `udev` subsystem monitoring via `pyudev`

When devices are added, removed, or change state, the library:

1. Detects the OS notification
2. Triggers the debouncer
3. Coalesces multiple rapid changes
4. Invokes your callback once after the debounce period

## API Reference

### `create_monitor()`

Creates a platform-specific audio device monitor.

**Parameters:**
- `loop` (optional): `asyncio.AbstractEventLoop` - Event loop for callback scheduling
- `debounce_ms` (optional): `int` - Milliseconds to wait before invoking callback (default: 200)
- `logger` (optional): `logging.Logger` - Custom logger instance

**Returns:**
- `AudioDeviceMonitor` instance or `None` if platform unsupported

### `add_loopback()`

Adds an audio input with one channel that hears everything the Mac plays. Only this
process sees it, and it goes when the process ends.

**Parameters:**
- `name`: `str` - What to call the input
- `logger` (optional): `logging.Logger` - Custom logger instance

**Returns:**
- Whether there is such an input now: `False` on other systems and before macOS 14.2

### `AudioDeviceMonitor`

Abstract base class for platform monitors.

**Methods:**
- `start(on_change: Callback)` - Start monitoring, call `on_change` when devices change
- `stop()` - Stop monitoring (safe to call multiple times)

Call `stop()` before starting an existing monitor again. `start()` reports native
initialization failures to the caller; Linux and Windows wait up to five seconds
for their worker to initialize. `stop()` disables pending notifications and waits
up to two seconds for a Linux or Windows worker to exit. A callback already
executing is allowed to finish.

If native cleanup fails or a worker has not exited, the monitor logs a warning
and retains the resources needed for safe cleanup. Call `stop()` again to retry;
restarting is rejected until the previous registration or worker is gone.

**Callback signature:**
```python
# Sync callback
def on_change() -> None: ...


# Or async callback
async def on_change() -> None: ...
```

## Platform Support

| Platform | Dependency | Auto-installed |
|----------|-----------|----------------|
| Windows  | `pycaw`, `comtypes` | ✅ |
| macOS    | `pyobjc-framework-CoreAudio` | ✅ |
| Linux    | `pyudev` | ✅ |

Platform-specific dependencies are only installed on the relevant OS using package markers.

## Development

With [uv](https://docs.astral.sh/uv/) alone:

```bash
# Clone the repository
git clone https://github.com/LedFx/audio-hotplug.git
cd audio-hotplug

# Install with dev dependencies
uv sync --locked

# Run strict type checking for all platform modules
uv run pyrefly check

# Lint and format
uv run ruff check --fix
uv run ruff format

# Run tests
uv run pytest

# Run example
uv run python examples/monitor_print.py

# Build package
uv build
```

CI runs the other checks (actionlint, zizmor, ...), and autofix.ci commits what
it can repair to your pull request.

To run all of them yourself, install [mise](https://mise.jdx.dev). It provides
uv and the other tools, in the versions that CI uses:

```bash
mise install
mise run setup                  # the same uv sync as above
mise run check                  # ruff, pyrefly, actionlint, zizmor, ...
mise run fix                    # repairs what can be repaired
mise run test                   # the same pytest as above
mise exec -- hk install --mise  # optional: git checks each commit
```

The checks run in [hk](https://hk.jdx.dev), which has no build for Intel Macs.
There, `check` and `fix` don't work: use the uv commands, and leave the other
checks to CI.

## Testing

```bash
# Run all tests
uv run pytest -v

# Run with coverage
uv run pytest --cov=audio_hotplug --cov-report=html

# Run specific test
uv run pytest tests/test_debounce.py
```

## Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License

MIT License - see [LICENSE](LICENSE) file for details.

## Acknowledgments

Extracted from [LedFx](https://github.com/LedFx/LedFx) to provide a reusable, focused library for audio device hotplug detection.

## Related Projects

- [LedFx](https://github.com/LedFx/LedFx) - Real-time LED visualization system
- [sounddevice](https://github.com/spatialaudio/python-sounddevice) - Audio I/O library
- [PortAudio](http://www.portaudio.com/) - Cross-platform audio I/O library

## Development and releases

Python 3.11 and newer is supported. CI tests Linux, Windows, and macOS on
Python 3.11–3.15. Native audio hardware
notifications still need manual platform testing; the automated suite covers
callback scheduling, debouncing, and monitor construction.

With a merge queue on `main`, a PR's own checks stay the full test. The queue
runs less: lint, the tests on Linux and Windows and the build. The push to
`main` of a commit the queue tested runs what the queue left out, the macOS
tests, and nothing else. So a failure there shows on `main`, after the merge.

The commands for tests and checks are under Development, above.
Pyrefly uses its strict preset, checks Python 3.11 compatibility and every
platform backend, and rejects explicit `Any` and missing return annotations.
The focused stubs in `typings/` describe only the native APIs used here; keep
them aligned with upstream signatures when updating native dependencies. They
are development-only and are not shipped in the wheel.

Development tools live in dependency groups: `dev` includes `test` and `typing`;
`build` contains the distribution validator. CI installs only the group each
job needs. The platform extras remain available as compatibility aliases,
with OS markers preventing installation of another OS's native packages.

In CI the same lint and strict type checks run beside the tests and the build;
"CI passed" and every release need them. Renovate uses
the shared LedFx configuration and also keeps the tools in `mise.toml` current. The checks
that LedFx repositories share come from a commit of
[LedFx/.github](https://github.com/LedFx/.github), named in `hk.pkl` and `autofix.yml`.
autofix.ci applies supported lint fixes.
Use a Conventional Commit PR title so release-please can generate the changelog.

Releases use the LedFx automation app (`AUTOMATION_APP_CLIENT_ID` and
`AUTOMATION_APP_PRIVATE_KEY` organisation secrets, accessible to this repository).
With the
[merge queue](https://github.com/LedFx/.github/blob/main/docs/merge-queue.md),
add the release-please PR when the queue is empty: what is queued ahead of it
would be in the release but not in its notes.
Merging the release-please PR updates package and lockfile versions and creates
a version tag plus draft GitHub release. Tag CI checks version consistency,
runs the full test matrix, and builds the distributions before publishing to
PyPI, then attaches those distributions and publishes the GitHub draft last.
The caller uses the SHA-pinned [shared release transaction](https://github.com/LedFx/release-ci)
with the existing `[project]` metadata in `pyproject.toml`, preserving the
`publish.yml`/`pypi` identity. The pure wheel and sdist use library defaults.
The queued job verifies exact wheel/sdist metadata, SHA-256 and GitHub attestations
before finalization with its scoped App token. Matching partial uploads can retry
from the original run; conflicting files fail rather than using `--clobber`.
An existing release-please draft is required. Higher stable drafts/releases veto
latest promotion; an abandoned newer draft can delay latest without preventing
immutable version publication. Snapshots and provenance bundles are retained;
see the shared recovery guide before rerunning failed jobs.

PyPI takes uploads through Trusted Publishing, without an API token. Its publisher
is owner `LedFx`, repository `audio-hotplug`, workflow `publish.yml` and
environment `pypi`: renaming one of them stops releases until PyPI has the new
name too. Keep the approval rules of the GitHub environment `pypi`. A manual
workflow run validates CI without publishing. The branch's required checks are
`CI passed` and `Conventional PR title`. With the
[merge queue](https://github.com/LedFx/.github/blob/main/docs/merge-queue.md)
on `main`, a green PR is added to the queue (**Merge when ready**) and merges
once both required checks pass there too. The queue has no macOS job, so it
doesn't wait for those runners.
