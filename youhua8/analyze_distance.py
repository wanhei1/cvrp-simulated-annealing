#!/usr/bin/env python3
"""分析距离计算公式的差异"""

import math
from main import load_all_instances


def compare_distance_formulas():
    """比较不同距离计算公式"""
    print("=== 距离计算公式对比 ===")

    # 测试两个点
    p1 = (30, 40)  # 节点1
    p2 = (42, 41)  # 节点7

    # 方法1: 当前使用的公式 - 四舍五入到整数
    dist1 = int(round(math.hypot(p1[0] - p2[0], p1[1] - p2[1])))

    # 方法2: 欧几里得距离不四舍五入
    dist2 = math.hypot(p1[0] - p2[0], p1[1] - p2[1])

    # 方法3: 手动计算
    dist3 = math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)

    # 方法4: 曼哈顿距离
    dist4 = abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])

    print(f"点1: {p1}, 点2: {p2}")
    print(f"方法1 (当前-四舍五入): {dist1}")
    print(f"方法2 (欧几里得-不四舍五入): {dist2:.6f}")
    print(f"方法3 (手动计算): {dist3:.6f}")
    print(f"方法4 (曼哈顿距离): {dist4}")

    return dist1, dist2, dist3, dist4


def analyze_instance_0_manually():
    """手动分析instance 0，寻找理论最优解"""
    print("\n=== Instance 0 手动分析 ===")

    all_instances = load_all_instances("CVRP-test-5.txt")
    coords, demands, capacity = all_instances[0][:3]

    print(f"容量限制: {capacity}")
    print(f"总需求: {sum(demands[1:])}")
    print(f"理论最少车辆数: {math.ceil(sum(demands[1:]) / capacity)}")

    print("\n节点信息:")
    for i in range(1, len(coords)):
        print(f"节点{i}: 坐标{coords[i]}, 需求{demands[i]}")

    # 计算从仓库到每个节点的距离
    print("\n从仓库到各节点的距离:")
    depot_distances = []
    for i in range(1, len(coords)):
        dist = int(
            round(math.hypot(coords[0][0] - coords[i][0], coords[0][1] - coords[i][1]))
        )
        depot_distances.append((i, dist, demands[i]))
        print(f"仓库 -> 节点{i}: {dist}, 需求: {demands[i]}")

    # 按距离排序
    depot_distances.sort(key=lambda x: x[1])
    print("\n按距离排序:")
    for node, dist, demand in depot_distances:
        print(f"节点{node}: 距离{dist}, 需求{demand}")

    # 尝试构建一个简单的贪心解
    print("\n=== 贪心解构建 ===")
    unvisited = list(range(1, len(coords)))
    routes = []
    total_cost = 0

    while unvisited:
        route = []
        load = 0
        current_pos = 0  # 从仓库开始

        # 贪心选择最近的可行节点
        while True:
            best_node = None
            best_dist = float("inf")

            for node in unvisited:
                if load + demands[node] <= capacity:
                    dist = int(
                        round(
                            math.hypot(
                                coords[current_pos][0] - coords[node][0],
                                coords[current_pos][1] - coords[node][1],
                            )
                        )
                    )
                    if dist < best_dist:
                        best_dist = dist
                        best_node = node

            if best_node is None:
                break

            route.append(best_node)
            load += demands[best_node]
            current_pos = best_node
            unvisited.remove(best_node)

        if route:
            # 计算这条路径的总距离
            route_dist = 0
            prev = 0
            for node in route:
                dist = int(
                    round(
                        math.hypot(
                            coords[prev][0] - coords[node][0],
                            coords[prev][1] - coords[node][1],
                        )
                    )
                )
                route_dist += dist
                prev = node
            # 回到仓库
            dist = int(
                round(
                    math.hypot(
                        coords[prev][0] - coords[0][0], coords[prev][1] - coords[0][1]
                    )
                )
            )
            route_dist += dist

            routes.append(route)
            total_cost += route_dist
            print(
                f"路径{len(routes)}: {route}, 负载: {load}/{capacity}, 距离: {route_dist}"
            )

    print(f"\n贪心解总距离: {total_cost}")
    print(f"车辆数: {len(routes)}")

    return total_cost


def check_test_file_expectation():
    """检查测试文件中期望值的合理性"""
    print("\n=== 检查测试文件期望值 ===")

    # 读取test_improved.py中的期望值
    expected_optimal = 450
    print(f"测试文件中的期望最优解: {expected_optimal}")

    # 分析这个值是否合理
    all_instances = load_all_instances("CVRP-test-5.txt")
    coords, demands, capacity = all_instances[0][:3]

    # 计算最小可能距离的下界
    # 假设每个节点只访问一次，直接从仓库出发再回来
    min_possible = 0
    for i in range(1, len(coords)):
        dist_to_depot = int(
            round(math.hypot(coords[0][0] - coords[i][0], coords[0][1] - coords[i][1]))
        )
        min_possible += 2 * dist_to_depot  # 往返距离

    print(f"理论下界 (所有节点往返): {min_possible}")

    if expected_optimal < min_possible:
        print(f"⚠️  期望值 {expected_optimal} 小于理论下界 {min_possible}，可能不合理")
    else:
        print(f"✓ 期望值在合理范围内")


if __name__ == "__main__":
    compare_distance_formulas()
    manual_optimal = analyze_instance_0_manually()
    check_test_file_expectation()
