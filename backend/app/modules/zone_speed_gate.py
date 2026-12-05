"""区速节流模块。

题面只认「区速上限」：围栏区内点动移动不得越过上限；步阈耗尽是关节计数故事，
不掺入本模块。

选定的落法（择一而行，避免各说各话）：
    围栏区侧记账已用速。`速阈账` 按 (区号, 臂号) 记账 `已用速` 与 `上限`，
    `速阈证` 由账里的 `速阈号` 指向。点动指令不携带速阈证；关节态只在同一事务里
    做镜像展示，绝不独立授权。核证与移动都只读围栏区侧的账。

对外口径：
    速阈证含 区号、臂号、已用速、上限、证号；
    无证（缺、半写、撕）一律回空，超速不得为绿。
"""
from __future__ import annotations

import hashlib
import time
import uuid


DDL = """
CREATE TABLE IF NOT EXISTS 速阈证 (
  证号 TEXT PRIMARY KEY,
  区号 TEXT NOT NULL,
  臂号 TEXT NOT NULL,
  已用速 REAL,
  上限 REAL,
  态 TEXT NOT NULL,
  时 REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS 速阈账 (
  区号 TEXT NOT NULL,
  臂号 TEXT NOT NULL,
  已用速 REAL NOT NULL,
  上限 REAL NOT NULL,
  速阈号 TEXT,
  态 TEXT NOT NULL,
  更新时 REAL NOT NULL,
  PRIMARY KEY (区号, 臂号)
);
CREATE TABLE IF NOT EXISTS 速阈移 (
  移号 TEXT PRIMARY KEY,
  区号 TEXT NOT NULL,
  臂号 TEXT NOT NULL,
  速阈号 TEXT,
  速 REAL NOT NULL,
  已用速 REAL NOT NULL,
  上限 REAL NOT NULL,
  结果 TEXT NOT NULL,
  时 REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS 速阈半写 (
  键 TEXT PRIMARY KEY,
  脏 INTEGER NOT NULL
);
"""


def 初始化(c) -> None:
    c.executescript(DDL)
    c.commit()


def _now() -> float:
    return time.time()


def _摘要(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def _取账(c, 区号: str, 臂号: str):
    return c.execute(
        "SELECT * FROM 速阈账 WHERE 区号=? AND 臂号=?", (区号, 臂号)
    ).fetchone()


def _取有效证(c, 区号: str, 臂号: str, 速阈号: str | None):
    """围栏区侧账指向的证；不完整/撕毁/邻区错串一律当无证。"""
    if not 速阈号:
        return None
    证 = c.execute("SELECT * FROM 速阈证 WHERE 证号=?", (速阈号,)).fetchone()
    if 证 is None:
        return None
    if 证["态"] != "有效":
        return None
    if not 证["证号"] or not 证["区号"] or not 证["臂号"]:
        return None
    if 证["已用速"] is None or 证["上限"] is None:
        return None
    # 邻区速阈票禁串：证上的区号/臂号须与账一致
    if 证["区号"] != 区号 or 证["臂号"] != 臂号:
        return None
    return 证


def 发证(
    c,
    区号: str,
    臂号: str,
    上限: float,
    已用速: float = 0.0,
    *,
    态: str = "有效",
    commit: bool = True,
) -> dict:
    """按 (区号, 臂号) 发一张速阈证，并把围栏区账指向它。"""
    上限 = float(上限)
    已用速 = float(已用速)
    if 上限 < 0:
        raise ValueError("速阈上限须非负")
    if 已用速 < 0:
        raise ValueError("已用速须非负")
    if 已用速 > 上限:
        raise ValueError("已用速不得超上限")
    证号 = f"速阈证-{区号}-{臂号}-{uuid.uuid4().hex[:8]}"
    ts = _now()
    c.execute(
        "INSERT INTO 速阈证(证号,区号,臂号,已用速,上限,态,时) VALUES(?,?,?,?,?,?,?)",
        (证号, 区号, 臂号, 已用速, 上限, 态, ts),
    )
    旧 = _取账(c, 区号, 臂号)
    if 旧 is None:
        c.execute(
            "INSERT INTO 速阈账(区号,臂号,已用速,上限,速阈号,态,更新时) VALUES(?,?,?,?,?,?,?)",
            (区号, 臂号, 已用速, 上限, 证号, "待移", ts),
        )
    else:
        c.execute(
            "UPDATE 速阈账 SET 已用速=?,上限=?,速阈号=?,态=?,更新时=? "
            "WHERE 区号=? AND 臂号=?",
            (已用速, 上限, 证号, 态 if 态 == "有效" else "待移", ts, 区号, 臂号),
        )
    c.execute("UPDATE 围栏区 SET 速阈号=? WHERE 区号=?", (证号, 区号))
    c.execute(
        "UPDATE 关节态 SET 速阈号=?,速阈区=? WHERE 臂号=?", (证号, 区号, 臂号)
    )
    if commit:
        c.commit()
    return {
        "ok": True,
        "证号": 证号,
        "区号": 区号,
        "臂号": 臂号,
        "已用速": 已用速,
        "上限": 上限,
    }


def 播种(
    c,
    区号: str = "区甲",
    臂号: str = "臂甲",
    上限: float = 50.0,
    已用速: float = 40.0,
    态: str = "待移",
) -> dict:
    """seed 区内臂甲待移：重建该区该臂一张有效证与一本账。"""
    c.execute("DELETE FROM 速阈账 WHERE 区号=? AND 臂号=?", (区号, 臂号))
    c.execute("DELETE FROM 速阈证 WHERE 区号=? AND 臂号=?", (区号, 臂号))
    r = 发证(c, 区号, 臂号, 上限, 已用速, 态="有效", commit=False)
    c.execute(
        "UPDATE 速阈账 SET 态=? WHERE 区号=? AND 臂号=?", (态, 区号, 臂号)
    )
    c.commit()
    r["账态"] = 态
    return r


def 核证(c, 区号: str, 臂号: str) -> dict:
    """按题面核速阈证；缺证、半写、撕证一律回空。"""
    账 = _取账(c, 区号, 臂号)
    速阈号 = 账["速阈号"] if 账 else None
    证 = _取有效证(c, 区号, 臂号, 速阈号)
    空 = {
        "区号": 区号,
        "臂号": 臂号,
        "速阈号": 速阈号,
        "证号": None,
        "有无": False,
        "完整": False,
        "已用速": None,
        "上限": None,
    }
    if 证 is None:
        return 空
    return {
        "区号": 区号,
        "臂号": 臂号,
        "速阈号": 速阈号,
        "证号": 证["证号"],
        "有无": True,
        "完整": True,
        "已用速": 证["已用速"],
        "上限": 证["上限"],
    }


def _记拒(c, 账, 速: float, 原因: str) -> str:
    移号 = f"速阈移-拒-{账['区号']}-{账['臂号']}-{uuid.uuid4().hex[:8]}"
    c.execute(
        "INSERT INTO 速阈移(移号,区号,臂号,速阈号,速,已用速,上限,结果,时) "
        "VALUES(?,?,?,?,?,?,?,?,?)",
        (
            移号,
            账["区号"],
            账["臂号"],
            账["速阈号"],
            速,
            float(账["已用速"]),
            float(账["上限"]),
            "拒",
            _now(),
        ),
    )
    return 原因


def _旁听(c, 区号: str, 臂号: str, 已用速: float) -> None:
    """录点链旁听、传感册旁听：只随账记一行旁观，不参与节流。"""
    ts = _now()
    序 = c.execute("SELECT COALESCE(MAX(序),0)+1 FROM 录点链").fetchone()[0]
    c.execute(
        "INSERT INTO 录点链(点号,臂号,位姿摘要,序,态) VALUES(?,?,?,?,?)",
        (
            f"旁听-{区号}-{臂号}-{uuid.uuid4().hex[:8]}",
            臂号,
            _摘要(f"旁听-{区号}-{臂号}-{已用速}-{ts}"),
            序,
            "旁听",
        ),
    )
    c.execute(
        "INSERT INTO 传感册(传感号,臂号,读数摘要,时) VALUES(?,?,?,?)",
        (
            f"速阈感-{区号}-{臂号}-{uuid.uuid4().hex[:8]}",
            臂号,
            _摘要(f"区速-{区号}-{臂号}-{已用速}"),
            ts,
        ),
    )


def 移动(c, 区号: str, 臂号: str, 速: float) -> dict:
    """区内点动移动。只认围栏区侧记账；超上限即拒，无证即拒。"""
    速 = float(速)
    if 速 < 0:
        raise ValueError("速须非负")
    c.execute("BEGIN IMMEDIATE")
    try:
        账 = _取账(c, 区号, 臂号)
        if 账 is None:
            c.rollback()
            return {"ok": False, "错码": "无速阈证", "区号": 区号, "臂号": 臂号}
        证 = 核证(c, 区号, 臂号)
        if not 证["有无"]:
            _记拒(c, 账, 速, "无速阈证")
            c.commit()
            return {
                "ok": False,
                "错码": "无速阈证",
                "区号": 区号,
                "臂号": 臂号,
                "速阈号": 账["速阈号"],
            }
        已用再 = float(账["已用速"]) + 速
        if 已用再 > float(账["上限"]):
            _记拒(c, 账, 速, "区速超限")
            c.commit()
            return {
                "ok": False,
                "错码": "区速超限",
                "区号": 区号,
                "臂号": 臂号,
                "速阈号": 账["速阈号"],
                "已用速": 账["已用速"],
                "上限": 账["上限"],
            }
        ts = _now()
        摘要 = _摘要(f"区速-{区号}-{臂号}-{已用再}-{ts}")
        # 移动与证写入同成败：一次事务里落账、落证、落关节镜、落围栏镜
        c.execute(
            "UPDATE 速阈账 SET 已用速=?,态='动',更新时=? WHERE 区号=? AND 臂号=?",
            (已用再, ts, 区号, 臂号),
        )
        c.execute(
            "UPDATE 速阈证 SET 已用速=? WHERE 证号=?", (已用再, 账["速阈号"])
        )
        c.execute(
            "UPDATE 关节态 SET 当前摘要=?,更新时=?,速阈号=?,速阈区=? WHERE 臂号=?",
            (摘要, ts, 账["速阈号"], 区号, 臂号),
        )
        c.execute("UPDATE 围栏区 SET 速阈号=? WHERE 区号=?", (账["速阈号"], 区号))
        c.execute(
            "INSERT INTO 速阈移(移号,区号,臂号,速阈号,速,已用速,上限,结果,时) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (
                f"速阈移-成-{区号}-{臂号}-{uuid.uuid4().hex[:8]}",
                区号,
                臂号,
                账["速阈号"],
                速,
                已用再,
                float(账["上限"]),
                "成",
                ts,
            ),
        )
        _旁听(c, 区号, 臂号, 已用再)
        c.commit()
        return {
            "ok": True,
            "区号": 区号,
            "臂号": 臂号,
            "速阈号": 账["速阈号"],
            "速": 速,
            "已用速": 已用再,
            "上限": 账["上限"],
        }
    except Exception:
        c.rollback()
        raise


def 降速(c, 区号: str, 臂号: str, 至速: float) -> dict:
    """降速：把已用速水位往下回翻，随后正例可移。"""
    至速 = float(至速)
    if 至速 < 0:
        raise ValueError("降速须非负")
    c.execute("BEGIN IMMEDIATE")
    try:
        账 = _取账(c, 区号, 臂号)
        if 账 is None:
            c.rollback()
            return {"ok": False, "错码": "无速阈证", "区号": 区号, "臂号": 臂号}
        证 = 核证(c, 区号, 臂号)
        if not 证["有无"]:
            c.rollback()
            return {
                "ok": False,
                "错码": "无速阈证",
                "区号": 区号,
                "臂号": 臂号,
                "速阈号": 账["速阈号"],
            }
        if 至速 > float(账["已用速"]):
            c.rollback()
            return {
                "ok": False,
                "错码": "降速越界",
                "区号": 区号,
                "臂号": 臂号,
                "已用速": 账["已用速"],
            }
        ts = _now()
        c.execute(
            "UPDATE 速阈账 SET 已用速=?,态='动',更新时=? WHERE 区号=? AND 臂号=?",
            (至速, ts, 区号, 臂号),
        )
        c.execute(
            "UPDATE 速阈证 SET 已用速=? WHERE 证号=?", (至速, 账["速阈号"])
        )
        c.execute(
            "UPDATE 关节态 SET 当前摘要=?,更新时=?,速阈号=?,速阈区=? WHERE 臂号=?",
            (_摘要(f"区速-降-{区号}-{臂号}-{至速}-{ts}"), ts, 账["速阈号"], 区号, 臂号),
        )
        c.execute("UPDATE 围栏区 SET 速阈号=? WHERE 区号=?", (账["速阈号"], 区号))
        c.execute(
            "INSERT INTO 速阈移(移号,区号,臂号,速阈号,速,已用速,上限,结果,时) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (
                f"速阈移-降-{区号}-{臂号}-{uuid.uuid4().hex[:8]}",
                区号,
                臂号,
                账["速阈号"],
                至速,
                至速,
                float(账["上限"]),
                "降",
                ts,
            ),
        )
        c.commit()
        return {
            "ok": True,
            "区号": 区号,
            "臂号": 臂号,
            "速阈号": 账["速阈号"],
            "已用速": 至速,
            "上限": 账["上限"],
        }
    except Exception:
        c.rollback()
        raise


def 撕证(c, 证号: str) -> dict:
    c.execute("UPDATE 速阈证 SET 态='撕' WHERE 证号=?", (证号,))
    c.commit()
    return {"ok": True, "证号": 证号, "态": "撕"}


def 半写证(c, 区号: str, 臂号: str) -> dict:
    """模拟速阈证半写：字段缺半，账仍指向它，但核证回空。"""
    账 = _取账(c, 区号, 臂号)
    原速阈号 = 账["速阈号"] if 账 else None
    证号 = f"速阈证-半-{区号}-{臂号}-{uuid.uuid4().hex[:8]}"
    ts = _now()
    c.execute(
        "INSERT INTO 速阈证(证号,区号,臂号,已用速,上限,态,时) "
        "VALUES(?,?,?,NULL,NULL,'半',?)",
        (证号, 区号, 臂号, ts),
    )
    if 账 is None:
        c.execute(
            "INSERT INTO 速阈账(区号,臂号,已用速,上限,速阈号,态,更新时) "
            "VALUES(?,?,?,?,?,?,?)",
            (区号, 臂号, 0.0, 0.0, 证号, "半写", ts),
        )
    else:
        c.execute(
            "UPDATE 速阈账 SET 速阈号=?,态='半写',更新时=? WHERE 区号=? AND 臂号=?",
            (证号, ts, 区号, 臂号),
        )
    c.execute(
        "INSERT OR REPLACE INTO 速阈半写(键,脏) VALUES(?,1)",
        (f"{区号}/{臂号}",),
    )
    c.commit()
    return {"ok": True, "证号": 证号, "原速阈号": 原速阈号, "半写": True}


def 回滚半写(c, 区号: str, 臂号: str) -> dict:
    """撤掉半写证，把账指回最近一张有效证。"""
    c.execute(
        "DELETE FROM 速阈证 WHERE 区号=? AND 臂号=? AND 态='半'", (区号, 臂号)
    )
    证 = c.execute(
        "SELECT * FROM 速阈证 WHERE 区号=? AND 臂号=? AND 态='有效' "
        "ORDER BY 时 DESC LIMIT 1",
        (区号, 臂号),
    ).fetchone()
    if 证 is None:
        c.execute(
            "UPDATE 速阈账 SET 速阈号=NULL,态='待移' WHERE 区号=? AND 臂号=?",
            (区号, 臂号),
        )
        c.execute("DELETE FROM 速阈半写 WHERE 键=?", (f"{区号}/{臂号}",))
        c.commit()
        return {"ok": True, "区号": 区号, "臂号": 臂号, "速阈号": None}
    c.execute(
        "UPDATE 速阈账 SET 速阈号=?,态='待移' WHERE 区号=? AND 臂号=?",
        (证["证号"], 区号, 臂号),
    )
    c.execute("DELETE FROM 速阈半写 WHERE 键=?", (f"{区号}/{臂号}",))
    c.commit()
    return {"ok": True, "区号": 区号, "臂号": 臂号, "速阈号": 证["证号"]}


def 全部账(c) -> list[dict]:
    rows = c.execute("SELECT * FROM 速阈账 ORDER BY 区号,臂号").fetchall()
    return [dict(r) for r in rows]


def 教索核列(c) -> list[dict]:
    """教索核的速阈列：区号、臂号、速阈号、速阈证有无、已用速、上限。"""
    出 = []
    for 行 in c.execute("SELECT * FROM 速阈账 ORDER BY 区号,臂号").fetchall():
        证 = 核证(c, 行["区号"], 行["臂号"])
        出.append(
            {
                "区号": 行["区号"],
                "臂号": 行["臂号"],
                "速阈号": 行["速阈号"],
                "速阈证有无": 证["有无"],
                "已用速": 行["已用速"],
                "上限": 行["上限"],
            }
        )
    return 出


def 拒行样张(c, 区号: str | None = None, 臂号: str | None = None) -> list[dict]:
    """超速拒行样张，按区号加臂号过滤。"""
    sql = "SELECT * FROM 速阈移 WHERE 结果='拒'"
    args: list = []
    if 区号:
        sql += " AND 区号=?"
        args.append(区号)
    if 臂号:
        sql += " AND 臂号=?"
        args.append(臂号)
    sql += " ORDER BY 时"
    return [dict(r) for r in c.execute(sql, args).fetchall()]
