"""
CVRP求解器测试脚本
快速测试功能是否正常
"""

from cvrp_solver import CVRPSolver


def test_solver():
    """测试求解器"""
    print("CVRP模拟退火求解器测试")
    print("=" * 50)

    solver = CVRPSolver()

    # 测试解析功能
    try:
        instances = solver.parse_instance("CVRP-test-5.txt")
        print(f"成功解析 {len(instances)} 个实例")
        # 测试第一个实例
        print("\n测试实例0:")
        print(f"节点数: {instances[0]['num_nodes']}")
        print(f"车辆数: {instances[0]['num_vehicles']}")
        print(f"容量: {instances[0]['capacity']}")

        # 快速求解第一个实例
        solution, cost = solver.simulated_annealing(instances[0])
        print(f"求解结果: {cost}")
        print(f"路径数: {len(solution)}")

        print("\n测试成功！")

    except Exception as e:
        print(f"测试失败: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    test_solver()
