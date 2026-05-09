#!/usr/bin/env python3
"""
简单测试模拟退火算法的固定迭代次数
"""

import sys
import os

sys.path.append("src")

from simulated_annealing import SimulatedAnnealing

# 创建简单的测试数据
coordinates = {1: (0, 0), 2: (1, 1), 3: (2, 0), 4: (1, -1)}
demands = {1: 0, 2: 5, 3: 5, 4: 5}  # 节点1是配送中心
capacity = 10
num_vehicles = 2

# 计算距离矩阵
distance_matrix = {}
for i in coordinates:
    for j in coordinates:
        if i != j:
            x1, y1 = coordinates[i]
            x2, y2 = coordinates[j]
            distance_matrix[(i, j)] = ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5

# 创建简单的初始解
initial_solution = [[1, 2, 1], [1, 3, 4, 1]]

print("测试固定迭代次数")
print("每个温度固定10000次迭代")

# 创建SA求解器
sa = SimulatedAnnealing(
    coordinates=coordinates,
    demands=demands,
    capacity=capacity,
    num_vehicles=num_vehicles,
    distance_matrix=distance_matrix,
    initial_temp=100.0,
    final_temp=0.1,
    cooling_rate=0.9,
    max_iterations_per_temp=10000,  # 固定10000次
    max_time=30.0,
)

# 求解
best_solution, best_cost = sa.solve(initial_solution)
stats = sa.get_statistics()

print(f"总迭代次数: {stats['iterations']}")
print(f"运行时间: {stats['runtime']:.2f}s")
print(f"最优成本: {best_cost:.2f}")

# 计算预期迭代次数
temp_changes = 0
temp = 100.0
while temp > 0.1:
    temp *= 0.9
    temp_changes += 1

expected_iterations = temp_changes * 10000
print(f"预期迭代次数: {expected_iterations} (温度变化次数: {temp_changes})")
print(f"实际/预期比例: {stats['iterations'] / expected_iterations:.3f}")

print("测试完成 - 验证每个温度的迭代次数是固定的10000次")
