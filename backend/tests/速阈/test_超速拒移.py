"""超速拒移：区内移动若越过区速上限，必须被拒，且不得把水位抬高。"""
from __future__ import annotations

from app.modules import zone_speed_gate


def test_超速拒移(zone_speed_ok, 连接器):
    # 已用 40 / 上限 50；再移 60 必超上限
    r = zone_speed_gate.移动(连接器, zone_speed_ok["区号"], zone_speed_ok["臂号"], 60)
    assert r["ok"] is False
    assert r["错码"] == "区速超限"

    # 超速被拒后水位不动，仍停在 40
    assert zone_speed_gate.核证(
        连接器, zone_speed_ok["区号"], zone_speed_ok["臂号"]
    )["已用速"] == 40.0
    账 = zone_speed_gate.全部账(连接器)
    assert len(账) == 1
    assert 账[0]["已用速"] == 40.0

    # 拒行样张落了一条，结果=拒
    样张 = zone_speed_gate.拒行样张(连接器, zone_speed_ok["区号"], zone_speed_ok["臂号"])
    assert len(样张) == 1
    assert 样张[0]["结果"] == "拒"
    assert 样张[0]["速"] == 60.0
