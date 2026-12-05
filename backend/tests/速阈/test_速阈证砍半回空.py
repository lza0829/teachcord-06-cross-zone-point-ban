"""速阈证砍半回空：半写的证字段缺半，核证须回空，移动须拒。"""
from __future__ import annotations

from app.modules import zone_speed_gate


def test_速阈证砍半回空(zone_speed_ok, 连接器):
    区, 臂 = zone_speed_ok["区号"], zone_speed_ok["臂号"]

    # 砍半写入，账仍指向它
    半 = zone_speed_gate.半写证(连接器, 区, 臂)
    assert 半["ok"] is True

    证 = zone_speed_gate.核证(连接器, 区, 臂)
    assert 证["有无"] is False
    assert 证["完整"] is False
    assert 证["证号"] is None

    # 半写后禁假超速：证缺半即视同无证，任何移动都拒，且不给「区速超限」假色
    r = zone_speed_gate.移动(连接器, 区, 臂, 1)
    assert r["ok"] is False
    assert r["错码"] == "无速阈证"

    # 回滚半写：账指回原有效证，核证复原
    回 = zone_speed_gate.回滚半写(连接器, 区, 臂)
    assert 回["速阈号"] == 半["原速阈号"]
    证2 = zone_speed_gate.核证(连接器, 区, 臂)
    assert 证2["有无"] is True
    assert 证2["证号"] == 半["原速阈号"]
