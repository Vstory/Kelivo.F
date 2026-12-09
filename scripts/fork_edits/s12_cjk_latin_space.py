#!/usr/bin/env python3
# SCRIPT_VERSION=1.0.0    # 脚本版本(无模板上游, 独立维护; 内容变更 +1)
"""输入框提示语：中文与英文缩写之间补半角空格。

只动简中（zh / zh_Hans）——繁中「輸入訊息與AI聊天」按上游原样保留。
arb 与生成物 app_localizations_zh.dart 都要改：build 流程不跑 gen-l10n，
只改 arb 的话运行时仍是旧文案（同 s07）。
"""

from __future__ import annotations

from _common import apply, parse_args

KEY = "chatInputBarHint"
OLD = "输入消息与AI聊天"
NEW = "输入消息与 AI 聊天"
# AppLocalizationsZh 与 AppLocalizationsZhHans 各一份；繁中那处是另一段文案，不会被命中。
DART_HITS = 2


def build_edits():
    edits = []
    for name in ("app_zh.arb", "app_zh_Hans.arb"):
        edits.append(
            (f"lib/l10n/{name}", f'"{KEY}": "{OLD}"', f'"{KEY}": "{NEW}"', 1)
        )
    edits.append(
        (
            "lib/l10n/app_localizations_zh.dart",
            f"String get {KEY} => '{OLD}'",
            f"String get {KEY} => '{NEW}'",
            DART_HITS,
        )
    )
    return edits


def main() -> int:
    args = parse_args(__doc__.splitlines()[0])
    apply(build_edits(), dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
