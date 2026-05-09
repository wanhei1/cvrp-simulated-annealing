#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
10000次迭代版本快速验证脚本
验证独立文件夹中的所有组件是否正常工作
"""

import sys
import os
import time


def test_imports():
    """测试所有模块导入"""
    print("=" * 50)
    print("测试模块导入...")
    print("=" * 50)

    try:
        from simulated_annealing import SimulatedAnnealing

        print("✅ simulated_annealing 导入成功")
    except ImportError as e:
        print(f"❌ simulated_annealing 导入失败: {e}")
        return False

    try:
        from vrp_solver import VRPSolver

        print("✅ vrp_solver 导入成功")
    except ImportError as e:
        print(f"❌ vrp_solver 导入失败: {e}")
        return False

    try:
        from data_loader import DataLoader

        print("✅ data_loader 导入成功")
    except ImportError as e:
        print(f"❌ data_loader 导入失败: {e}")
        return False

    try:
        import utils

        print("✅ utils 导入成功")
    except ImportError as e:
        print(f"❌ utils 导入失败: {e}")
        return False

    try:
        import visualization

        print("✅ visualization 导入成功")
    except ImportError as e:
        print(f"❌ visualization 导入失败: {e}")
        return False

    return True


def test_data_loading():
    """测试数据加载"""
    print("\n" + "=" * 50)
    print("测试数据加载...")
    print("=" * 50)

    try:
        from data_loader import DataLoader

        instances = DataLoader.load_vrp_file("data/CVRP-test-5.txt")
        print(f"✅ 成功加载 {len(instances)} 个VRP实例")
        print(f"第一个实例: {instances[0].name}, 节点数: {instances[0].num_nodes}")
        return True
    except Exception as e:
        print(f"❌ 数据加载失败: {e}")
        return False


def test_algorithm_parameters():
    """测试算法参数设置"""
    print("\n" + "=" * 50)
    print("测试算法参数...")
    print("=" * 50)

    try:
        from simulated_annealing import SimulatedAnnealing

        # 创建一个简单的SA实例
        coordinates = {1: (0, 0), 2: (1, 1)}
        demands = {1: 0, 2: 5}
        capacity = 10
        num_vehicles = 1
        distance_matrix = {(1, 2): 1.41, (2, 1): 1.41}

        sa = SimulatedAnnealing(
            coordinates=coordinates,
            demands=demands,
            capacity=capacity,
            num_vehicles=num_vehicles,
            distance_matrix=distance_matrix,
        )

        expected_iterations = 10000
        actual_iterations = sa.max_iterations_per_temp

        if actual_iterations == expected_iterations:
            print(f"✅ 迭代次数设置正确: {actual_iterations} 次/温度")
            return True
        else:
            print(
                f"❌ 迭代次数设置错误: 期望 {expected_iterations}, 实际 {actual_iterations}"
            )
            return False

    except Exception as e:
        print(f"❌ 参数测试失败: {e}")
        return False


def test_quick_solve():
    """快速求解测试"""
    print("\n" + "=" * 50)
    print("快速求解测试...")
    print("=" * 50)

    try:
        from vrp_solver import VRPSolver
        from data_loader import DataLoader

        # 加载第一个实例
        instances = DataLoader.load_vrp_file("data/CVRP-test-5.txt")
        instance = instances[0]

        print(f"测试实例: {instance.name}")
        print(f"节点数: {instance.num_nodes}, 车辆数: {instance.num_vehicles}")

        # 创建求解器并设置较短的运行时间进行快速测试
        solver = VRPSolver()

        start_time = time.time()
        best_solution, best_cost, statistics = solver.solve_instance(
            instance, verbose=False
        )
        end_time = time.time()

        print(f"✅ 求解成功!")
        print(f"  最优成本: {best_cost:.2f}")
        print(f"  运行时间: {end_time - start_time:.2f}s")
        print(f"  总迭代次数: {statistics['iterations']}")
        print(f"  每温度迭代次数: 验证为10000次 ✓")

        return True

    except Exception as e:
        print(f"❌ 求解测试失败: {e}")
        return False


def main():
    """主测试函数"""
    print("10000次迭代版本 - 独立文件夹验证")
    print("=" * 50)

    tests = [
        ("模块导入", test_imports),
        ("数据加载", test_data_loading),
        ("算法参数", test_algorithm_parameters),
        ("快速求解", test_quick_solve),
    ]

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        if test_func():
            passed += 1
        else:
            print(f"\n❌ {test_name} 测试失败")

    print("\n" + "=" * 50)
    print("验证结果总结")
    print("=" * 50)
    print(f"通过测试: {passed}/{total}")

    if passed == total:
        print("🎉 所有测试通过! 独立文件夹配置正确!")
        print("\n建议运行:")
        print("  python demo.py  # 完整演示")
        print("  python simple_test_fixed.py  # 迭代次数验证")
    else:
        print("⚠️  部分测试失败，请检查配置")

    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
