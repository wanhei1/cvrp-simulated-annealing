"""
主程序入口
CVRP模拟退火算法求解器（含可视化功能）
"""

import os
from src import SimulatedAnnealing, parse_instance, Visualizer


def main():
    """主函数"""
    # 创建结果保存目录
    if not os.path.exists("results"):
        os.makedirs("results")
    if not os.path.exists("results/figures"):
        os.makedirs("results/figures")

    # 读取测试文件
    with open("CVRP-test-5.txt", "r", encoding="utf-8") as f:
        content = f.read()

    instances = parse_instance(content)

    print(f"加载了 {len(instances)} 个测试实例")

    # 参考最优值
    reference_values = [450, 784, 1010, 1763, 510, 1598]

    # 存储所有结果用于最终比较
    all_results = []

    for idx, instance in enumerate(instances):
        print(f"\n{'=' * 50}")
        print(f"求解实例 {idx}:")
        print(
            f"节点数: {instance.num_nodes}, 车辆数: {instance.num_vehicles}, 容量: {instance.capacity}"
        )
        print(f"参考最优值: {reference_values[idx]}")

        # 创建模拟退火求解器
        sa = SimulatedAnnealing(instance)
        solution = sa.solve()

        if solution:
            print(f"求解结果: {solution.total_distance}")
            print(f"与参考值的差距: {solution.total_distance - reference_values[idx]}")
            print(
                f"相对误差: {((solution.total_distance - reference_values[idx]) / reference_values[idx] * 100):.2f}%"
            )

            # 计算得分
            result_ratio = solution.total_distance / reference_values[idx]
            score = max(0, 3 - result_ratio)
            print(f"预期得分: {score:.3f}/2")

            # 打印路径信息
            print("路径详情:")
            for i, route in enumerate(solution.routes):
                if route:
                    load = sum(instance.demands[customer] for customer in route)
                    print(f"  车辆 {i + 1}: {route} (负载: {load}/{instance.capacity})")

            # 保存结果用于最终对比
            all_results.append((idx, solution.total_distance, reference_values[idx]))

            # 生成并保存收敛图
            print("\n生成收敛图...")
            convergence_save_path = f"results/figures/convergence_instance_{idx}.png"
            Visualizer.plot_convergence(
                sa.convergence_history,
                idx,
                reference_values[idx],
                convergence_save_path,
            )

            # 生成并保存路径图
            print("生成路径图...")
            route_save_path = f"results/figures/routes_instance_{idx}.png"
            Visualizer.plot_routes(instance, solution, idx, route_save_path)

        else:
            print("求解失败")
            all_results.append((idx, float("inf"), reference_values[idx]))

    # 生成所有实例的结果对比图
    if all_results:
        print("\n生成结果对比图...")
        comparison_save_path = "results/figures/results_comparison.png"
        Visualizer.plot_solution_comparison(all_results, comparison_save_path)

    print("\n所有图表已保存到 results/figures/ 目录")


if __name__ == "__main__":
    main()
