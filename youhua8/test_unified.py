#!/usr/bin/env python3
"""
CVRP统一测试工具
支持使用不同的距离计算方法比较结果
"""

import time
import argparse
import yaml
from main import load_all_instances
from zuiyouhua import simulated_annealing, plot_solution, plot_convergence
from distance_calculator import DistanceCalculator


def run_cvrp_with_distance_method(
    instance_file="CVRP-test-5.txt",
    config_file="config.yaml",
    instance_idx=0,
    distance_method="euclidean",
    scale_factor=1.0,
    rounding="round",
    save_results=True,
):
    """
    使用指定的距离计算方法运行CVRP求解器

    参数:
        instance_file: CVRP实例文件路径
        config_file: 配置文件路径
        instance_idx: 实例索引，默认为0（第一个实例）
        distance_method: 距离计算方法，可选"euclidean"或"manhattan"
        scale_factor: 距离缩放因子，默认为1.0（不缩放）
        rounding: 取整方式，可选"round"、"floor"、"ceiling"、"none"
        save_results: 是否保存结果和图表
    """
    # 加载配置
    with open(config_file, "r") as f:
        config = yaml.safe_load(f)

    # 加载实例
    all_instances = load_all_instances(instance_file)
    if instance_idx >= len(all_instances):
        raise ValueError(f"实例索引{instance_idx}超出范围，实例文件中只有{len(all_instances)}个实例")

    instance = all_instances[instance_idx]
    coords, demands, capacity, name = instance

    # 创建距离计算器
    calculator = DistanceCalculator(distance_method, scale_factor, rounding)
    calculator_name = calculator.get_name()

    print("===== 运行CVRP求解器 =====")
    print(f"实例: {name}")
    print(f"节点数: {len(coords)}")
    print(f"距离计算方法: {calculator_name}")

    # 运行模拟退火算法
    start_time = time.time()
    solution, cost, convergence = simulated_annealing(coords, demands, capacity, config, calculator)
    runtime = time.time() - start_time

    print(f"求解完成: 总成本 = {cost}, 用时 = {runtime:.2f}秒")
    print(f"车辆数: {len(solution)}")

    # 如果指定了标准的"最优解"，可以计算相对误差
    if distance_method == "euclidean" and scale_factor == 0.2 and rounding == "round":
        expected_optimal = 450
        gap = (cost - expected_optimal) / expected_optimal * 100
        score = max(0, 2 - cost / expected_optimal)
        print(f"使用缩放因子0.2的期望最优解: {expected_optimal}")
        print(f"相对误差: {gap:.2f}%")
        print(f"得分: {score:.3f}/2.0")

    # 保存结果
    if save_results:
        import os

        output_dir = f"output_{calculator_name.replace(' ', '_')}"
        os.makedirs(output_dir, exist_ok=True)

        if config.get("save_plots", True):
            plot_solution(coords, solution, os.path.join(output_dir, "route.png"))
            plot_convergence(convergence, os.path.join(output_dir, "convergence.png"))

        with open(os.path.join(output_dir, "result.txt"), "w", encoding="utf-8") as f:
            f.write(f"距离计算方法: {calculator_name}\n")
            f.write(f"最短路径长度: {cost}\n")
            f.write(f"车辆数量: {len(solution)}\n")
            f.write(f"车辆容量限制: {capacity}\n")
            f.write(f"计算时间: {runtime:.2f}秒\n\n")
            for i, route in enumerate(solution):
                if route:  # 只显示非空路径
                    f.write(f"车辆{i + 1} 路径: {' -> '.join(map(str, route))}\n")
                    # 计算路径负载
                    load = sum(demands[node] for node in route)
                    f.write(f"车辆{i + 1} 负载: {load}/{capacity}\n\n")

    return {
        "solution": solution,
        "cost": cost,
        "runtime": runtime,
        "calculator": calculator
    }


def compare_distance_methods():
    """比较不同距离计算方法的结果"""
    # 使用标准距离计算
    print("\n===== 标准欧几里得距离 =====")
    standard_result = run_cvrp_with_distance_method(save_results=True)
    
    # 使用缩放距离计算（兼容test_improved.py）
    print("\n===== 缩放欧几里得距离(0.2) =====")
    scaled_result = run_cvrp_with_distance_method(
        scale_factor=0.2,
        save_results=True
    )
    
    # 回显比较结果
    print("\n===== 结果比较 =====")
    print(f"标准欧几里得距离: {standard_result['cost']}")
    print(f"缩放欧几里得(0.2): {scaled_result['cost']}")
    
    # 计算标准距离下的缩放解成本
    standard_calc = DistanceCalculator()
    from distance_calculator import total_distance
    scaled_solution_standard_cost = total_distance(
        scaled_result['solution'], 
        load_all_instances("CVRP-test-5.txt")[0][0],
        standard_calc
    )
    
    print(f"缩放解在标准距离下的成本: {scaled_solution_standard_cost}")
    

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CVRP求解器测试工具")
    parser.add_argument("--method", default="euclidean", choices=["euclidean", "manhattan"], 
                      help="距离计算方法")
    parser.add_argument("--scale", type=float, default=1.0, help="距离缩放因子")
    parser.add_argument("--rounding", default="round", choices=["round", "floor", "ceiling", "none"], 
                      help="数值取整方式")
    parser.add_argument("--compare", action="store_true", help="比较标准距离和缩放距离(0.2)的结果")
    
    args = parser.parse_args()
    
    if args.compare:
        compare_distance_methods()
    else:
        run_cvrp_with_distance_method(
            distance_method=args.method,
            scale_factor=args.scale,
            rounding=args.rounding,
        )
