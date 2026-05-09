#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试模拟退火算法的固定迭代次数
验证每个温度下的迭代次数是固定值，不会根据问题规模自适应
"""

import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from vrp_solver import VRPSolver
from data_loader import DataLoader


def test_fixed_iterations():
    """测试固定迭代次数"""
    print("=" * 60)
    print("测试模拟退火算法的固定迭代次数")
    print("=" * 60)

    # 加载数据
    data_path = "data/CVRP-test-5.txt"
    instances = DataLoader.load_vrp_file(data_path)[:3]  # 只取前3个实例

    for i, instance in enumerate(instances):
        print(f"\n测试实例 {i}: 节点数={instance.num_nodes}")

        # 创建求解器
        solver = VRPSolver()

        # 求解并获取统计信息
        best_solution, best_cost, statistics = solver.solve_instance(
            instance, verbose=False
        )

        iterations = statistics["iterations"]
        runtime = statistics["runtime"]

        print(f"  总迭代次数: {iterations}")
        print(f"  运行时间: {runtime:.2f}s")
        print(f"  最优成本: {best_cost:.2f}")

        # 估算温度变化次数（基于冷却率和温度范围）
        initial_temp = 1000.0
        final_temp = 0.1
        cooling_rate = 0.95

        temp_changes = 0
        temp = initial_temp
        while temp > final_temp:
            temp *= cooling_rate
            temp_changes += 1

        expected_iterations = temp_changes * 100  # 每个温度100次迭代
        print(f"  预期迭代次数: {expected_iterations} (温度变化次数: {temp_changes})")
        print(f"  实际/预期比例: {iterations / expected_iterations:.3f}")

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


if __name__ == "__main__":
    test_fixed_iterations()
