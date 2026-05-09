# main.py
from zuiyouhua import (
    simulated_annealing,
    plot_solution,
    plot_convergence,
)
import os
import yaml
from distance_calculator import DistanceCalculator


def load_instance(file_path):
    """加载单个CVRP实例文件"""
    with open(file_path, "r") as f:
        lines = f.readlines()

    # 找到关键行的索引
    node_coords_start = None
    demand_start = None
    capacity = None

    for i, line in enumerate(lines):
        if line.strip().startswith("CAPACITY"):
            capacity = int(line.split(":")[1].strip())
        elif line.strip() == "NODE_COORD_SECTION":
            node_coords_start = i + 1
        elif line.strip() == "DEMAND_SECTION":
            demand_start = i + 1
            break

    if capacity is None or node_coords_start is None or demand_start is None:
        raise ValueError("文件格式不正确")

    # 读取坐标
    coords = {}
    for i in range(node_coords_start, demand_start - 1):
        parts = lines[i].strip().split()
        if len(parts) >= 3:
            node_id = int(parts[0])
            x, y = int(parts[1]), int(parts[2])
            coords[node_id] = (x, y)

    # 读取需求
    demands = {}
    for i in range(demand_start, len(lines)):
        line = lines[i].strip()
        if line.startswith("+") or not line:  # 实例结束标志
            break
        parts = line.split()
        if len(parts) >= 2:
            node_id = int(parts[0])
            demand = int(parts[1])
            demands[node_id] = demand

    # 转换为列表格式（索引0对应节点1）
    max_node = max(coords.keys())
    coords_list = [(0, 0)] * (max_node + 1)
    demands_list = [0] * (max_node + 1)

    for node_id in coords:
        coords_list[node_id] = coords[node_id]
        demands_list[node_id] = demands.get(node_id, 0)

    return coords_list, demands_list, capacity


def load_all_instances(file_path):
    """从包含多个实例的文件中加载所有实例"""
    with open(file_path, "r") as f:
        content = f.read()

    # 按实例分割
    instances = content.split("+++++++++++++++++++++++++++++")[1:]  # 跳过第一个空部分

    all_instances = []
    for i, instance_text in enumerate(instances):
        if not instance_text.strip():
            continue

        # 为每个实例创建临时文件
        temp_file = f"temp_instance_{i}.txt"
        with open(temp_file, "w") as f:
            f.write(instance_text.strip())

        try:
            coords, demands, capacity = load_instance(temp_file)
            all_instances.append((coords, demands, capacity, f"instance_{i}"))
        except Exception as e:
            print(f"Error loading instance {i}: {e}")
            continue
        finally:
            if os.path.exists(temp_file):
                os.remove(temp_file)

    return all_instances


def run_all_instances(data_file, output_dir, config_file, use_scaled_distance=False):
    """
    运行所有实例
    
    参数:
        data_file: 数据文件路径
        output_dir: 输出目录
        config_file: 配置文件路径
        use_scaled_distance: 是否使用缩放距离（兼容test_improved.py）
    """
    with open(config_file, "r") as f:
        config = yaml.safe_load(f)

    # 加载所有实例
    all_instances = load_all_instances(data_file)

    print(f"找到 {len(all_instances)} 个实例")
    
    # 创建距离计算器
    distance_calculator = None
    if use_scaled_distance:
        distance_calculator = DistanceCalculator(scale_factor=0.2)
        print("使用缩放距离 (缩放因子: 0.2)")

    for coords, demands, capacity, instance_name in all_instances:
        print(f"正在处理 {instance_name}...")

        solution, cost, convergence = simulated_annealing(
            coords, demands, capacity, config, distance_calculator
        )

        instance_output_dir = os.path.join(output_dir, instance_name)
        os.makedirs(instance_output_dir, exist_ok=True)

        if config.get("save_plots", True):
            plot_solution(
                coords, solution, os.path.join(instance_output_dir, "route.png")
            )
            plot_convergence(
                convergence, os.path.join(instance_output_dir, "convergence.png")
            )

        with open(
            os.path.join(instance_output_dir, "result.txt"), "w", encoding="utf-8"
        ) as f:
            f.write(f"最短路径长度: {cost}\n")
            f.write(f"车辆数量: {len(solution)}\n")
            f.write(f"车辆容量限制: {capacity}\n\n")
            for i, route in enumerate(solution):
                if route:  # 只显示非空路径
                    f.write(f"车辆{i + 1} 路径: {' -> '.join(map(str, route))}\n")
                    # 计算路径负载
                    load = sum(demands[node] for node in route)
                    f.write(f"车辆{i + 1} 负载: {load}/{capacity}\n\n")

        print(f"{instance_name} 完成，最短距离: {cost}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="CVRP求解器")
    parser.add_argument("--scaled", action="store_true", help="使用缩放距离(×0.2)，兼容test_improved.py")
    parser.add_argument("--data", default="CVRP-test-5.txt", help="数据文件路径")
    parser.add_argument("--output", default="output", help="输出目录")
    parser.add_argument("--config", default="config.yaml", help="配置文件路径")
    
    args = parser.parse_args()
    
    # 如果使用缩放距离，更改输出目录
    output_dir = args.output
    if args.scaled:
        output_dir = f"{args.output}_scaled"
    
    run_all_instances(args.data, output_dir, args.config, args.scaled)
