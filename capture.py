"""Tone map the SDR copy used by Wayland screenshot and sharing clients."""

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from display import RUNTIME, run

HEADERS = Path("/usr/include/hyprland/src")
SHADER = "cm_helpers.glsl"


def capture_shader(commit):
    # The running compositor can lag behind its headers after a package update.
    version = (HEADERS / "version.h").read_text()
    match = re.search(r'^#define GIT_COMMIT_HASH\s+"([0-9a-f]+)"', version, re.M)
    if not match or match[1] != commit:
        raise ValueError("Hyprland headers do not match the running compositor")

    header = (HEADERS / "render/shaders" / (SHADER + ".inc")).read_text().strip()
    # Only extend the known, uncorrected mirror branch. Leave future native
    # tone mapping and the monitor's own color management alone.
    marker = """#if USE_MIRROR
    // TODO HDR -> SDR tonemap
    vec4 mirrorColor = fromLinearNit(pixColor, CM_TRANSFER_FUNCTION_SRGB,
                                     srcTF == CM_TRANSFER_FUNCTION_GAMMA22 || srcTF == CM_TRANSFER_FUNCTION_SRGB ? srcTFRange : vec2(SDR_MIN_LUMINANCE, SDR_MAX_LUMINANCE));
"""
    if not (header.startswith('R"#(') and header.endswith(')#"') and header.count(marker + "#endif") == 1):
        raise ValueError("unrecognized Hyprland capture shader")
    correction = Path(__file__).with_name("capture.glsl").read_text()
    return header[4:-3].replace(marker, marker + correction + "\n", 1)


def set_capture(enabled):
    """Load once per HDR session. An unsupported compositor must still run HDR."""
    try:
        if enabled:
            shader = capture_shader(json.loads(run("hyprctl", "-j", "version"))["commit"])
            # Hyprland reads includes synchronously. Only override this one
            # for the running session, never write a permanent shader override.
            with tempfile.TemporaryDirectory(dir=RUNTIME) as folder:
                (Path(folder) / SHADER).write_text(shader)
                result = run("hyprctl", "reloadshaders", folder)
        else:
            result = run("hyprctl", "reloadshaders")
        if result != "ok":
            raise ValueError(result)
        return enabled
    except (KeyError, OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"HDR capture shader unavailable: {error}", file=sys.stderr, flush=True)
        return False
