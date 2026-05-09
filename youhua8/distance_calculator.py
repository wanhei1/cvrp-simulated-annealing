#!/usr/bin/env python3
"""
距离计算工具
支持标准欧几里得距离和缩放距离，用于兼容不同测试场景
"""

import math


class DistanceCalculator:
    """距离计算器，支持多种距离函数"""

    def __init__(self, method="euclidean", scale_factor=1.0, rounding="round"):
        """
        初始化距离计算器

        参数：
            method: 使用的距离计算方法
                - "euclidean": 欧几里得距离
                - "manhattan": 曼哈顿距离
            scale_factor: 距离缩放因子，默认为1.0（不缩放）
            rounding: 取整方式
                - "round": 四舍五入
                - "floor": 向下取整
                - "ceiling": 向上取整
                - "none": 不取整，保留浮点数
        """
        self.method = method
        self.scale_factor = scale_factor
        self.rounding = rounding

    def calculate(self, p1, p2):
        """计算两点之间的距离"""
        if self.method == "euclidean":
            distance = math.hypot(p1[0] - p2[0], p1[1] - p2[1])
        elif self.method == "manhattan":
            distance = abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])
        else:
            raise ValueError(f"不支持的距离计算方法: {self.method}")

        # 应用缩放因子
        distance *= self.scale_factor

        # 应用取整方法
        if self.rounding == "round":
            return int(round(distance))
        elif self.rounding == "floor":
            return int(distance)
        elif self.rounding == "ceiling":
            return math.ceil(distance)
        else:
            return distance

    def get_name(self):
        """返回当前计算方法的描述名称"""
        scale_str = f"×{self.scale_factor}" if self.scale_factor != 1.0 else ""
        round_str = f"-{self.rounding}" if self.rounding != "round" else ""
        return f"{self.method}{scale_str}{round_str}"


def total_distance(routes, coords, calculator=None):
    """
    计算路线的总距离

    参数：
        routes: 路线列表，每个路线是节点ID的列表
        coords: 节点坐标列表
        calculator: 距离计算器，如果为None则使用标准欧几里得距离
    """
    if calculator is None:
        calculator = DistanceCalculator()

    distance = 0
    for route in routes:
        if len(route) == 0:
            continue
        prev = 0  # 从仓库开始
        for node in route:
            distance += calculator.calculate(coords[prev], coords[node])
            prev = node
        # 返回仓库
        distance += calculator.calculate(coords[prev], coords[0])
    return distance


def test_calculator():
    """测试距离计算器"""
    p1 = (30, 40)
    p2 = (42, 41)

    # 测试不同的计算方法
    calculators = [
        DistanceCalculator("euclidean", 1.0, "round"),  # 标准欧几里得
        DistanceCalculator("euclidean", 1.0, "floor"),  # 向下取整
        DistanceCalculator("euclidean", 1.0, "ceiling"),  # 向上取整
        DistanceCalculator("manhattan", 1.0, "round"),  # 曼哈顿
        DistanceCalculator("euclidean", 0.2, "round"),  # 缩放0.2倍
        DistanceCalculator("euclidean", 0.5, "round"),  # 缩放0.5倍
    ]

    print("距离计算器测试:")
    print(f"点1: {p1}, 点2: {p2}")

    for calc in calculators:
        print(f"{calc.get_name()}: {calc.calculate(p1, p2)}")


if __name__ == "__main__":
    test_calculator()
