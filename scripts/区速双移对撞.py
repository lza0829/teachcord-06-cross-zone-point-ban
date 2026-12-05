"""区速双移对撞：两个线程同时向同一区内同一臂点动移动。

口径：真双线程移动对撞须失败闭——只允许一条成功，另一条必须被拒；
水位只能前进一次，不得越过上限。脚本以独立线程各开连接打 SQLite，
打印可复核结论并以退出码表示成败。
"""
from __future__ import annotations

import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.db import 连接, 库路径  # noqa: E402
from app.modules import 教索栈, zone_speed_gate  # noqa: E402

区 = "区甲"
臂 = "臂甲"
上限 = 50.0
已用初 = 42.0
每次 = 5.0  # 单条本不超限（42+5=47），但两条并叠会到 52 > 50 → 必须只成一条


def 布场() -> None:
    if 库路径.exists():
        库路径.unlink()
    c = 连接()
    教索栈.初始化(c)
    教索栈.清场归零(c)
    zone_speed_gate.播种(c, 区, 臂, 上限, 已用初, "待移")
    c.close()


def 移(结果: dict, i: int) -> None:
    c = 连接()
    try:
        结果[i] = zone_speed_gate.移动(c, 区, 臂, 每次)
    finally:
        c.close()


def main() -> int:
    布场()
    结果: dict = {}
    门 = threading.Barrier(2)
    线程 = []

    def 包(i: int) -> None:
        门.wait()
        移(结果, i)

    for i in range(2):
        t = threading.Thread(target=包, args=(i,))
        线程.append(t)
        t.start()
    for t in 线程:
        t.join()

    成 = [r for r in 结果.values() if r.get("ok")]
    拒 = [r for r in 结果.values() if not r.get("ok") and r.get("错码") == "区速超限"]
    print("对撞结果:", {k: (v.get("ok"), v.get("错码") or v.get("已用速")) for k, v in 结果.items()})

    c = 连接()
    try:
        [账] = zone_speed_gate.全部账(c)
        已用 = float(账["已用速"])
    finally:
        c.close()

    成数 = len(成)
    print(f"成功 {成数} 条，拒 {len(拒)} 条，已用速 {已用} / 上限 {上限}")

    if 成数 != 1:
        print("错：对撞未失败闭——应恰好一条成、一条拒")
        return 1
    if len(拒) != 1:
        print("错：另一条未以「区速超限」拒")
        return 1
    if 已用 != 已用初 + 每次:
        print("错：水位被并行叠加，越过上限或记错")
        return 1
    if 已用 > 上限:
        print("错：水位越过区速上限")
        return 1
    print("对撞失败闭：恰一条成，另一条拒，水位只前进一步。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
