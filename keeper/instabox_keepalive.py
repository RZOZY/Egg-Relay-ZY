"""Compatibility shim redirecting to `instabox_scheduler`.

Continuous ping/polling keep-alive has been replaced by scheduled fixed-time
restarts (`keeper/instabox_scheduler.py`) to comply with InstaBox free-tier
Terms 2(e)(ii).
"""

from __future__ import annotations

import warnings
from typing import Sequence

try:
    from keeper.instabox_scheduler import (
        build_parser,
        compute_next_time_run,
        main as _scheduler_main,
        parse_interval_seconds,
        parse_restart_times,
        restart_and_boot_relay,
    )
except ImportError:
    from instabox_scheduler import (
        build_parser,
        compute_next_time_run,
        main as _scheduler_main,
        parse_interval_seconds,
        parse_restart_times,
        restart_and_boot_relay,
    )

__all__ = [
    "build_parser",
    "compute_next_time_run",
    "main",
    "parse_interval_seconds",
    "parse_restart_times",
    "restart_and_boot_relay",
]


def main(argv: Sequence[str] | None = None) -> None:
    warnings.warn(
        "keeper/instabox_keepalive.py 已停止持续 Ping 保活，当前已自动转为固定时间重启模式（instabox_scheduler.py）。",
        DeprecationWarning,
        stacklevel=2,
    )
    _scheduler_main(argv)


if __name__ == "__main__":
    main()
