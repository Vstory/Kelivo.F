#!/usr/bin/env python3
# SCRIPT_VERSION=1.1.0    # 脚本版本(无模板上游, 独立维护; 内容变更 +1)
"""中文与英文缩写/占位符之间补半角空格。

只动简中（zh / zh_Hans）——繁中按上游原样保留。
arb 与生成物 app_localizations_zh.dart 都要改：build 流程不跑 gen-l10n，
只改 arb 的话运行时仍是旧文案（同 s07）。
"""

from __future__ import annotations

import re

from _common import apply, parse_args

# 生成物把 arb 的 {name} 拼成 Dart 插值 $name，锚点要跟着换写法
PLACEHOLDER = re.compile(r"\{(\w+)\}")

# (key, 旧值, 新值, 生成物里值前面的那段（不含闭合引号）, 生成物命中次数)
# 繁中那几处是另一段文案（「輸入訊息與…」「將可以…」），不会被命中。
# appControlEnableIntro 只锚到品牌名之前的片段：s07 先跑，会把文案里的 Kelivo
# 换成 Kelivo.F，写全句的话锚点会随 s07 的取值漂移。
REWRITES = (
    ("chatInputBarHint", "输入消息与AI聊天", "输入消息与 AI 聊天", "String get {key} => '", 2),
    (
        "appControlEnableIntro",
        "{name}将可以查看和修改",
        "{name} 将可以查看和修改",
        "return '",
        2,
    ),
)


def build_edits():
    edits = []
    for key, old, new, dart_template, hits in REWRITES:
        for name in ("app_zh.arb", "app_zh_Hans.arb"):
            edits.append(
                (f"lib/l10n/{name}", f'"{key}": "{old}', f'"{key}": "{new}', 1)
            )
        prefix = dart_template.replace("{key}", key)
        to_dart = lambda s: PLACEHOLDER.sub(r"$\1", s)
        edits.append(
            (
                "lib/l10n/app_localizations_zh.dart",
                prefix + to_dart(old),
                prefix + to_dart(new),
                hits,
            )
        )
    return edits


def main() -> int:
    args = parse_args(__doc__.splitlines()[0])
    apply(build_edits(), dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
