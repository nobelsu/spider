"""Records every Claude call's token usage while the harness runs (on PYTHONPATH only for harness runs).

When HARNESS_USAGE names a file, each messages.create (plain and beta, sync and async) appends one JSON line:
{"model", "input", "output", "cache_write", "cache_read", "by", "t"}: "by" is the spider module that made the
call (the step: recorder, labeller, explore...), "t" the time. Nothing else about the call is written.
"""

import json
import os
import sys
import time


def _caller():
    """The innermost spider (or harness) module on the stack: which step made the call."""
    f = sys._getframe(2)
    while f is not None:
        name = f.f_globals.get("__name__", "")
        if name.startswith(("spider.", "harness", "spider_bench", "__main__")) and name != __name__:
            return name
        f = f.f_back
    return "?"


def _record(result, by="?"):
    path = os.environ.get("HARNESS_USAGE")
    usage = getattr(result, "usage", None)
    if usage is None or not path:
        return
    row = {
        "model": getattr(result, "model", ""),
        "input": getattr(usage, "input_tokens", 0) or 0,
        "output": getattr(usage, "output_tokens", 0) or 0,
        "cache_write": getattr(usage, "cache_creation_input_tokens", 0) or 0,
        "cache_read": getattr(usage, "cache_read_input_tokens", 0) or 0,
        "by": by,
        "t": round(time.time(), 2),
    }
    with open(path, "a") as f:
        f.write(json.dumps(row) + "\n")


def _wrap(cls):
    original = cls.create
    if getattr(original, "_harness", False):
        return
    if cls.__name__.startswith("Async"):

        async def create(self, *args, **kwargs):
            by = _caller()
            result = await original(self, *args, **kwargs)
            _record(result, by)
            return result
    else:

        def create(self, *args, **kwargs):
            by = _caller()
            result = original(self, *args, **kwargs)
            _record(result, by)
            return result

    create._harness = True
    cls.create = create


if os.environ.get("HARNESS_USAGE") is not None:
    try:
        from anthropic.resources.beta.messages import AsyncMessages as _BetaAsync
        from anthropic.resources.beta.messages import Messages as _Beta
        from anthropic.resources.messages import AsyncMessages, Messages

        for _cls in (AsyncMessages, Messages, _BetaAsync, _Beta):
            _wrap(_cls)
    except ImportError:  # no SDK: nothing to record
        pass
