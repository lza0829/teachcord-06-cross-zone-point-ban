"""速阈验收夹具：zone_speed_ok / zone_speed_torn。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pytest

from app.db import 连接, 库路径
from app.modules import 教索栈, zone_speed_gate

区 = "区甲"
臂 = "臂甲"


def _重建(上限: float = 50.0, 已用速: float = 40.0, 撕: bool = False) -> dict:
    if 库路径.exists():
        库路径.unlink()
    c = 连接()
    教索栈.初始化(c)
    教索栈.清场归零(c)
    zone_speed_gate.播种(c, 区, 臂, 上限, 已用速, "待移")
    证 = zone_speed_gate.核证(c, 区, 臂)
    if 撕:
        zone_speed_gate.撕证(c, 证["证号"])
    c.close()
    return {"区号": 区, "臂号": 臂, "上限": 上限, "已用速": 已用速, "证号": 证["证号"]}


@pytest.fixture()
def zone_speed_ok() -> dict:
    """区内臂甲待移，有效速阈证，已用速 40 / 上限 50。"""
    return _重建(上限=50.0, 已用速=40.0)


@pytest.fixture()
def zone_speed_torn() -> dict:
    """区内臂甲待移，但速阈证已撕，核证回空。"""
    return _重建(上限=50.0, 已用速=40.0, 撕=True)


@pytest.fixture()
def 连接器():
    c = 连接()
    try:
        yield c
    finally:
        c.close()
