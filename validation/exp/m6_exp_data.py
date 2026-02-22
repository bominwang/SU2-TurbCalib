"""ONERA M6 机翼表面压力分布实验数据

数据来源: AGARD AR-138, Schmitt & Charpin (1979)
Test 2308: Ma=0.8395, AoA=3.06 deg, Re=11.7e6

7 个展向截面 (y/b = 0.20, 0.44, 0.65, 0.80, 0.90, 0.96, 0.99)
每个截面包含上下表面的 X/L 和 Cp 数据
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from numpy.typing import NDArray


@dataclass
class M6SectionData:
    """单个展向截面的 Cp 分布数据"""
    section_id: int                  # 截面编号 (1-7)
    y_over_b: float                  # 展向位置 y/b
    x_lower: NDArray[np.float64]     # 下表面 X/L, 从前缘到后缘排列
    cp_lower: NDArray[np.float64]    # 下表面 Cp
    x_upper: NDArray[np.float64]     # 上表面 X/L, 从前缘到后缘排列
    cp_upper: NDArray[np.float64]    # 上表面 Cp

    @property
    def n_lower(self) -> int:
        return len(self.x_lower)

    @property
    def n_upper(self) -> int:
        return len(self.x_upper)


@dataclass
class M6ExpData:
    """ONERA M6 机翼实验数据容器 (Test 2308)"""
    mach: float = 0.8395
    alpha_deg: float = 3.06
    reynolds: float = 11.7e6
    sections: list[M6SectionData] = field(default_factory=list)

    def __getitem__(self, section_id: int) -> M6SectionData:
        """按截面编号 (1-based) 获取"""
        for s in self.sections:
            if s.section_id == section_id:
                return s
        raise KeyError(f"Section {section_id} not found")

    @property
    def n_sections(self) -> int:
        return len(self.sections)

    @property
    def yb_values(self) -> list[float]:
        """返回所有截面的 y/b 值"""
        return [s.y_over_b for s in self.sections]


def _parse_tecplot(filepath: Path) -> M6ExpData:
    """解析 Tecplot 格式的 M6 实验数据

    文件结构:
      - TITLE 行含 Ma, AoA, Re
      - VARIABLES 行
      - 多个 ZONE 块, 每个对应一个展向截面
      - 每个 ZONE 内: 先下表面 (NP 从大到 1, TE->LE), 再上表面 (NP 从最大到中间, LE->TE)
    """
    lines = filepath.read_text(encoding="utf-8").splitlines()

    # 解析标题行
    title_line = lines[0]
    title_match = re.search(
        r"TEST\s+\d+\s+([\d.]+)\s+([\d.]+)\s+([\d.Ee+\-]+)", title_line
    )
    if title_match:
        mach = float(title_match.group(1))
        alpha = float(title_match.group(2))
        reynolds = float(title_match.group(3))
    else:
        mach, alpha, reynolds = 0.8395, 3.06, 11.7e6

    data = M6ExpData(mach=mach, alpha_deg=alpha, reynolds=reynolds)

    i = 0
    section_count = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.upper().startswith("ZONE"):
            section_count += 1
            # 提取点数 I
            zone_match = re.search(r"I\s*=\s*(\d+)", line, re.IGNORECASE)
            if zone_match is None:
                raise ValueError(f"Cannot parse ZONE header: {line}")
            n_points = int(zone_match.group(1))

            # 读取数据点: NP, X/L, Y/b, Z/L, Cp
            points: list[tuple[int, float, float, float, float]] = []
            for _ in range(n_points):
                i += 1
                vals = lines[i].split()
                np_id = int(vals[0])
                x_l = float(vals[1])
                y_b = float(vals[2])
                z_l = float(vals[3])
                cp = float(vals[4])
                points.append((np_id, x_l, y_b, z_l, cp))

            # 以 NP=1 为分界, 分离上下表面
            # 文件顺序: 下表面 NP 递减到 1 (TE->LE), 上表面 NP 递减 (LE->TE)
            split_idx = next(
                j for j, p in enumerate(points) if p[0] == 1
            ) + 1

            lower_raw = points[:split_idx]   # TE->LE
            upper_raw = points[split_idx:]   # LE->TE

            # 反转下表面使其从 LE 到 TE
            lower_raw.reverse()

            y_b_val = points[0][2]

            section = M6SectionData(
                section_id=section_count,
                y_over_b=round(y_b_val, 4),
                x_lower=np.array([p[1] for p in lower_raw]),
                cp_lower=np.array([p[4] for p in lower_raw]),
                x_upper=np.array([p[1] for p in upper_raw]),
                cp_upper=np.array([p[4] for p in upper_raw]),
            )
            data.sections.append(section)
        i += 1

    return data


# ---- 标称展向位置 (AGARD) ----
NOMINAL_YB = {1: 0.20, 2: 0.44, 3: 0.65, 4: 0.80, 5: 0.90, 6: 0.95, 7: 0.99}


def load_m6_exp_data(dat_file: str | Path | None = None) -> M6ExpData:
    """加载 M6 实验数据

    Parameters
    ----------
    dat_file : 数据文件路径, 默认使用同目录下的 m6_test2308.dat

    Returns
    -------
    M6ExpData 实例, 包含 7 个截面的上下表面 Cp 数据
    """
    if dat_file is None:
        dat_file = Path(__file__).parent / "m6_test2308.dat"
    return _parse_tecplot(Path(dat_file))


if __name__ == "__main__":
    exp = load_m6_exp_data()
    print(f"ONERA M6 Wing Test 2308")
    print(f"Ma={exp.mach}, AoA={exp.alpha_deg} deg, Re={exp.reynolds:.2e}")
    print(f"Sections: {exp.n_sections}")
    for s in exp.sections:
        print(
            f"  Section {s.section_id}: y/b={s.y_over_b:.2f}, "
            f"lower={s.n_lower} pts, upper={s.n_upper} pts"
        )
