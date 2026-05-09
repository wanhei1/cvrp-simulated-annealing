#!/usr/bin/env python3
"""检查坐标读取是否正确"""

from main import load_all_instances


def check_coordinates():
    """检查坐标读取"""
    print("=== 检查坐标读取 ===")

    # 手动解析instance 0的坐标
    expected_coords = {
        0: (0, 0),  # 仓库
        1: (30, 40),
        2: (37, 52),
        3: (49, 49),
        4: (52, 64),
        5: (31, 62),
        6: (52, 33),
        7: (42, 41),
        8: (52, 41),
        9: (57, 58),
        10: (62, 42),
        11: (42, 57),
        12: (27, 68),
        13: (43, 67),
        14: (58, 48),
        15: (58, 27),
        16: (37, 69),
    }

    expected_demands = {
        0: 0,  # 仓库
        1: 0,
        2: 19,
        3: 30,
        4: 16,
        5: 23,
        6: 11,
        7: 31,
        8: 15,
        9: 28,
        10: 8,
        11: 8,
        12: 7,
        13: 14,
        14: 6,
        15: 19,
        16: 11,
    }

    # 加载数据
    all_instances = load_all_instances("CVRP-test-5.txt")
    coords, demands, capacity = all_instances[0][:3]

    print(f"期望容量: 35, 实际容量: {capacity}")

    print("\n=== 坐标对比 ===")
    for i in range(17):  # 0-16
        expected = expected_coords[i]
        actual = coords[i] if i < len(coords) else "缺失"
        match = "✓" if actual == expected else "✗"
        print(f"节点 {i}: 期望 {expected}, 实际 {actual} {match}")

    print("\n=== 需求对比 ===")
    for i in range(17):  # 0-16
        expected = expected_demands[i]
        actual = demands[i] if i < len(demands) else "缺失"
        match = "✓" if actual == expected else "✗"
        print(f"节点 {i}: 期望 {expected}, 实际 {actual} {match}")


if __name__ == "__main__":
    check_coordinates()
