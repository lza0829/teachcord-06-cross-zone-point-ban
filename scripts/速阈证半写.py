"""速阈证半写：把速阈证砍半写入，核证须回空；仓促拉起后禁假超速，
半写回滚后正例可移。打印可复核结论并以退出码表示成败。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.db import 连接, 库路径  # noqa: E402
from app.modules import 教索栈, zone_speed_gate  # noqa: E402

区 = "区甲"
臂 = "臂甲"
上限 = 50.0
已用初 = 40.0


def 布场() -> None:
    if 库路径.exists():
        库路径.unlink()
    c = 连接()
    教索栈.初始化(c)
    教索栈.清场归零(c)
    zone_speed_gate.播种(c, 区, 臂, 上限, 已用初, "待移")
    c.close()


def main() -> int:
    布场()
    c = 连接()
    try:
        before = zone_speed_gate.核证(c, 区, 臂)
        print("半写前证:", before["证号"], "有无:", before["有无"])

        半 = zone_speed_gate.半写证(c, 区, 臂)
        证 = zone_speed_gate.核证(c, 区, 臂)
        print("半写后证:", 证["证号"], "有无:", 证["有无"], "完整:", 证["完整"])

        if 证["有无"] is not False:
            print("错：半写证核证未回空")
            return 1

        r = zone_speed_gate.移动(c, 区, 臂, 1)
        print("半写后移 1:", r.get("ok"), r.get("错码"))
        if r.get("ok") is True or r.get("错码") != "无速阈证":
            print("错：半写拉起后出现假超速绿/错判")
            return 1

        回 = zone_speed_gate.回滚半写(c, 区, 臂)
        print("回滚后速阈号:", 回["速阈号"])
        if 回["速阈号"] != 半["原速阈号"]:
            print("错：回滚未指回原有效证")
            return 1

        证2 = zone_speed_gate.核证(c, 区, 臂)
        if 证2["有无"] is not True:
            print("错：回滚后核证未复原")
            return 1

        m = zone_speed_gate.移动(c, 区, 臂, 5)
        print("回滚后移 5:", m.get("ok"), m.get("已用速"), "/", m.get("上限"))
        if m.get("ok") is not True or m.get("已用速") != 已用初 + 5:
            print("错：回滚后正例未成/水位不对")
            return 1

        print("半写回空、禁假超速、回滚复原、正例复绿。")
        return 0
    finally:
        c.close()


if __name__ == "__main__":
    raise SystemExit(main())
