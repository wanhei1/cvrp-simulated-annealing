"""
CVRP主求解器 - 整合所有算法
"""

import time
import os
from typing import Dict, List, Tuple, Optional
from utils.data_parser import CVRPDataParser
from utils.distance_calculator import DistanceCalculator
from utils.visualizer import CVRPVisualizer
from algorithms.genetic_algorithm import GeneticAlgorithm
from algorithms.simulated_annealing import SimulatedAnnealing
from algorithms.tabu_search import TabuSearch


class CVRPSolver:
    """CVRP主求解器"""

    def __init__(self, data_file: str):
        """
        初始化求解器

        Args:
            data_file: 数据文件路径
        """
        self.data_file = data_file
        self.parser = CVRPDataParser()
        self.visualizer = CVRPVisualizer()
        self.instances = []
        self.results = {}

        # 加载数据
        self._load_data()

    def _load_data(self):
        """加载和解析数据"""
        print(f"加载数据文件: {self.data_file}")
        self.instances = self.parser.parse_file(self.data_file)
        print(f"成功加载 {len(self.instances)} 个实例")
        self.parser.print_instance_summary()

    def solve_instance(
        self,
        instance_id: int,
        algorithms: List[str] = ["genetic", "simulated_annealing", "tabu_search"],
        save_results: bool = True,
        show_plots: bool = False,
    ) -> Dict:
        """
        求解单个实例

        Args:
            instance_id: 实例ID
            algorithms: 要使用的算法列表
            save_results: 是否保存结果
            show_plots: 是否显示图表

        Returns:
            求解结果字典
        """
        # 获取实例数据
        instance = self.parser.get_instance(instance_id)
        if instance is None:
            raise ValueError(f"实例 {instance_id} 不存在")

        print(f"\n{'=' * 60}")
        print(f"求解实例 {instance_id}")
        print(f"{'=' * 60}")
        print(f"节点数: {instance['num_nodes']}")
        print(f"车辆数: {instance['num_vehicles']}")
        print(f"容量: {instance['capacity']}")

        # 计算距离矩阵
        distance_matrix, node_ids, id_to_index = (
            DistanceCalculator.create_distance_matrix(instance["coordinates"])
        )

        print(f"距离矩阵大小: {distance_matrix.shape}")

        # 初始化结果
        instance_results = {
            "instance_id": instance_id,
            "instance_info": instance,
            "distance_matrix": distance_matrix,
            "node_ids": node_ids,
            "algorithms": {},
        }

        # 绘制实例图
        if show_plots:
            fig_instance = self.visualizer.plot_instance(
                instance["coordinates"],
                instance["demands"],
                f"CVRP Instance {instance_id}",
            )
            if save_results:
                self._save_plot(fig_instance, f"instance_{instance_id}")

        # 运行不同算法
        for algorithm in algorithms:
            print(f"\n运行算法: {algorithm.upper()}")
            print("-" * 40)

            start_time = time.time()

            try:
                if algorithm == "genetic":
                    solution, distance, convergence = self._solve_genetic_algorithm(
                        instance, distance_matrix, node_ids
                    )
                elif algorithm == "simulated_annealing":
                    solution, distance, convergence = self._solve_simulated_annealing(
                        instance, distance_matrix, node_ids
                    )
                elif algorithm == "tabu_search":
                    solution, distance, convergence = self._solve_tabu_search(
                        instance, distance_matrix, node_ids
                    )
                else:
                    print(f"未知算法: {algorithm}")
                    continue

                end_time = time.time()
                runtime = end_time - start_time

                # 验证解的可行性
                is_feasible = self._validate_solution(solution, instance)

                # 保存算法结果
                algorithm_result = {
                    "solution": solution,
                    "distance": distance,
                    "convergence": convergence,
                    "runtime": runtime,
                    "is_feasible": is_feasible,
                }

                instance_results["algorithms"][algorithm] = algorithm_result

                print(f"算法完成:")
                print(f"  最佳距离: {distance:.2f}")
                print(f"  运行时间: {runtime:.2f} 秒")
                print(f"  解可行性: {'可行' if is_feasible else '不可行'}")

                # 绘制解决方案
                if show_plots:
                    fig_solution = self.visualizer.plot_solution(
                        instance["coordinates"],
                        solution,
                        node_ids,
                        distance,
                        f"CVRP Solution - {algorithm.title()} (Instance {instance_id})",
                    )
                    if save_results:
                        self._save_plot(
                            fig_solution, f"solution_{instance_id}_{algorithm}"
                        )

                    # 绘制收敛曲线
                    if convergence:
                        fig_convergence = self.visualizer.plot_convergence(
                            list(range(len(convergence))),
                            convergence,
                            f"Convergence - {algorithm.title()} (Instance {instance_id})",
                        )
                        if save_results:
                            self._save_plot(
                                fig_convergence,
                                f"convergence_{instance_id}_{algorithm}",
                            )

            except Exception as e:
                print(f"算法 {algorithm} 运行出错: {e}")
                instance_results["algorithms"][algorithm] = {
                    "error": str(e),
                    "runtime": time.time() - start_time,
                }

        # 保存结果
        if save_results:
            self._save_instance_results(instance_results)

        self.results[instance_id] = instance_results
        return instance_results

    def _solve_genetic_algorithm(
        self, instance: Dict, distance_matrix, node_ids
    ) -> Tuple:
        """运行遗传算法"""
        ga = GeneticAlgorithm(
            distance_matrix=distance_matrix,
            demands=instance["demands"],
            capacity=instance["capacity"],
            num_vehicles=instance["num_vehicles"],
            node_ids=node_ids,
            population_size=100,
            generations=500,
            mutation_rate=0.1,
            crossover_rate=0.8,
        )
        return ga.solve()

    def _solve_simulated_annealing(
        self, instance: Dict, distance_matrix, node_ids
    ) -> Tuple:
        """运行模拟退火算法"""
        sa = SimulatedAnnealing(
            distance_matrix=distance_matrix,
            demands=instance["demands"],
            capacity=instance["capacity"],
            num_vehicles=instance["num_vehicles"],
            node_ids=node_ids,
            initial_temp=1000.0,
            final_temp=0.1,
            cooling_rate=0.95,
            max_iterations=1000,
        )
        return sa.solve()

    def _solve_tabu_search(self, instance: Dict, distance_matrix, node_ids) -> Tuple:
        """运行禁忌搜索算法"""
        ts = TabuSearch(
            distance_matrix=distance_matrix,
            demands=instance["demands"],
            capacity=instance["capacity"],
            num_vehicles=instance["num_vehicles"],
            node_ids=node_ids,
            tabu_tenure=10,
            max_iterations=500,
        )
        return ts.solve()

    def _validate_solution(self, solution: List[List[int]], instance: Dict) -> bool:
        """验证解的可行性"""
        if not solution:
            return False

        # 检查所有客户是否被访问
        visited_customers = set()
        for route in solution:
            for customer in route:
                if customer != 0:  # 排除仓库
                    visited_customers.add(customer)

        expected_customers = set(range(1, len(instance["node_ids"])))
        if visited_customers != expected_customers:
            print(
                f"客户访问不完整: 期望 {expected_customers}, 实际 {visited_customers}"
            )
            return False

        # 检查容量约束
        for route_idx, route in enumerate(solution):
            route_demand = sum(
                instance["demands"].get(instance["node_ids"][customer], 0)
                for customer in route
            )
            if route_demand > instance["capacity"]:
                print(
                    f"路径 {route_idx} 超出容量限制: {route_demand} > {instance['capacity']}"
                )
                return False

        return True

    def _save_plot(self, fig, filename: str):
        """保存图表"""
        plots_dir = os.path.join(os.path.dirname(self.data_file), "results", "plots")
        os.makedirs(plots_dir, exist_ok=True)
        filepath = os.path.join(plots_dir, f"{filename}.png")
        fig.savefig(filepath, dpi=300, bbox_inches="tight")
        print(f"图表已保存: {filepath}")

    def _save_instance_results(self, instance_results: Dict):
        """保存实例结果"""
        solutions_dir = os.path.join(
            os.path.dirname(self.data_file), "results", "solutions"
        )
        os.makedirs(solutions_dir, exist_ok=True)

        instance_id = instance_results["instance_id"]

        # 保存文本结果
        result_file = os.path.join(solutions_dir, f"instance_{instance_id}_results.txt")
        with open(result_file, "w", encoding="utf-8") as f:
            f.write(f"CVRP实例 {instance_id} 求解结果\n")
            f.write("=" * 50 + "\n\n")

            # 实例信息
            info = instance_results["instance_info"]
            f.write("实例信息:\n")
            f.write(f"  节点数: {info['num_nodes']}\n")
            f.write(f"  车辆数: {info['num_vehicles']}\n")
            f.write(f"  容量: {info['capacity']}\n")
            f.write(
                f"  总需求: {sum(d for nid, d in info['demands'].items() if nid != 1)}\n"
            )
            f.write("\n")

            # 算法结果
            for algorithm, result in instance_results["algorithms"].items():
                f.write(f"{algorithm.upper()} 算法结果:\n")
                f.write("-" * 30 + "\n")

                if "error" in result:
                    f.write(f"  错误: {result['error']}\n")
                else:
                    f.write(f"  最佳距离: {result['distance']:.2f}\n")
                    f.write(f"  运行时间: {result['runtime']:.2f} 秒\n")
                    f.write(
                        f"  解可行性: {'可行' if result['is_feasible'] else '不可行'}\n"
                    )

                    # 路径详情
                    f.write("  路径方案:\n")
                    for i, route in enumerate(result["solution"]):
                        if route:
                            route_nodes = [
                                instance_results["node_ids"][idx] for idx in route
                            ]
                            route_demand = sum(
                                info["demands"].get(nid, 0) for nid in route_nodes
                            )
                            f.write(
                                f"    路径 {i + 1}: 仓库 -> {' -> '.join(map(str, route_nodes))} -> 仓库 "
                                f"(需求: {route_demand})\n"
                            )
                f.write("\n")

        print(f"结果已保存: {result_file}")

    def solve_all_instances(
        self, algorithms: List[str] = ["genetic", "simulated_annealing", "tabu_search"]
    ):
        """求解所有实例"""
        print(f"\n开始求解所有 {len(self.instances)} 个实例")
        print("=" * 60)

        for instance in self.instances:
            instance_id = instance["instance_id"]
            try:
                self.solve_instance(instance_id, algorithms, save_results=True)
            except Exception as e:
                print(f"求解实例 {instance_id} 时出错: {e}")

        # 生成综合报告
        self._generate_summary_report()

    def _generate_summary_report(self):
        """生成综合报告"""
        if not self.results:
            return

        results_dir = os.path.join(os.path.dirname(self.data_file), "results")
        report_file = os.path.join(results_dir, "summary_report.txt")

        with open(report_file, "w", encoding="utf-8") as f:
            f.write("CVRP算法性能综合报告\n")
            f.write("=" * 60 + "\n\n")

            # 统计表头
            f.write(
                f"{'实例':<8} {'算法':<20} {'最佳距离':<12} {'运行时间(秒)':<12} {'可行性':<8}\n"
            )
            f.write("-" * 60 + "\n")

            # 统计每个实例的结果
            for instance_id, result in self.results.items():
                for algorithm, algo_result in result["algorithms"].items():
                    if "error" not in algo_result:
                        f.write(
                            f"{instance_id:<8} {algorithm:<20} "
                            f"{algo_result['distance']:<12.2f} "
                            f"{algo_result['runtime']:<12.2f} "
                            f"{'是' if algo_result['is_feasible'] else '否':<8}\n"
                        )

            f.write("\n")

            # 算法性能比较
            f.write("算法性能统计:\n")
            f.write("-" * 30 + "\n")

            algorithm_stats = {}
            for instance_id, result in self.results.items():
                for algorithm, algo_result in result["algorithms"].items():
                    if "error" not in algo_result:
                        if algorithm not in algorithm_stats:
                            algorithm_stats[algorithm] = {
                                "distances": [],
                                "runtimes": [],
                                "feasible_count": 0,
                            }

                        algorithm_stats[algorithm]["distances"].append(
                            algo_result["distance"]
                        )
                        algorithm_stats[algorithm]["runtimes"].append(
                            algo_result["runtime"]
                        )
                        if algo_result["is_feasible"]:
                            algorithm_stats[algorithm]["feasible_count"] += 1

            for algorithm, stats in algorithm_stats.items():
                f.write(f"\n{algorithm.upper()}:\n")
                f.write(
                    f"  平均距离: {sum(stats['distances']) / len(stats['distances']):.2f}\n"
                )
                f.write(
                    f"  平均运行时间: {sum(stats['runtimes']) / len(stats['runtimes']):.2f} 秒\n"
                )
                f.write(
                    f"  可行解数量: {stats['feasible_count']}/{len(stats['distances'])}\n"
                )
                f.write(f"  最佳距离: {min(stats['distances']):.2f}\n")
                f.write(f"  最差距离: {max(stats['distances']):.2f}\n")

        print(f"综合报告已保存: {report_file}")


if __name__ == "__main__":
    # 主程序
    import sys
    import os

    # 获取数据文件路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    data_file = os.path.join(os.path.dirname(current_dir), "CVRP-test-5.txt")

    if not os.path.exists(data_file):
        print(f"数据文件不存在: {data_file}")
        sys.exit(1)

    # 创建求解器
    solver = CVRPSolver(data_file)

    # 求解所有实例
    solver.solve_all_instances(["genetic", "simulated_annealing", "tabu_search"])
