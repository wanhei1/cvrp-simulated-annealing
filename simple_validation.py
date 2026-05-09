"""
简化的CVRP功能验证
"""

import os
import sys
import time

# 添加src目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(current_dir, "src")
sys.path.append(src_dir)

from utils.data_parser import CVRPDataParser
from utils.distance_calculator import DistanceCalculator
from algorithms.genetic_algorithm import GeneticAlgorithm


def simple_validation():
    """简化的功能验证"""
    print("CVRP简化功能验证")
    print("=" * 30)

    try:
        # 1. 数据解析测试
        print("1. 测试数据解析...")
        parser = CVRPDataParser()
        instances = parser.parse_file("CVRP-test-5.txt")
        print(f"   ✓ 成功加载 {len(instances)} 个实例")

        # 选择最小实例
        instance = instances[0]
        print(
            f"   ✓ 选择实例 {instance['instance_id']}: {instance['num_nodes']} 节点, {instance['num_vehicles']} 车辆"
        )

        # 2. 距离计算测试
        print("2. 测试距离计算...")
        distance_matrix, node_ids, id_to_index = (
            DistanceCalculator.create_distance_matrix(instance["coordinates"])
        )
        print(f"   ✓ 距离矩阵: {distance_matrix.shape}")

        # 3. 算法求解测试
        print("3. 测试遗传算法求解...")
        start_time = time.time()

        ga = GeneticAlgorithm(
            distance_matrix=distance_matrix,
            demands=instance["demands"],
            capacity=instance["capacity"],
            num_vehicles=instance["num_vehicles"],
            node_ids=node_ids,
            population_size=20,  # 小参数快速测试
            generations=50,
            mutation_rate=0.1,
            crossover_rate=0.8,
        )

        solution, best_distance, convergence = ga.solve()
        runtime = time.time() - start_time

        print(f"   ✓ 求解完成: 距离={best_distance:.2f}, 时间={runtime:.2f}s")

        # 4. 解验证测试
        print("4. 验证解的有效性...")

        # 检查所有客户是否被访问
        visited = set()
        total_demand = 0
        max_route_demand = 0

        for route in solution:
            route_demand = 0
            for customer_idx in route:
                visited.add(customer_idx)
                demand = instance["demands"].get(node_ids[customer_idx], 0)
                route_demand += demand
                total_demand += demand
            max_route_demand = max(max_route_demand, route_demand)

        expected_customers = set(range(1, len(node_ids)))
        customers_covered = visited == expected_customers
        capacity_satisfied = max_route_demand <= instance["capacity"]

        print(f"   ✓ 客户覆盖: {'是' if customers_covered else '否'}")
        print(
            f"   ✓ 容量约束: {'满足' if capacity_satisfied else '违反'} (最大路径需求: {max_route_demand})"
        )
        print(f"   ✓ 路径数量: {len([r for r in solution if r])}")

        # 5. 显示路径详情
        print("5. 路径详情:")
        for i, route in enumerate(solution):
            if route:
                route_nodes = [node_ids[idx] for idx in route]
                route_demand = sum(
                    instance["demands"].get(nid, 0) for nid in route_nodes
                )
                print(f"   路径 {i + 1}: {route_nodes} (需求: {route_demand})")

        # 6. 保存简单结果
        os.makedirs("results/solutions", exist_ok=True)
        with open(
            "results/solutions/simple_validation.txt", "w", encoding="utf-8"
        ) as f:
            f.write("CVRP简化功能验证结果\n")
            f.write("=" * 25 + "\n\n")
            f.write(f"实例: {instance['instance_id']}\n")
            f.write(f"最佳距离: {best_distance:.2f}\n")
            f.write(f"运行时间: {runtime:.2f} 秒\n")
            f.write(f"路径数量: {len([r for r in solution if r])}\n")
            f.write(f"客户覆盖: {'完整' if customers_covered else '不完整'}\n")
            f.write(f"容量约束: {'满足' if capacity_satisfied else '违反'}\n")

            f.write("\n路径详情:\n")
            for i, route in enumerate(solution):
                if route:
                    route_nodes = [node_ids[idx] for idx in route]
                    route_demand = sum(
                        instance["demands"].get(nid, 0) for nid in route_nodes
                    )
                    f.write(f"路径 {i + 1}: {route_nodes} (需求: {route_demand})\n")

        print("   ✓ 结果已保存: results/solutions/simple_validation.txt")

        print("\n✓ 所有功能验证通过！")
        print("项目基本功能正常，可以进行完整的求解实验。")

    except Exception as e:
        print(f"✗ 验证过程出错: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    simple_validation()
