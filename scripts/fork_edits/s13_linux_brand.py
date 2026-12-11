#!/usr/bin/env python3
# SCRIPT_VERSION=1.0.0    # 脚本版本(无模板上游, 独立维护; 内容变更 +1)
"""Linux 桌面端的可见身份：窗口标题、GApplication id。

窗口标题写死在 GTK 侧，Dart 侧只调 windowManager.setTitleBarStyle、从不调 setTitle，
所以不在这里改，窗口标题就一直是上游的小写 kelivo。两个分支都要改：装了 header bar
走第一处，没有 header bar（非 GNOME 等）走第二处，漏一个就在对应桌面上露出上游名。

APPLICATION_ID 是 GApplication 的单实例判定与 .desktop 归属，两版相同会让任务栏图标
并到一组、单实例信号在两个版本之间串台。
"""

from __future__ import annotations

from _common import apply, parse_args

APP = "linux/runner/my_application.cc"
CMAKE = "linux/CMakeLists.txt"


def build_edits(label: str, app_id: str):
    return [
        (
            APP,
            'gtk_header_bar_set_title(header_bar, "kelivo");',
            f'gtk_header_bar_set_title(header_bar, "{label}");',
            1,
        ),
        (
            APP,
            'gtk_window_set_title(window, "kelivo");',
            f'gtk_window_set_title(window, "{label}");',
            1,
        ),
        (
            CMAKE,
            'set(APPLICATION_ID "com.psyche.kelivo")',
            f'set(APPLICATION_ID "{app_id}")',
            1,
        ),
    ]


def main() -> int:
    args = parse_args(__doc__.splitlines()[0])
    apply(build_edits(args.label, args.app_id), dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
