"""
VRP求解器演示脚本 - 仅模拟退火算法版本
展示模拟退火算法的求解和可视化功能
"""

import os
import sys
import time

# 添加src目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from src.vrp_solver import VRPSolver
from src.data_loader import DataLoader
from src.visualization import VRPVisualizer


def demo_single_instance():
    """演示单个实例求解"""
    print("=" * 60)
    print("单实例模拟退火求解演示")
    print("=" * 60)

    # 加载数据
    loader = DataLoader()
    test_file = "data/CVRP-test-5.txt"

    if not os.path.exists(test_file):
        print(f"测试文件 {test_file} 不存在")
        return

    instances = loader.load_vrp_file(test_file)
    if not instances:
        print("无法加载测试实例")
        return

    # 选择第一个实例进行演示
    instance = instances[0]
    print(f"演示实例: {instance.name}")
    print(
        f"节点数: {instance.num_nodes}, 车辆数: {instance.num_vehicles}, 容量: {instance.capacity}"
    )

    # 创建求解器
    solver = VRPSolver(enable_visualization=True)

    # 求解实例
    solution, cost, statistics = solver.solve_instance(
        instance=instance, initial_method="nn", verbose=True
    )

    print("\n求解完成:")
    print(f"  最优成本: {cost:.2f}")
    print(f"  求解时间: {statistics.get('runtime', 0):.2f}s")
    print(f"  迭代次数: {statistics.get('iterations', 0)}")

    return solution, cost, statistics


def demo_comparison_test():
    """演示模拟退火算法不同初始解方法的对比"""
    print("\n" + "=" * 60)
    print("模拟退火算法对比测试演示")
    print("=" * 60)

    test_file = "data/CVRP-test-5.txt"

    if not os.path.exists(test_file):
        print(f"测试文件 {test_file} 不存在")
        return

    # 加载数据
    loader = DataLoader()
    instances = loader.load_vrp_file(test_file)

    if not instances:
        print("无法加载测试实例")
        return

    # 创建求解器
    solver = VRPSolver(enable_visualization=False)

    # 测试不同初始解方法
    methods = [
        {"name": "最近邻初始化", "method": "nn"},
        {"name": "随机初始化", "method": "random"},
    ]

    results = {}

    for method_info in methods:
        print(f"\n测试 {method_info['name']}...")
        method_results = []

        for i, instance in enumerate(instances):
            try:
                solution, cost, statistics = solver.solve_instance(
                    instance, method_info["method"], verbose=False
                )
                method_results.append(
                    {
                        "instance": instance.name,
                        "cost": cost,
                        "runtime": statistics.get("runtime", 0),
                    }
                )
                print(
                    f"  实例 {i}: 成本={cost:.2f}, 时间={statistics.get('runtime', 0):.2f}s"
                )
            except Exception as e:
                print(f"  实例 {i} 求解失败: {str(e)}")
                continue

        results[method_info["name"]] = method_results

    # 输出对比结果
    print("\n" + "=" * 60)
    print("对比结果总结")
    print("=" * 60)

    for method_name, method_results in results.items():
        if method_results:
            avg_cost = sum(r["cost"] for r in method_results) / len(method_results)
            avg_time = sum(r["runtime"] for r in method_results) / len(method_results)
            print(f"{method_name}:")
            print(f"  平均成本: {avg_cost:.2f}")
            print(f"  平均时间: {avg_time:.2f}s")
            print(f"  成功实例数: {len(method_results)}")

    return results


def demo_visualization():
    """演示可视化功能"""
    print("\n" + "=" * 60)
    print("可视化功能演示")
    print("=" * 60)

    # 创建可视化器
    visualizer = VRPVisualizer(output_dir="results")

    # 创建示例数据
    coordinates = {
        1: (50.0, 50.0),  # 配送中心
        2: (20.0, 80.0),
        3: (80.0, 80.0),
        4: (20.0, 20.0),
        5: (80.0, 20.0),
        6: (35.0, 65.0),
        7: (65.0, 35.0),
    }

    solution = [
        [1, 2, 6, 1],  # 车辆1的路径
        [1, 3, 7, 5, 1],  # 车辆2的路径
        [1, 4, 1],  # 车辆3的路径
    ]

    demands = {1: 0, 2: 15, 3: 12, 4: 20, 5: 18, 6: 10, 7: 14}

    # 绘制解路径图
    plot_path = visualizer.plot_vrp_solution(
        coordinates=coordinates,
        solution=solution,
        demands=demands,
        capacity=30,
        instance_name="演示实例",
        total_distance=145.5,
    )

    print(f"解路径图已保存: {plot_path}")

    # 创建模拟收敛数据
    import random

    cost_history = []
    temp_history = []
    current_cost = 200.0
    temperature = 1000.0

    for i in range(100):
        # 模拟退火过程
        if random.random() < 0.1:  # 10%概率接受更差解
            current_cost += random.uniform(-5, 2)
        else:
            current_cost -= random.uniform(0, 3)

        current_cost = max(current_cost, 140)  # 设置下限
        temperature *= 0.95

        if i % 5 == 0:  # 每5步记录一次
            cost_history.append(current_cost)
            temp_history.append(temperature)

    # 绘制收敛曲线
    convergence_path = visualizer.plot_convergence_curve(
        cost_history=cost_history,
        temperature_history=temp_history,
        instance_name="演示实例",
    )

    print(f"收敛曲线已保存: {convergence_path}")

    return plot_path, convergence_path


def main():
    """主演示函数"""
    print("VRP模拟退火求解器演示")
    print("本演示将展示:")
    print("1. 单实例模拟退火求解和可视化")
    print("2. 不同初始解方法对比测试")
    print("3. 可视化功能展示")
    print()

    # 确保结果目录存在
    if not os.path.exists("results"):
        os.makedirs("results")

    start_time = time.time()

    try:
        # 1. 单实例演示
        demo_single_instance()

        # 2. 对比测试演示
        demo_comparison_test()

        # 3. 可视化演示
        demo_visualization()

        total_time = time.time() - start_time

        print("\n" + "=" * 60)
        print("演示完成")
        print("=" * 60)
        print(f"总用时: {total_time:.2f}秒")
        print("生成的文件保存在 'results' 目录中:")

        # 列出生成的文件
        if os.path.exists("results"):
            for file in os.listdir("results"):
                if file.endswith((".png", ".txt")):
                    print(f"  - {file}")

        print("\n建议查看以下文件:")
        print("  - sa_only_results.txt: 模拟退火算法求解结果")
        print("  - *.png: 各种可视化图表")

    except Exception as e:
        print(f"演示过程中发生错误: {str(e)}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
