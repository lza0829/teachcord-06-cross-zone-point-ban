"""撕证后再超速红：证被撕后核证回空，超速一律红；邻区速阈票不得串。"""
from __future__ import annotations

from app.modules import zone_speed_gate


def test_撕证后再超速红(zone_speed_torn, 连接器):
    区, 臂 = zone_speed_torn["区号"], zone_speed_torn["臂号"]

    # 证已撕 → 核证回空
    证 = zone_speed_gate.核证(连接器, 区, 臂)
    assert 证["有无"] is False

    # 撕证后无论快慢，都是「无速阈证」红，而不是绿
    assert zone_speed_gate.移动(连接器, 区, 臂, 60)["错码"] == "无速阈证"
    assert zone_speed_gate.移动(连接器, 区, 臂, 1)["错码"] == "无速阈证"

    # 邻区速阈票禁串：给区乙臂甲发证并撕，区甲的核证不受影响（依旧空）
    zone_speed_gate.播种(连接器, "区乙", "臂甲", 50.0, 0.0, "待移")
    zone_speed_gate.撕证(
        连接器, zone_speed_gate.核证(连接器, "区乙", "臂甲")["证号"]
    )
    assert zone_speed_gate.核证(连接器, 区, 臂)["有无"] is False
    assert zone_speed_gate.移动(连接器, 区, 臂, 1)["错码"] == "无速阈证"
    # 区乙自己的票撕了，也一样红
    assert zone_speed_gate.移动(连接器, "区乙", "臂甲", 1)["错码"] == "无速阈证"
