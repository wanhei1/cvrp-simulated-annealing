import matplotlib.pyplot as plt
import pandas as pd
from optimized_vrp_solver import OptimizedCVRPSolver, read_vrp_data

# 设置matplotlib中文字体支持
plt.rcParams["font.sans-serif"] = [
    "SimHei",
    "Microsoft YaHei",
    "DejaVu Sans",
]  # 用来正常显示中文标签
plt.rcParams["axes.unicode_minus"] = False  # 用来正常显示负号


def parameter_experiment():
    """进行参数实验，测试不同参数对算法性能的影响"""
    print("开始全实例参数实验...")

    filename = "CVRP-test-5.txt"

    # 存储所有实例的实验结果
    all_temp_results = []
    all_iter_results = []
    all_final_temp_results = []

    # 对每个实例进行参数实验
    for instance_num in range(6):
        print(f"\n{'=' * 50}")
        print(f"实例 {instance_num} 参数实验")
        print(f"{'=' * 50}")

        try:
            num_nodes, num_vehicles, capacity, coords, demand = read_vrp_data(
                filename, instance_num
            )
            print(f"实例规模: {num_nodes} 节点, {num_vehicles} 车辆, 容量 {capacity}")

            # 实验1：测试不同初始温度
            print(f"\n实例 {instance_num} - 实验1：测试不同初始温度")
            initial_temps = [500, 1000, 5000, 10000]

            for temp in initial_temps:
                print(f"  测试初始温度: {temp}")
                solver = OptimizedCVRPSolver(coords, demand, num_vehicles, capacity)
                best_solution, best_distance, _, _ = solver.simulated_annealing(
                    initial_temp=temp, final_temp=1, max_iterations=1000
                )
                all_temp_results.append([instance_num, temp, best_distance])
                print(f"    结果距离: {best_distance}")

            # 实验2：测试不同迭代次数
            print(f"\n实例 {instance_num} - 实验2：测试不同迭代次数")
            iterations = [5000, 10000, 20000, 50000]

            for max_iter in iterations:
                print(f"  测试迭代次数: {max_iter}")
                solver = OptimizedCVRPSolver(coords, demand, num_vehicles, capacity)
                best_solution, best_distance, _, _ = solver.simulated_annealing(
                    initial_temp=1000, final_temp=1, max_iterations=max_iter
                )
                all_iter_results.append([instance_num, max_iter, best_distance])
                print(f"    结果距离: {best_distance}")

            # 实验3：测试不同降温速率
            print(f"\n实例 {instance_num} - 实验3：测试不同终止温度")
            final_temps = [0.001, 0.01, 0.1, 1]

            for final_temp in final_temps:
                print(f"  测试终止温度: {final_temp}")
                solver = OptimizedCVRPSolver(coords, demand, num_vehicles, capacity)
                best_solution, best_distance, _, _ = solver.simulated_annealing(
                    initial_temp=1000, final_temp=final_temp, max_iterations=1000
                )
                all_final_temp_results.append([instance_num, final_temp, best_distance])
                print(f"    结果距离: {best_distance}")

        except Exception as e:
            print(f"实例 {instance_num} 参数实验失败: {e}")
            continue

    # 保存所有实例的实验结果
    print(f"\n{'=' * 60}")
    print("保存全实例参数实验结果...")
    print(f"{'=' * 60}")

    # 保存初始温度实验结果
    df_temp = pd.DataFrame(
        all_temp_results, columns=["Instance", "Initial_Temperature", "Best_Distance"]
    )
    df_temp.to_csv("all_instances_temp_experiment.csv", index=False)

    # 保存迭代次数实验结果
    df_iter = pd.DataFrame(
        all_iter_results, columns=["Instance", "Max_Iterations", "Best_Distance"]
    )
    df_iter.to_csv("all_instances_iterations_experiment.csv", index=False)

    # 保存终止温度实验结果
    df_final = pd.DataFrame(
        all_final_temp_results,
        columns=["Instance", "Final_Temperature", "Best_Distance"],
    )
    df_final.to_csv("all_instances_final_temp_experiment.csv", index=False)

    # 绘制多实例参数实验结果图
    plot_multi_instance_results(
        all_temp_results, all_iter_results, all_final_temp_results
    )

    print("\n全实例参数实验完成！")
    print("结果已保存到:")
    print("  - all_instances_temp_experiment.csv")
    print("  - all_instances_iterations_experiment.csv")
    print("  - all_instances_final_temp_experiment.csv")
    print("图表已保存到: multi_instance_parameter_experiments.png")


def plot_multi_instance_results(temp_results, iter_results, final_temp_results):
    """绘制多实例参数实验结果"""
    fig, axes = plt.subplots(2, 3, figsize=(18, 12))
    colors = ["red", "blue", "green", "orange", "purple", "brown"]

    # 按实例分组绘制初始温度实验结果
    ax1 = axes[0, 0]
    temp_df = pd.DataFrame(
        temp_results, columns=["Instance", "Initial_Temperature", "Best_Distance"]
    )
    for i in range(6):
        instance_data = temp_df[temp_df["Instance"] == i]
        if not instance_data.empty:
            ax1.plot(
                instance_data["Initial_Temperature"],
                instance_data["Best_Distance"],
                "o-",
                color=colors[i],
                label=f"Instance {i}",
                linewidth=2,
                markersize=6,
            )
    ax1.set_xlabel("Initial Temperature")
    ax1.set_ylabel("Best Distance")
    ax1.set_title("Effect of Initial Temperature")
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # 按实例分组绘制迭代次数实验结果
    ax2 = axes[0, 1]
    iter_df = pd.DataFrame(
        iter_results, columns=["Instance", "Max_Iterations", "Best_Distance"]
    )
    for i in range(6):
        instance_data = iter_df[iter_df["Instance"] == i]
        if not instance_data.empty:
            ax2.plot(
                instance_data["Max_Iterations"],
                instance_data["Best_Distance"],
                "o-",
                color=colors[i],
                label=f"Instance {i}",
                linewidth=2,
                markersize=6,
            )
    ax2.set_xlabel("Max Iterations")
    ax2.set_ylabel("Best Distance")
    ax2.set_title("Effect of Max Iterations")
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    # 按实例分组绘制终止温度实验结果
    ax3 = axes[0, 2]
    final_df = pd.DataFrame(
        final_temp_results, columns=["Instance", "Final_Temperature", "Best_Distance"]
    )
    for i in range(6):
        instance_data = final_df[final_df["Instance"] == i]
        if not instance_data.empty:
            ax3.plot(
                instance_data["Final_Temperature"],
                instance_data["Best_Distance"],
                "o-",
                color=colors[i],
                label=f"Instance {i}",
                linewidth=2,
                markersize=6,
            )
    ax3.set_xlabel("Final Temperature")
    ax3.set_ylabel("Best Distance")
    ax3.set_title("Effect of Final Temperature")
    ax3.legend()
    ax3.grid(True, alpha=0.3)

    # 绘制平均效果图
    ax4 = axes[1, 0]
    avg_temp_effect = temp_df.groupby("Initial_Temperature")["Best_Distance"].mean()
    ax4.plot(
        avg_temp_effect.index, avg_temp_effect.values, "ko-", linewidth=3, markersize=8
    )
    ax4.set_xlabel("Initial Temperature")
    ax4.set_ylabel("Average Best Distance")
    ax4.set_title("Average Effect of Initial Temperature")
    ax4.grid(True, alpha=0.3)

    ax5 = axes[1, 1]
    avg_iter_effect = iter_df.groupby("Max_Iterations")["Best_Distance"].mean()
    ax5.plot(
        avg_iter_effect.index, avg_iter_effect.values, "ko-", linewidth=3, markersize=8
    )
    ax5.set_xlabel("Max Iterations")
    ax5.set_ylabel("Average Best Distance")
    ax5.set_title("Average Effect of Max Iterations")
    ax5.grid(True, alpha=0.3)

    ax6 = axes[1, 2]
    avg_final_effect = final_df.groupby("Final_Temperature")["Best_Distance"].mean()
    ax6.plot(
        avg_final_effect.index,
        avg_final_effect.values,
        "ko-",
        linewidth=3,
        markersize=8,
    )
    ax6.set_xlabel("Final Temperature")
    ax6.set_ylabel("Average Best Distance")
    ax6.set_title("Average Effect of Final Temperature")
    ax6.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(
        "multi_instance_parameter_experiments.png", dpi=300, bbox_inches="tight"
    )
    plt.close()

    print("多实例参数实验图表已保存: multi_instance_parameter_experiments.png")


def generate_comprehensive_report():
    """生成综合实验报告"""
    print("\n生成综合实验报告...")

    filename = "CVRP-test-5.txt"
    results = []

    # 对每个实例运行多次实验
    for instance_num in range(6):
        print(f"测试实例 {instance_num}...")

        try:
            num_nodes, num_vehicles, capacity, coords, demand = read_vrp_data(
                filename, instance_num
            )

            # 运行5次取最好结果
            best_distances = []
            for run in range(5):
                solver = OptimizedCVRPSolver(coords, demand, num_vehicles, capacity)
                _, best_distance, _, _ = solver.simulated_annealing(
                    initial_temp=1000, final_temp=1, max_iterations=2000
                )
                best_distances.append(best_distance)

            min_distance = min(best_distances)
            avg_distance = sum(best_distances) / len(best_distances)
            max_distance = max(best_distances)

            results.append(
                [
                    instance_num,
                    num_nodes,
                    num_vehicles,
                    capacity,
                    min_distance,
                    avg_distance,
                    max_distance,
                    sum(demand),  # 总需求
                ]
            )

            print(
                f"  实例 {instance_num}: 最佳={min_distance}, 平均={avg_distance:.1f}, 最差={max_distance}"
            )

        except Exception as e:
            print(f"  实例 {instance_num} 失败: {e}")

    # 保存综合报告
    df_report = pd.DataFrame(
        results,
        columns=[
            "Instance",
            "Nodes",
            "Vehicles",
            "Capacity",
            "Best_Distance",
            "Avg_Distance",
            "Worst_Distance",
            "Total_Demand",
        ],
    )
    df_report.to_csv("comprehensive_report.csv", index=False)

    print("综合报告已保存到: comprehensive_report.csv")

    return df_report


if __name__ == "__main__":
    # 运行参数实验
    parameter_experiment()

    # 生成综合报告
    report_df = generate_comprehensive_report()

    print("\n=== 所有实验完成 ===")
    print("\n综合报告概览:")
    print(report_df.to_string(index=False))
