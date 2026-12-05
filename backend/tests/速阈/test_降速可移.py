"""降速可移：降速把水位回翻后，正例移动须绿。"""
from __future__ import annotations

from app.modules import zone_speed_gate


def test_降速可移(zone_speed_ok, 连接器):
    区, 臂 = zone_speed_ok["区号"], zone_speed_ok["臂号"]

    # 先猛移越限：被拒，仍停 40
    assert zone_speed_gate.移动(连接器, 区, 臂, 60)["错码"] == "区速超限"
    assert zone_speed_gate.核证(连接器, 区, 臂)["已用速"] == 40.0

    # 降速到 10
    d = zone_speed_gate.降速(连接器, 区, 臂, 10)
    assert d["ok"] is True and d["已用速"] == 10.0
    assert zone_speed_gate.核证(连接器, 区, 臂)["已用速"] == 10.0

    # 降速后正例：10 + 20 = 30 ≤ 50，须绿
    m = zone_speed_gate.移动(连接器, 区, 臂, 20)
    assert m["ok"] is True
    assert m["已用速"] == 30.0
