#!/usr/bin/env python3
"""显示名：manifest label、MaterialApp.title、几处硬编码字面量、桌面通知身份与后台兜底文案。

MaterialApp.title 经 Title widget 推成最近任务标题，与 application label 互不影响；
剩下的硬编码处（关于页顶部、浏览器起始页、通知栏滚动文案、托盘 tooltip）都不走 l10n，
漏改不会报错，只在界面上露出上游名。
桌面端另有两类：通知插件的身份（Windows 的 appName / appUserModelId / guid、Linux 的
defaultActionName）不只是显示名，还决定通知归属与 COM 注册；后台 isolate 与原生 overlay
不带 l10n context，标题走 `?? 'Kelivo'` 这类兜底字面量。
"""

from __future__ import annotations

from _common import apply, parse_args

MANIFEST = "android/app/src/main/AndroidManifest.xml"
MAIN_DART = "lib/main.dart"
ABOUT_PAGE = "lib/features/settings/pages/about_page.dart"
BROWSER_PAGE = "lib/features/browser/pages/browser_page.dart"
NOTIFICATION_SERVICE = "lib/core/services/notification_service.dart"
TRAY_CONTROLLER = "lib/desktop/desktop_tray_controller.dart"
MOBILE_BACKGROUND = "lib/core/services/mobile_background.dart"
SCHEDULED_TASKS = "lib/core/services/scheduled_task_notifications.dart"

# toast activator 的 COM 注册键。与上游共用会互相覆盖 HKCU\Software\Classes\CLSID 下的
# 注册项，两版的通知点击回调会串台。此值必须永久固定：每次构建换新 GUID 会在注册表里
# 堆出重复的 activator，还会让已经注册过的通知失效。
WINDOWS_TOAST_GUID = "7d41f2b8-5c63-4a90-b1e7-2c8f04d6a35e"


def build_edits(label: str, app_id: str):
    return [
        (MANIFEST, 'android:label="Kelivo"', f'android:label="{label}"', 1),
        (MAIN_DART, "title: 'Kelivo'", f"title: '{label}'", 6),
        # 移动端关于页顶部的应用名是硬编码字面量（桌面端用的是 l10n.aboutPageAppName）
        # ⇒ 只改 l10n 时手机上的「关于」仍顶着上游名字。连带 ValueKey 一起匹配，
        # 单改那一行字面量容易在别的 'Kelivo' 上误命中。
        (
            ABOUT_PAGE,
            "                              'Kelivo',\n"
            "                              key: const ValueKey('about-page-app-name'),",
            f"                              '{label}',\n"
            f"                              key: const ValueKey('about-page-app-name'),",
            1,
        ),
        # 浏览器起始页那个 38px 大标题同样是写死的。
        (
            BROWSER_PAGE,
            "              Text(\n"
            "                'Kelivo',\n"
            "                style: TextStyle(\n"
            "                  fontSize: 38,",
            f"              Text(\n"
            f"                '{label}',\n"
            f"                style: TextStyle(\n"
            f"                  fontSize: 38,",
            1,
        ),
        (NOTIFICATION_SERVICE, "ticker: 'Kelivo',", f"ticker: '{label}',", 1),
        # 桌面通知的身份：appName 是通知中心显示的来源名；appUserModelId 决定 toast
        # 归属，两版相同时通知会串到对方的通知中心里。
        (NOTIFICATION_SERVICE, "appName: 'Kelivo',", f"appName: '{label}',", 1),
        (
            NOTIFICATION_SERVICE,
            "appUserModelId: 'com.psyche.kelivo',",
            f"appUserModelId: '{app_id}',",
            1,
        ),
        (
            NOTIFICATION_SERVICE,
            "guid: '12bca841-3421-4e09-8e47-1ed7f2c23911',",
            f"guid: '{WINDOWS_TOAST_GUID}',",
            1,
        ),
        (
            NOTIFICATION_SERVICE,
            "linux: LinuxInitializationSettings(defaultActionName: 'Kelivo'),",
            f"linux: LinuxInitializationSettings(defaultActionName: '{label}'),",
            1,
        ),
        (
            TRAY_CONTROLLER,
            "await trayManager.setToolTip('Kelivo');",
            f"await trayManager.setToolTip('{label}');",
            1,
        ),
        # 后台 isolate 与原生 overlay 快照拿不到 l10n（没有 context），标题走兜底字面量；
        # 隐私模式下更是只显示这里给的名字。漏改则后台通知仍顶着上游名。
        (
            MOBILE_BACKGROUND,
            "? (l10n?.backgroundTaskTitle ?? 'Kelivo')",
            f"? (l10n?.backgroundTaskTitle ?? '{label}')",
            1,
        ),
        (
            MOBILE_BACKGROUND,
            "? (_l10n?.backgroundTaskTitle ?? 'Kelivo')",
            f"? (_l10n?.backgroundTaskTitle ?? '{label}')",
            1,
        ),
        (
            MOBILE_BACKGROUND,
            "task['title'] = _l10n?.backgroundTaskTitle ?? 'Kelivo';",
            f"task['title'] = _l10n?.backgroundTaskTitle ?? '{label}';",
            1,
        ),
        (
            MOBILE_BACKGROUND,
            "'stale': _l10n?.backgroundStale ?? 'Open Kelivo to check the task.',",
            f"'stale': _l10n?.backgroundStale ?? 'Open {label} to check the task.',",
            1,
        ),
        (
            SCHEDULED_TASKS,
            "'title': hideContent ? 'Kelivo' : payload?.title ?? task.name,",
            f"'title': hideContent ? '{label}' : payload?.title ?? task.name,",
            1,
        ),
    ]


def main() -> int:
    args = parse_args(__doc__.splitlines()[0])
    apply(build_edits(args.label, args.app_id), dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
