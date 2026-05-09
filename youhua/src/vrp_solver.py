"""
VRP主求解器 - 仅模拟退火算法版本
整合所有模块，提供基于模拟退火的VRP求解功能
"""

import sys
import os
import time
import argparse
from typing import List, Dict, Tuple, Optional

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data_loader import DataLoader, VRPInstance
from utils import (
    calculate_distance_matrix,
    generate_nearest_neighbor_solution,
    generate_random_solution,
    print_solution,
    is_solution_feasible,
)
from simulated_annealing import SimulatedAnnealing
from visualization import VRPVisualizer


class VRPSolver:
    """VRP问题求解器 - 仅使用模拟退火算法"""

    def __init__(self, enable_visualization: bool = True):
        self.data_loader = DataLoader()
        self.visualizer = VRPVisualizer() if enable_visualization else None

    def solve_instance(
        self,
        instance: VRPInstance,
        initial_method: str = "nn",
        verbose: bool = True,
    ) -> Tuple[List[List[int]], float, Dict]:
        """
        使用模拟退火算法求解单个VRP实例

        Args:
            instance: VRP问题实例
            initial_method: 初始解生成方法 ('nn': 最近邻, 'random': 随机)
            verbose: 是否输出详细信息

        Returns:
            (最优解, 最优成本, 统计信息)
        """
        if verbose:
            print(f"\n{'=' * 50}")
            print(f"求解实例: {instance.name}")
            print(
                f"节点数: {instance.num_nodes}, 车辆数: {instance.num_vehicles}, 容量: {instance.capacity}"
            )
            print(f"{'=' * 50}")

        # 计算距离矩阵
        distance_matrix = calculate_distance_matrix(instance.coordinates)

        # 生成初始解
        if initial_method == "nn":
            initial_solution = generate_nearest_neighbor_solution(
                instance.coordinates,
                instance.demands,
                instance.capacity,
                instance.num_vehicles,
            )
        else:
            initial_solution = generate_random_solution(
                instance.coordinates,
                instance.demands,
                instance.capacity,
                instance.num_vehicles,
            )

        if verbose:
            print(f"\n初始解生成方法: {'最近邻' if initial_method == 'nn' else '随机'}")
            initial_cost = sum(
                self._calculate_route_distance(route, distance_matrix)
                for route in initial_solution
            )
            print(f"初始解成本: {initial_cost:.2f}")

            # 验证初始解可行性
            if is_solution_feasible(
                initial_solution, instance.demands, instance.capacity
            ):
                print("初始解可行性: ✓")
            else:
                print("初始解可行性: ✗")  # 使用模拟退火算法求解
        solver = SimulatedAnnealing(
            coordinates=instance.coordinates,
            demands=instance.demands,
            capacity=instance.capacity,
            num_vehicles=instance.num_vehicles,
            distance_matrix=distance_matrix,
            initial_temp=1000.0,
            final_temp=0.1,
            cooling_rate=0.95,
            max_iterations_per_temp=10000,
            max_time=300.0,
        )

        best_solution, best_cost = solver.solve(initial_solution)
        statistics = solver.get_statistics()

        if verbose:
            print(f"\n最终解:")
            print_solution(
                best_solution, distance_matrix, instance.demands, instance.name
            )

            # 验证最终解可行性
            if is_solution_feasible(best_solution, instance.demands, instance.capacity):
                print("最终解可行性: ✓")
            else:
                print("最终解可行性: ✗")

        # 生成可视化图表
        if self.visualizer and verbose:
            try:
                # 绘制解的路径图
                plot_path = self.visualizer.plot_vrp_solution(
                    coordinates=instance.coordinates,
                    solution=best_solution,
                    demands=instance.demands,
                    capacity=instance.capacity,
                    instance_name=instance.name,
                    total_distance=best_cost,
                )
                print(f"解路径图已保存: {plot_path}")

                # 绘制收敛曲线
                if "cost_history" in statistics:
                    convergence_path = self.visualizer.plot_convergence_curve(
                        cost_history=statistics["cost_history"],
                        temperature_history=statistics["temperature_history"],
                        instance_name=instance.name,
                    )
                    print(f"收敛曲线已保存: {convergence_path}")

            except Exception as e:
                print(f"生成可视化图表时出错: {str(e)}")

        return best_solution, best_cost, statistics

    def solve_file(
        self,
        file_path: str,
        initial_method: str = "nn",
        output_file: Optional[str] = None,
    ) -> List[Dict]:
        """
        求解文件中的所有VRP实例

        Args:
            file_path: 输入文件路径
            initial_method: 初始解生成方法
            output_file: 输出文件路径

        Returns:
            所有实例的求解结果
        """
        # 加载实例
        instances = self.data_loader.load_vrp_file(file_path)

        if not instances:
            print("错误: 未能加载任何VRP实例")
            return []

        print(f"成功加载 {len(instances)} 个VRP实例")

        # 求解所有实例
        results = []
        total_start_time = time.time()

        for i, instance in enumerate(instances):
            try:
                solution, cost, stats = self.solve_instance(
                    instance, initial_method, verbose=True
                )

                result = {
                    "instance_name": instance.name,
                    "instance_index": i,
                    "num_nodes": instance.num_nodes,
                    "num_vehicles": instance.num_vehicles,
                    "capacity": instance.capacity,
                    "solution": solution,
                    "cost": cost,
                    "statistics": stats,
                    "feasible": is_solution_feasible(
                        solution, instance.demands, instance.capacity
                    ),
                }

                results.append(result)

            except Exception as e:
                print(f"求解实例 {i} 时发生错误: {str(e)}")
                continue

        total_time = time.time() - total_start_time

        # 输出总结
        print(f"\n{'=' * 60}")
        print("求解总结")
        print(f"{'=' * 60}")
        print(f"总实例数: {len(instances)}")
        print(f"成功求解: {len(results)}")
        print(f"总用时: {total_time:.2f}秒")

        if results:
            avg_cost = sum(r["cost"] for r in results) / len(results)
            avg_runtime = sum(r["statistics"].get("runtime", 0) for r in results) / len(
                results
            )
            print(f"平均成本: {avg_cost:.2f}")
            print(f"平均求解时间: {avg_runtime:.2f}秒")

            # 输出每个实例的结果
            print(f"\n详细结果:")
            for result in results:
                feasible_str = "✓" if result["feasible"] else "✗"
                print(
                    f"  {result['instance_name']}: 成本={result['cost']:.2f}, "
                    f"用时={result['statistics'].get('runtime', 0):.2f}s, "
                    f"可行={feasible_str}"
                )

        # 保存结果到文件
        if output_file:
            self._save_results(results, output_file)
            print(f"\n结果已保存到: {output_file}")

        return results

    def _calculate_route_distance(
        self, route: List[int], distance_matrix: Dict[Tuple[int, int], float]
    ) -> float:
        """计算单条路径距离"""
        if len(route) < 2:
            return 0.0

        total_distance = 0.0
        for i in range(len(route) - 1):
            total_distance += distance_matrix[(route[i], route[i + 1])]

        return total_distance

    def _save_results(self, results: List[Dict], output_file: str):
        """保存结果到文件"""
        try:
            with open(output_file, "w", encoding="utf-8") as f:
                f.write("VRP求解结果 (模拟退火算法)\n")
                f.write("=" * 50 + "\n\n")

                for result in results:
                    f.write(f"实例: {result['instance_name']}\n")
                    f.write(
                        f"节点数: {result['num_nodes']}, 车辆数: {result['num_vehicles']}, 容量: {result['capacity']}\n"
                    )
                    f.write(f"最优成本: {result['cost']:.2f}\n")
                    f.write(
                        f"求解时间: {result['statistics'].get('runtime', 0):.2f}秒\n"
                    )
                    f.write(f"可行性: {'是' if result['feasible'] else '否'}\n")

                    f.write("解决方案:\n")
                    for i, route in enumerate(result["solution"], 1):
                        if len(route) > 2:
                            f.write(f"  车辆 {i}: {' -> '.join(map(str, route))}\n")

                    f.write("\n" + "-" * 30 + "\n\n")

        except Exception as e:
            print(f"保存结果时发生错误: {str(e)}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="VRP求解器 - 模拟退火算法")
    parser.add_argument("input_file", help="输入文件路径")
    parser.add_argument(
        "--initial",
        "-i",
        choices=["nn", "random"],
        default="nn",
        help="初始解生成方法 (默认: nn)",
    )
    parser.add_argument("--output", "-o", help="输出文件路径")

    args = parser.parse_args()

    # 检查输入文件
    if not os.path.exists(args.input_file):
        print(f"错误: 输入文件 '{args.input_file}' 不存在")
        return

    # 创建求解器并求解
    solver = VRPSolver()

    try:
        results = solver.solve_file(
            file_path=args.input_file,
            initial_method=args.initial,
            output_file=args.output,
        )

        if results:
            print(f"\n求解完成! 成功求解 {len(results)} 个实例")
        else:
            print("\n求解失败或无有效结果")

    except Exception as e:
        print(f"程序运行时发生错误: {str(e)}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    # 如果没有命令行参数，使用默认测试
    if len(sys.argv) == 1:
        print("使用默认测试文件...")
        test_file = "../data/CVRP-test-5.txt"
        if os.path.exists(test_file):
            solver = VRPSolver()
            solver.solve_file(test_file, output_file="../results/sa_only_results.txt")
        else:
            print(f"默认测试文件 {test_file} 不存在")
            print("用法: python vrp_solver_sa_only.py <输入文件> [选项]")
    else:
        main()
