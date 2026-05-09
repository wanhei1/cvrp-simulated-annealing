"""
CVRP改进版求解器快速验证
测试多种初始解方法和多重启机制
"""

from cvrp_solver_improved import CVRPSolver
import time


def test_improved_solver():
    """测试改进版求解器"""
    print("CVRP改进版求解器测试")
    print("=" * 40)

    solver = CVRPSolver()

    try:
        # 解析实例
        instances = solver.parse_instance("CVRP-test-5.txt")
        instance = instances[0]  # 只测试第一个实例

        print("实例信息:")
        print(f"- 节点数: {instance['num_nodes']}")
        print(f"- 车辆数: {instance['num_vehicles']}")
        print(f"- 容量: {instance['capacity']}")

        # 测试不同初始解方法
        print("\n=== 测试不同初始解方法 ===")
        methods = ["random", "nearest", "savings"]

        for method in methods:
            print(f"\n测试{method}初始解:")
            start_time = time.time()
            solution, cost = solver.simulated_annealing_single_run(instance, method)
            end_time = time.time()

            known_optimal = 450
            gap = (cost - known_optimal) / known_optimal * 100

            print(f"- 成本: {cost}")
            print(f"- 相对误差: {gap:.2f}%")
            print(f"- 时间: {end_time - start_time:.2f}秒")

        # 测试多重启机制
        print(f"\n=== 测试多重启机制 ===")
        start_time = time.time()
        solution, cost = solver.simulated_annealing(instance)
        end_time = time.time()

        known_optimal = 450
        gap = (cost - known_optimal) / known_optimal * 100
        score = max(0, 2 - cost / known_optimal)

        print(f"\n多重启最终结果:")
        print(f"- 总成本: {cost}")
        print(f"- 已知最优: {known_optimal}")
        print(f"- 相对误差: {gap:.2f}%")
        print(f"- 预期得分: {score:.3f}/2.0")
        print(f"- 总时间: {end_time - start_time:.2f}秒")
        print(f"- 路径数: {len(solution)}")

        # 验证解的可行性
        if solver.is_feasible(solution):
            print("✓ 解满足所有约束条件")
        else:
            print("✗ 解不满足约束条件")

        print("\n改进版测试完成！")

    except Exception as e:
        print(f"测试失败: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    test_improved_solver()
