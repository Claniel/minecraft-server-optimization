"""Memory the JVM uses outside the Java heap, read from Linux /proc.

Resident memory minus the committed heap only works when the whole heap has been touched (AlwaysPreTouch).
Without it, the committed heap is mostly not resident yet and the difference goes negative. So this module
finds the heap mappings themselves in /proc/PID/smaps and adds up only their resident pages:

* G1, Parallel and Serial: the heap is one reserved address range, which `jcmd PID GC.heap_info` prints.
* ZGC: the heap lives in a memfd named java_heap, which shows up by name in smaps.
"""
import os
import re
import shutil
import subprocess

_RANGE = re.compile(r"\[(0x[0-9a-f]+)(?:, 0x[0-9a-f]+)*, (0x[0-9a-f]+)\)")
_MAPPING = re.compile(r"([0-9a-f]+)-([0-9a-f]+) ")


def heap_ranges(heap_info):
    """Address ranges from `jcmd PID GC.heap_info` output."""
    return [(int(a, 16), int(b, 16)) for a, b in _RANGE.findall(heap_info)]


def heap_resident_kb(smaps, ranges):
    """Resident kB of the mappings that belong to the Java heap, or None if no heap mapping was found."""
    total, inside, found = 0, False, False
    for line in smaps.splitlines():
        m = _MAPPING.match(line)
        if m:
            lo, hi = int(m.group(1), 16), int(m.group(2), 16)
            inside = "java_heap" in line or any(lo >= a and hi <= b for a, b in ranges)
            found = found or inside
        elif inside and line.startswith("Rss:"):
            total += int(line.split()[1])
    return total if found else None


def jcmd_for(java):
    """The jcmd next to this java binary, else the one on PATH."""
    real = shutil.which(java) or java
    candidate = os.path.join(os.path.dirname(os.path.realpath(real)), "jcmd")
    return candidate if os.path.exists(candidate) else shutil.which("jcmd")


def sample(pid, java):
    """(rss_mb, heap_resident_mb) of a running JVM. Either may be None if it cannot be read."""
    rss_kb = None
    try:
        with open(f"/proc/{pid}/status") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    rss_kb = int(line.split()[1])
    except OSError:
        return None, None
    info = ""
    jcmd = jcmd_for(java)
    if jcmd:
        try:
            info = subprocess.run([jcmd, str(pid), "GC.heap_info"], capture_output=True, text=True, timeout=60).stdout
        except (OSError, subprocess.TimeoutExpired):
            info = ""
    try:
        with open(f"/proc/{pid}/smaps") as f:
            heap_kb = heap_resident_kb(f.read(), heap_ranges(info))
    except OSError:
        heap_kb = None
    to_mb = lambda kb: round(kb / 1024, 0) if kb is not None else None  # noqa: E731
    return to_mb(rss_kb), to_mb(heap_kb)
