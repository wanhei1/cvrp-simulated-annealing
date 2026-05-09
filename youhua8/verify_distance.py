#!/usr/bin/env python3
"""验证距离计算的正确性"""

from main import load_all_instances
from zuiyouhua import total_distance, euclidean
import math


def manual_calculate_distance(routes, coords):
    """手动计算距离用于验证"""
    total = 0
    print("\n=== 详细距离计算 ===")

    for i, route in enumerate(routes):
        if not route:
            continue

        route_distance = 0
        print(f"\n车辆 {i + 1} 路径: {route}")

        # 从仓库到第一个客户
        if route:
            dist = euclidean(coords[0], coords[route[0]])
            route_distance += dist
            print(f"  仓库(0) -> 客户{route[0]}: {dist}")

            # 客户之间的距离
            for j in range(len(route) - 1):
                dist = euclidean(coords[route[j]], coords[route[j + 1]])
                route_distance += dist
                print(f"  客户{route[j]} -> 客户{route[j + 1]}: {dist}")

            # 最后一个客户回到仓库
            dist = euclidean(coords[route[-1]], coords[0])
            route_distance += dist
            print(f"  客户{route[-1]} -> 仓库(0): {dist}")

        print(f"  车辆 {i + 1} 总距离: {route_distance}")
        total += route_distance

    print(f"\n总距离: {total}")
    return total


def verify_instance_0():
    """验证instance_0的计算"""
    print("=== 验证 Instance 0 ===")

    # 从文件读取结果
    result_file = "output/instance_0/result.txt"
    with open(result_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    # 解析路径
    routes = []
    for line in lines:
        if "路径:" in line:
            path_str = line.split("路径:")[1].strip()
            if " -> " in path_str:
                route = [int(x) for x in path_str.split(" -> ")]
            else:
                route = [int(path_str)]
            routes.append(route)

    print(f"解析的路径: {routes}")

    # 加载坐标数据
    all_instances = load_all_instances("CVRP-test-5.txt")
    coords, demands, capacity = all_instances[0][:3]

    print(f"坐标数据 (前几个): {coords[:5]}")

    # 计算距离
    auto_distance = total_distance(routes, coords)
    manual_distance = manual_calculate_distance(routes, coords)

    print(f"\n自动计算距离: {auto_distance}")
    print(f"手动验证距离: {manual_distance}")
    print(f"是否一致: {auto_distance == manual_distance}")


if __name__ == "__main__":
    verify_instance_0()
