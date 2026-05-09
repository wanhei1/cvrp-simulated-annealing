"""
快速测试CVRP功能
"""

import os
import sys

# 添加src目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(current_dir, "src")
sys.path.append(src_dir)

from utils.data_parser import CVRPDataParser
from utils.distance_calculator import DistanceCalculator
from algorithms.genetic_algorithm import GeneticAlgorithm


def quick_test():
    """快速测试CVRP功能"""
    print("快速测试CVRP功能")
    print("=" * 30)

    try:
        # 1. 测试数据解析
        print("1. 测试数据解析...")
        parser = CVRPDataParser()
        instances = parser.parse_file("CVRP-test-5.txt")
        print(f"   成功加载 {len(instances)} 个实例")

        # 选择最小的实例
        instance = instances[0]
        print(f"   选择实例 {instance['instance_id']}: {instance['num_nodes']} 节点")

        # 2. 测试距离计算
        print("2. 测试距离计算...")
        distance_matrix, node_ids, id_to_index = (
            DistanceCalculator.create_distance_matrix(instance["coordinates"])
        )
        print(f"   距离矩阵大小: {distance_matrix.shape}")

        # 3. 测试遗传算法（小规模参数）
        print("3. 测试遗传算法...")
        ga = GeneticAlgorithm(
            distance_matrix=distance_matrix,
            demands=instance["demands"],
            capacity=instance["capacity"],
            num_vehicles=instance["num_vehicles"],
            node_ids=node_ids,
            population_size=10,  # 小种群
            generations=20,  # 少代数
            mutation_rate=0.1,
            crossover_rate=0.8,
        )

        solution, best_distance, convergence = ga.solve()
        print(f"   最佳距离: {best_distance:.2f}")
        print(f"   路径数量: {len(solution)}")

        # 4. 验证解
        print("4. 验证解...")
        visited_customers = set()
        for route in solution:
            visited_customers.update(route)
        expected_customers = set(range(1, len(node_ids)))

        is_valid = visited_customers == expected_customers
        print(f"   解有效性: {'有效' if is_valid else '无效'}")

        # 5. 显示路径
        print("5. 路径详情:")
        for i, route in enumerate(solution):
            if route:
                route_nodes = [node_ids[idx] for idx in route]
                route_demand = sum(
                    instance["demands"].get(nid, 0) for nid in route_nodes
                )
                print(f"   路径 {i + 1}: {route_nodes} (需求: {route_demand})")

        print("\n测试成功完成！")

    except Exception as e:
        print(f"测试出错: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    quick_test()
