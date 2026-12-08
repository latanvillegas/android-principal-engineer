"""Bounded stdout capture from reviewed local CLI tools; not a sandbox."""
import io
import math
import os
import selectors
import signal
import subprocess
import time


def capture_to(argv, output, *, max_bytes, timeout, cwd=None, env=None):
    """Stream at most max_bytes to an already open trusted binary sink."""
    if os.name != 'posix':
        raise ValueError('Bounded CLI capture requires POSIX; use an authorized POSIX host')
    if type(max_bytes) is not int or max_bytes < 1 or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError('Invalid capture budget')
    deadline = time.monotonic() + timeout
    process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               start_new_session=True)
    total = 0
    try:
        os.set_blocking(process.stdout.fileno(), False)
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not selector.select(remaining):
                    raise ValueError('External CLI capture timed out')
                try:
                    chunk = os.read(process.stdout.fileno(), min(65536, max_bytes-total+1))
                except BlockingIOError:
                    continue
                if not chunk:
                    break
                if len(chunk) > max_bytes-total:
                    raise ValueError('External CLI response exceeds byte budget')
                if output.write(chunk) != len(chunk):
                    raise OSError('Incomplete capture write')
                total += len(chunk)
        remaining = deadline-time.monotonic()
        if remaining <= 0:
            raise ValueError('External CLI capture timed out')
        try:
            code = process.wait(timeout=remaining)
        except subprocess.TimeoutExpired as exc:
            raise ValueError('External CLI capture timed out') from exc
        if code:
            raise ValueError('External CLI failed; no automatic retry')
        return total
    except BaseException:
        # The reviewed executable and its descendants are not a security sandbox.
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=5)
        raise
    finally:
        process.stdout.close()


def capture_bytes(argv, *, max_bytes, timeout, cwd=None, env=None):
    with io.BytesIO() as output:
        capture_to(argv, output, max_bytes=max_bytes, timeout=timeout, cwd=cwd, env=env)
        return output.getvalue()
