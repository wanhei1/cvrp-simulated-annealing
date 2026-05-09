"""
CVRP求解器快速验证
只对第一个实例进行快速求解，验证算法正确性
"""

from cvrp_solver_improved import CVRPSolver
import time


def quick_test():
    """快速测试第一个实例"""
    print("CVRP快速验证")
    print("=" * 30)

    solver = CVRPSolver()

    # 降低迭代次数以加快测试
    solver.max_iterations = 100
    solver.max_no_improve = 50

    try:
        # 解析实例
        instances = solver.parse_instance("CVRP-test-5.txt")
        instance = instances[0]  # 只测试第一个实例

        print("实例信息:")
        print(f"- 节点数: {instance['num_nodes']}")
        print(f"- 车辆数: {instance['num_vehicles']}")
        print(f"- 容量: {instance['capacity']}")

        # 求解
        start_time = time.time()
        solution, cost = solver.simulated_annealing(instance)
        end_time = time.time()

        # 结果
        known_optimal = 450
        gap = (cost - known_optimal) / known_optimal * 100
        score = max(0, 2 - cost / known_optimal)

        print("\n求解结果:")
        print(f"- 总成本: {cost}")
        print(f"- 已知最优: {known_optimal}")
        print(f"- 相对误差: {gap:.2f}%")
        print(f"- 预期得分: {score:.3f}/2.0")
        print(f"- 求解时间: {end_time - start_time:.2f}秒")
        print(f"- 路径数: {len(solution)}")

        # 验证解的可行性
        if solver.is_feasible(solution):
            print("✓ 解满足所有约束条件")
        else:
            print("✗ 解不满足约束条件")

        print("\n快速验证完成！")

    except Exception as e:
        print(f"验证失败: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    quick_test()
