#!/usr/bin/env python3
"""分析不同的距离计算方法"""

import math
from main import load_all_instances


def test_various_distance_calculations():
    """测试各种不同的距离计算方法"""
    print("=== 测试不同的距离计算方法 ===")

    # 加载实例数据
    all_instances = load_all_instances("CVRP-test-5.txt")
    coords, demands, capacity = all_instances[0][:3]

    # 定义各种距离计算函数
    def euclidean_rounded(p1, p2):
        """当前使用的方法：欧几里得距离，四舍五入到整数"""
        return int(round(math.hypot(p1[0] - p2[0], p1[1] - p2[1])))

    def euclidean_floor(p1, p2):
        """欧几里得距离，向下取整"""
        return int(math.hypot(p1[0] - p2[0], p1[1] - p2[1]))

    def euclidean_ceiling(p1, p2):
        """欧几里得距离，向上取整"""
        return math.ceil(math.hypot(p1[0] - p2[0], p1[1] - p2[1]))

    def manhattan(p1, p2):
        """曼哈顿距离"""
        return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])

    def scaled_euclidean(p1, p2, scale=0.1):
        """缩放的欧几里得距离"""
        return int(round(math.hypot(p1[0] - p2[0], p1[1] - p2[1]) * scale))

    # 计算所有节点对之间的总距离
    distance_methods = {
        "欧几里得(四舍五入)": euclidean_rounded,
        "欧几里得(向下取整)": euclidean_floor,
        "欧几里得(向上取整)": euclidean_ceiling,
        "曼哈顿": manhattan,
        "缩放欧几里得(0.1)": lambda p1, p2: scaled_euclidean(p1, p2, 0.1),
        "缩放欧几里得(0.2)": lambda p1, p2: scaled_euclidean(p1, p2, 0.2),
        "缩放欧几里得(0.3)": lambda p1, p2: scaled_euclidean(p1, p2, 0.3),
        "缩放欧几里得(0.4)": lambda p1, p2: scaled_euclidean(p1, p2, 0.4),
        "缩放欧几里得(0.5)": lambda p1, p2: scaled_euclidean(p1, p2, 0.5),
    }

    # 计算从仓库到所有节点的总距离（单向）
    print("\n从仓库到所有节点的单向距离:")
    depot = coords[0]
    for name, dist_func in distance_methods.items():
        total = 0
        for i in range(1, len(coords)):
            total += dist_func(depot, coords[i])
        print(f"{name}: {total}")

    # 找到距离和最接近450的方法
    target = 450
    best_method_name = None
    best_method_total = 0
    best_diff = float("inf")

    for name, dist_func in distance_methods.items():
        # 计算往返总距离
        total = 0
        for i in range(1, len(coords)):
            # 往返距离
            total += 2 * dist_func(depot, coords[i])

        diff = abs(total - target)
        if diff < best_diff:
            best_diff = diff
            best_method_name = name
            best_method_total = total

    print(f"\n最接近目标值{target}的方法: {best_method_name}, 值: {best_method_total}")

    # 检查是否是通过某种方式生成的简单路径
    print("\n检查简单路径规划:")
    # 检查最优的缩放因子
    for scale in [0.17, 0.18, 0.19, 0.2, 0.21, 0.22]:
        # 定义缩放函数
        def scaled_dist(p1, p2, s=scale):
            return scaled_euclidean(p1, p2, s)

        total = 0
        for i in range(1, len(coords)):
            total += 2 * scaled_dist(depot, coords[i])
        print(f"缩放因子 {scale:.2f}: {total}")

    return (best_method_name, best_method_total)


if __name__ == "__main__":
    best_method = test_various_distance_calculations()
