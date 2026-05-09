"""
CVRP主程序入口
"""

import os
import sys
import argparse
from cvrp_solver import CVRPSolver


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="CVRP车辆路径规划问题求解器")

    parser.add_argument(
        "--data", type=str, default="../CVRP-test-5.txt", help="数据文件路径"
    )
    parser.add_argument(
        "--instance",
        type=int,
        default=None,
        help="指定求解的实例ID（不指定则求解所有实例）",
    )
    parser.add_argument(
        "--algorithms",
        nargs="+",
        choices=["genetic", "simulated_annealing", "tabu_search"],
        default=["genetic", "simulated_annealing", "tabu_search"],
        help="选择要使用的算法",
    )
    parser.add_argument("--no-save", action="store_true", help="不保存结果文件")
    parser.add_argument("--show-plots", action="store_true", help="显示图表")

    args = parser.parse_args()

    # 检查数据文件
    if not os.path.isabs(args.data):
        # 相对路径，相对于当前脚本的父目录
        current_dir = os.path.dirname(os.path.abspath(__file__))
        data_file = os.path.join(os.path.dirname(current_dir), args.data.lstrip("../"))
    else:
        data_file = args.data

    if not os.path.exists(data_file):
        print(f"错误: 数据文件不存在 - {data_file}")
        print("请确保数据文件路径正确")
        sys.exit(1)

    print("CVRP车辆路径规划问题求解器")
    print("=" * 50)
    print(f"数据文件: {data_file}")
    print(f"算法: {', '.join(args.algorithms)}")

    try:
        # 创建求解器
        solver = CVRPSolver(data_file)

        if args.instance is not None:
            # 求解指定实例
            print(f"求解实例: {args.instance}")
            result = solver.solve_instance(
                instance_id=args.instance,
                algorithms=args.algorithms,
                save_results=not args.no_save,
                show_plots=args.show_plots,
            )

            # 显示结果摘要
            print(f"\n实例 {args.instance} 求解完成:")
            print("-" * 30)
            for algorithm, algo_result in result["algorithms"].items():
                if "error" not in algo_result:
                    print(
                        f"{algorithm:>15}: 距离={algo_result['distance']:>8.2f}, "
                        f"时间={algo_result['runtime']:>6.2f}s, "
                        f"可行={'是' if algo_result['is_feasible'] else '否'}"
                    )
                else:
                    print(f"{algorithm:>15}: 错误 - {algo_result['error']}")
        else:
            # 求解所有实例
            print("求解所有实例...")
            solver.solve_all_instances(args.algorithms)

        print("\n求解完成！")

        if not args.no_save:
            results_dir = os.path.join(os.path.dirname(data_file), "results")
            print(f"结果已保存到: {results_dir}")

    except KeyboardInterrupt:
        print("\n用户中断程序")
    except Exception as e:
        print(f"程序运行错误: {e}")
        sys.exit(1)


def run_demo():
    """运行演示 - 求解小规模实例"""
    print("运行CVRP求解演示...")

    # 获取数据文件路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    data_file = os.path.join(os.path.dirname(current_dir), "CVRP-test-5.txt")

    if not os.path.exists(data_file):
        print(f"数据文件不存在: {data_file}")
        return

    try:
        # 创建求解器
        solver = CVRPSolver(data_file)

        # 求解第一个实例（通常是最小的）
        print("求解实例 0（演示）...")
        result = solver.solve_instance(
            instance_id=0,
            algorithms=["genetic"],  # 只使用遗传算法演示
            save_results=True,
            show_plots=False,
        )

        print("\n演示完成！")
        print("查看 results/ 目录获取详细结果")

    except Exception as e:
        print(f"演示运行错误: {e}")


if __name__ == "__main__":
    # 如果没有命令行参数，运行演示
    if len(sys.argv) == 1:
        run_demo()
    else:
        main()
