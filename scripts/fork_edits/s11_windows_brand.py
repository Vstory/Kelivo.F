#!/usr/bin/env python3
# SCRIPT_VERSION=1.1.0    # 脚本版本(无模板上游, 独立维护; 内容变更 +1)
"""Windows 桌面端的可见身份：窗口标题、单实例互斥体、exe 文件属性、自启动注册表值名。

四处都改，漏一处就露馅：
- 窗口标题是标题栏与任务栏上唯一的名字；
- 互斥体名不改，两版会互相当对方「已在运行」—— 后启动的那个 CreateMutexW 拿到
  ERROR_ALREADY_EXISTS，接着 SendAppLinkToInstance 按「窗口类名 + 标题」去找窗口，
  标题已被改成 fork 名找不到，直接 return 0 静默退出，表现为「装了 fork 版却打不开」
  （上游版在跑的时候）；
- exe 文件属性面板里的 ProductName / FileDescription 由 rc 决定，跟界面名不一致会很怪；
- 自启动值名不改，两版写同一个 Run 值，只有一个能自启，且会互相读到对方的状态。

exe 文件名（kelivo.exe）保持不动：两版装在不同目录，靠上面三处已能区分；改 CMake 的
BINARY_NAME 会牵动 Flutter 的 windows 打包链路（产物目录、安装脚本都要跟着改），收益不抵风险。
"""

from __future__ import annotations

from _common import apply, parse_args

MAIN_CPP = "windows/runner/main.cpp"
RUNNER_RC = "windows/runner/Runner.rc"
STARTUP_HEADER = "windows/runner/desktop_startup.h"


def build_edits(label: str):
    return [
        (
            MAIN_CPP,
            '::CreateMutexW(nullptr, TRUE, L"KelivoMutex")',
            f'::CreateMutexW(nullptr, TRUE, L"{label}Mutex")',
            1,
        ),
        (
            MAIN_CPP,
            'Win32Window::SendAppLinkToInstance(L"kelivo")',
            f'Win32Window::SendAppLinkToInstance(L"{label}")',
            1,
        ),
        (
            MAIN_CPP,
            'window.Create(L"kelivo", origin, size)',
            f'window.Create(L"{label}", origin, size)',
            1,
        ),
        (
            RUNNER_RC,
            'VALUE "FileDescription", "kelivo" "\\0"',
            f'VALUE "FileDescription", "{label}" "\\0"',
            1,
        ),
        (
            RUNNER_RC,
            'VALUE "InternalName", "kelivo" "\\0"',
            f'VALUE "InternalName", "{label}" "\\0"',
            1,
        ),
        (
            RUNNER_RC,
            'VALUE "ProductName", "kelivo" "\\0"',
            f'VALUE "ProductName", "{label}" "\\0"',
            1,
        ),
        # 自启动项写在 HKCU\...\Run 下同一个值名下，两版同名会互相覆盖 —— 只有一个能
        # 开机自启，另一个的设置界面还会把对方写的值当成自己的状态读出来。
        (
            STARTUP_HEADER,
            'constexpr wchar_t kValueName[] = L"Kelivo";',
            f'constexpr wchar_t kValueName[] = L"{label}";',
            1,
        ),
    ]


def main() -> int:
    args = parse_args(__doc__.splitlines()[0])
    apply(build_edits(args.label), dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
