"""
CVRP求解演示程序 - 展示完整功能
"""

import os
import sys
import time
import matplotlib.pyplot as plt

# 添加src目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(current_dir, "src")
sys.path.append(src_dir)

from utils.data_parser import CVRPDataParser
from utils.distance_calculator import DistanceCalculator
from utils.visualizer import CVRPVisualizer
from algorithms.genetic_algorithm import GeneticAlgorithm


def demo_cvrp_solver():
    """演示CVRP求解器的完整功能"""
    print("CVRP车辆路径规划问题求解器演示")
    print("=" * 50)

    # 1. 加载和解析数据
    print("1. 加载数据...")
    data_file = "CVRP-test-5.txt"
    if not os.path.exists(data_file):
        print(f"数据文件不存在: {data_file}")
        return

    parser = CVRPDataParser()
    instances = parser.parse_file(data_file)
    print(f"成功加载 {len(instances)} 个实例")

    # 选择第一个实例（最小的）进行演示
    instance = instances[0]  # 实例0
    print(f"\n选择实例 {instance['instance_id']} 进行演示:")
    print(f"  节点数: {instance['num_nodes']}")
    print(f"  车辆数: {instance['num_vehicles']}")
    print(f"  容量: {instance['capacity']}")

    # 2. 计算距离矩阵
    print("\n2. 计算距离矩阵...")
    distance_matrix, node_ids, id_to_index = DistanceCalculator.create_distance_matrix(
        instance["coordinates"]
    )
    print(f"距离矩阵大小: {distance_matrix.shape}")

    # 3. 可视化实例
    print("\n3. 可视化实例...")
    visualizer = CVRPVisualizer()

    # 绘制实例
    fig_instance = visualizer.plot_instance(
        instance["coordinates"],
        instance["demands"],
        f"CVRP Instance {instance['instance_id']}",
    )

    # 保存实例图
    os.makedirs("results/plots", exist_ok=True)
    fig_instance.savefig(
        f"results/plots/instance_{instance['instance_id']}.png",
        dpi=300,
        bbox_inches="tight",
    )
    print(f"实例图已保存: results/plots/instance_{instance['instance_id']}.png")

    # 4. 使用遗传算法求解
    print("\n4. 使用遗传算法求解...")
    start_time = time.time()

    ga = GeneticAlgorithm(
        distance_matrix=distance_matrix,
        demands=instance["demands"],
        capacity=instance["capacity"],
        num_vehicles=instance["num_vehicles"],
        node_ids=node_ids,
        population_size=50,  # 较小的种群以加快演示
        generations=100,  # 较少的代数
        mutation_rate=0.1,
        crossover_rate=0.8,
    )

    solution, best_distance, convergence = ga.solve()
    end_time = time.time()

    print(f"\n求解完成:")
    print(f"  最佳距离: {best_distance:.2f}")
    print(f"  运行时间: {end_time - start_time:.2f} 秒")
    print(f"  路径数量: {len(solution)}")

    # 验证解的可行性
    print("\n5. 验证解的可行性...")
    is_feasible = validate_solution(solution, instance, node_ids)
    print(f"解的可行性: {'可行' if is_feasible else '不可行'}")

    # 打印路径详情
    print("\n6. 路径详情:")
    total_demand = 0
    for i, route in enumerate(solution):
        if route:
            route_nodes = [node_ids[idx] for idx in route]
            route_demand = sum(instance["demands"].get(nid, 0) for nid in route_nodes)
            total_demand += route_demand
            print(
                f"  路径 {i + 1}: 仓库 -> {' -> '.join(map(str, route_nodes))} -> 仓库 "
                f"(需求: {route_demand}/{instance['capacity']})"
            )

    print(f"  总需求: {total_demand}")

    # 7. 可视化解决方案
    print("\n7. 可视化解决方案...")
    fig_solution = visualizer.plot_solution(
        instance["coordinates"],
        solution,
        node_ids,
        best_distance,
        f"CVRP Solution - Genetic Algorithm (Instance {instance['instance_id']})",
    )

    # 保存解决方案图
    fig_solution.savefig(
        f"results/plots/solution_{instance['instance_id']}_genetic.png",
        dpi=300,
        bbox_inches="tight",
    )
    print(
        f"解决方案图已保存: results/plots/solution_{instance['instance_id']}_genetic.png"
    )

    # 8. 可视化收敛过程
    print("\n8. 可视化收敛过程...")
    if convergence:
        fig_convergence = visualizer.plot_convergence(
            list(range(len(convergence))),
            convergence,
            f"Genetic Algorithm Convergence (Instance {instance['instance_id']})",
        )

        # 保存收敛图
        fig_convergence.savefig(
            f"results/plots/convergence_{instance['instance_id']}_genetic.png",
            dpi=300,
            bbox_inches="tight",
        )
        print(
            f"收敛图已保存: results/plots/convergence_{instance['instance_id']}_genetic.png"
        )

    # 9. 保存结果
    print("\n9. 保存结果...")
    save_results(instance, solution, best_distance, end_time - start_time, node_ids)

    print("\n演示完成！")
    print("查看 results/ 目录获取所有生成的文件")
    print("=" * 50)


def validate_solution(solution, instance, node_ids):
    """验证解的可行性"""
    if not solution:
        return False

    # 检查所有客户是否被访问
    visited_customers = set()
    for route in solution:
        for customer_idx in route:
            if customer_idx != 0:  # 排除仓库
                visited_customers.add(customer_idx)

    expected_customers = set(range(1, len(node_ids)))
    if visited_customers != expected_customers:
        print(f"  错误: 客户访问不完整")
        print(f"  期望: {expected_customers}")
        print(f"  实际: {visited_customers}")
        return False

    # 检查容量约束
    for route_idx, route in enumerate(solution):
        route_demand = sum(
            instance["demands"].get(node_ids[customer_idx], 0) for customer_idx in route
        )
        if route_demand > instance["capacity"]:
            print(
                f"  错误: 路径 {route_idx} 超出容量限制: {route_demand} > {instance['capacity']}"
            )
            return False

    return True


def save_results(instance, solution, distance, runtime, node_ids):
    """保存结果到文件"""
    os.makedirs("results/solutions", exist_ok=True)

    result_file = f"results/solutions/demo_results.txt"
    with open(result_file, "w", encoding="utf-8") as f:
        f.write("CVRP求解演示结果\n")
        f.write("=" * 30 + "\n\n")

        # 实例信息
        f.write("实例信息:\n")
        f.write(f"  实例ID: {instance['instance_id']}\n")
        f.write(f"  节点数: {instance['num_nodes']}\n")
        f.write(f"  车辆数: {instance['num_vehicles']}\n")
        f.write(f"  容量: {instance['capacity']}\n")
        f.write(
            f"  总需求: {sum(d for nid, d in instance['demands'].items() if nid != 1)}\n"
        )
        f.write("\n")

        # 求解结果
        f.write("求解结果:\n")
        f.write(f"  算法: 遗传算法\n")
        f.write(f"  最佳距离: {distance:.2f}\n")
        f.write(f"  运行时间: {runtime:.2f} 秒\n")
        f.write(f"  路径数量: {len(solution)}\n")
        f.write("\n")

        # 路径详情
        f.write("路径详情:\n")
        for i, route in enumerate(solution):
            if route:
                route_nodes = [node_ids[idx] for idx in route]
                route_demand = sum(
                    instance["demands"].get(nid, 0) for nid in route_nodes
                )
                f.write(
                    f"  路径 {i + 1}: 仓库 -> {' -> '.join(map(str, route_nodes))} -> 仓库\n"
                )
                f.write(f"           需求: {route_demand}/{instance['capacity']}\n")

    print(f"结果已保存: {result_file}")


if __name__ == "__main__":
    demo_cvrp_solver()
