"""
完整的CVRP求解演示 - 展示三种算法的比较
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
from algorithms.simulated_annealing import SimulatedAnnealing
from algorithms.tabu_search import TabuSearch


def run_complete_demo():
    """运行完整的CVRP求解演示"""
    print("CVRP车辆路径规划问题 - 完整求解演示")
    print("=" * 60)

    try:
        # 1. 加载和解析数据
        print("1. 加载数据...")
        parser = CVRPDataParser()
        instances = parser.parse_file("CVRP-test-5.txt")
        print(f"   成功加载 {len(instances)} 个实例")

        # 选择第一个实例进行演示
        instance = instances[0]
        print(f"\n   选择实例 {instance['instance_id']} 进行演示:")
        print(f"   - 节点数: {instance['num_nodes']}")
        print(f"   - 车辆数: {instance['num_vehicles']}")
        print(f"   - 容量: {instance['capacity']}")

        total_demand = sum(d for nid, d in instance["demands"].items() if nid != 1)
        print(f"   - 总需求: {total_demand}")
        print(
            f"   - 理论最少车辆: {(total_demand + instance['capacity'] - 1) // instance['capacity']}"
        )

        # 2. 计算距离矩阵
        print("\n2. 计算距离矩阵...")
        distance_matrix, node_ids, id_to_index = (
            DistanceCalculator.create_distance_matrix(instance["coordinates"])
        )
        print(f"   距离矩阵大小: {distance_matrix.shape}")

        # 3. 创建结果目录
        os.makedirs("results/plots", exist_ok=True)
        os.makedirs("results/solutions", exist_ok=True)

        # 4. 可视化实例
        print("\n3. 可视化实例...")
        visualizer = CVRPVisualizer()
        fig_instance = visualizer.plot_instance(
            instance["coordinates"],
            instance["demands"],
            f"CVRP Instance {instance['instance_id']}",
        )
        fig_instance.savefig(
            f"results/plots/instance_{instance['instance_id']}.png",
            dpi=300,
            bbox_inches="tight",
        )
        print(f"   实例图已保存: results/plots/instance_{instance['instance_id']}.png")
        plt.close(fig_instance)

        # 5. 运行三种算法并比较
        algorithms = {
            "genetic": {
                "name": "遗传算法",
                "class": GeneticAlgorithm,
                "params": {
                    "population_size": 50,
                    "generations": 200,
                    "mutation_rate": 0.1,
                    "crossover_rate": 0.8,
                },
            },
            "simulated_annealing": {
                "name": "模拟退火",
                "class": SimulatedAnnealing,
                "params": {
                    "initial_temp": 1000.0,
                    "final_temp": 0.1,
                    "cooling_rate": 0.95,
                    "max_iterations": 800,
                },
            },
            "tabu_search": {
                "name": "禁忌搜索",
                "class": TabuSearch,
                "params": {"tabu_tenure": 10, "max_iterations": 500},
            },
        }

        results = {}

        print("\n4. 运行算法比较...")
        print("-" * 50)

        for algo_key, algo_info in algorithms.items():
            print(f"\n运行 {algo_info['name']}...")
            start_time = time.time()

            # 创建算法实例
            algorithm = algo_info["class"](
                distance_matrix=distance_matrix,
                demands=instance["demands"],
                capacity=instance["capacity"],
                num_vehicles=instance["num_vehicles"],
                node_ids=node_ids,
                **algo_info["params"],
            )

            # 求解
            solution, best_distance, convergence = algorithm.solve()
            end_time = time.time()
            runtime = end_time - start_time

            # 验证解的可行性
            is_feasible = validate_solution(solution, instance, node_ids)

            # 保存结果
            results[algo_key] = {
                "name": algo_info["name"],
                "solution": solution,
                "distance": best_distance,
                "runtime": runtime,
                "convergence": convergence,
                "is_feasible": is_feasible,
            }

            print(
                f"   完成: 距离={best_distance:.2f}, 时间={runtime:.2f}s, 可行={'是' if is_feasible else '否'}"
            )

            # 可视化解决方案
            if solution:
                fig_solution = visualizer.plot_solution(
                    instance["coordinates"],
                    solution,
                    node_ids,
                    best_distance,
                    f"CVRP Solution - {algo_info['name']} (Instance {instance['instance_id']})",
                )
                fig_solution.savefig(
                    f"results/plots/solution_{instance['instance_id']}_{algo_key}.png",
                    dpi=300,
                    bbox_inches="tight",
                )
                plt.close(fig_solution)

                # 可视化收敛过程
                if convergence:
                    fig_convergence = visualizer.plot_convergence(
                        list(range(len(convergence))),
                        convergence,
                        f"{algo_info['name']} Convergence (Instance {instance['instance_id']})",
                    )
                    fig_convergence.savefig(
                        f"results/plots/convergence_{instance['instance_id']}_{algo_key}.png",
                        dpi=300,
                        bbox_inches="tight",
                    )
                    plt.close(fig_convergence)

        # 6. 生成比较报告
        print("\n5. 生成比较报告...")
        generate_comparison_report(instance, results, node_ids)

        # 7. 显示最终结果
        print("\n6. 算法性能比较:")
        print("-" * 60)
        print(
            f"{'算法':<12} {'最佳距离':<10} {'运行时间(s)':<12} {'可行性':<8} {'路径数':<8}"
        )
        print("-" * 60)

        best_algorithm = None
        best_distance = float("inf")

        for algo_key, result in results.items():
            route_count = len([r for r in result["solution"] if r])
            feasible_str = "是" if result["is_feasible"] else "否"
            print(
                f"{result['name']:<12} {result['distance']:<10.2f} "
                f"{result['runtime']:<12.2f} {feasible_str:<8} {route_count:<8}"
            )

            if result["is_feasible"] and result["distance"] < best_distance:
                best_distance = result["distance"]
                best_algorithm = result["name"]

        print("-" * 60)
        if best_algorithm:
            print(f"最佳算法: {best_algorithm} (距离: {best_distance:.2f})")

        print(f"\n演示完成！")
        print("查看 results/ 目录获取所有生成的文件和图表")

    except Exception as e:
        print(f"演示运行错误: {e}")
        import traceback

        traceback.print_exc()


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
        return False

    # 检查容量约束
    for route in solution:
        route_demand = sum(
            instance["demands"].get(node_ids[customer_idx], 0) for customer_idx in route
        )
        if route_demand > instance["capacity"]:
            return False

    return True


def generate_comparison_report(instance, results, node_ids):
    """生成算法比较报告"""
    report_file = "results/solutions/algorithm_comparison_report.txt"

    with open(report_file, "w", encoding="utf-8") as f:
        f.write("CVRP算法性能比较报告\n")
        f.write("=" * 50 + "\n\n")

        # 实例信息
        f.write("实例信息:\n")
        f.write(f"  实例ID: {instance['instance_id']}\n")
        f.write(f"  节点数: {instance['num_nodes']}\n")
        f.write(f"  车辆数: {instance['num_vehicles']}\n")
        f.write(f"  容量: {instance['capacity']}\n")

        total_demand = sum(d for nid, d in instance["demands"].items() if nid != 1)
        f.write(f"  总需求: {total_demand}\n")
        f.write(
            f"  理论最少车辆: {(total_demand + instance['capacity'] - 1) // instance['capacity']}\n\n"
        )

        # 算法比较
        f.write("算法性能比较:\n")
        f.write("-" * 40 + "\n")

        for algo_key, result in results.items():
            f.write(f"\n{result['name']}:\n")
            f.write(f"  最佳距离: {result['distance']:.2f}\n")
            f.write(f"  运行时间: {result['runtime']:.2f} 秒\n")
            f.write(f"  解可行性: {'可行' if result['is_feasible'] else '不可行'}\n")

            if result["solution"]:
                f.write(f"  路径数量: {len([r for r in result['solution'] if r])}\n")
                f.write("  路径详情:\n")

                for i, route in enumerate(result["solution"]):
                    if route:
                        route_nodes = [node_ids[idx] for idx in route]
                        route_demand = sum(
                            instance["demands"].get(nid, 0) for nid in route_nodes
                        )
                        f.write(
                            f"    路径 {i + 1}: 仓库 -> {' -> '.join(map(str, route_nodes))} -> 仓库\n"
                        )
                        f.write(
                            f"             需求: {route_demand}/{instance['capacity']}\n"
                        )

        # 总结
        f.write("\n总结:\n")
        f.write("-" * 20 + "\n")

        feasible_results = [(k, v) for k, v in results.items() if v["is_feasible"]]
        if feasible_results:
            best_algo = min(feasible_results, key=lambda x: x[1]["distance"])
            f.write(f"最佳算法: {best_algo[1]['name']}\n")
            f.write(f"最佳距离: {best_algo[1]['distance']:.2f}\n")
            f.write(
                f"最快算法: {min(feasible_results, key=lambda x: x[1]['runtime'])[1]['name']}\n"
            )
        else:
            f.write("所有算法都没有找到可行解\n")

    print(f"   比较报告已保存: {report_file}")


if __name__ == "__main__":
    run_complete_demo()
