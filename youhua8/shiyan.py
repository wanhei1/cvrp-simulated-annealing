import os
import yaml
import csv
import time
from zuiyouhua import simulated_annealing
from main import load_all_instances


def run_experiments(
    data_file, config_template_path, output_csv_path, param_name, param_values
):
    """运行多重参数实验"""
    with open(config_template_path, "r") as f:
        base_config = yaml.safe_load(f)

    # 加载所有实例
    all_instances = load_all_instances(data_file)

    print(f"找到 {len(all_instances)} 个实例，开始实验...")

    with open(output_csv_path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        header = ["Instance", param_name, "Best_Distance", "Iterations", "Time(s)"]
        writer.writerow(header)

        for val in param_values:
            config = base_config.copy()
            config[param_name] = val
            config["save_plots"] = False
            config["experiment_mode"] = True

            print(f"测试参数 {param_name} = {val}")

            for coords, demands, capacity, instance_name in all_instances:
                start_time = time.time()
                solution, cost, convergence = simulated_annealing(
                    coords, demands, capacity, config
                )
                elapsed_time = time.time() - start_time

                writer.writerow(
                    [instance_name, val, cost, len(convergence), round(elapsed_time, 3)]
                )

                print(f"  {instance_name}: 距离={cost}, 时间={elapsed_time:.3f}s")

    print(f"实验完成！结果已保存到 {output_csv_path}")


if __name__ == "__main__":
    # 确保结果目录存在
    os.makedirs("results", exist_ok=True)

    # 以 T_initial 为例进行多重实验
    values = [100, 300, 500, 1000, 1500]
    run_experiments(
        "CVRP-test-5.txt",
        "config.yaml",
        "results/experiment_results.csv",
        "T_initial",
        values,
    )
