import argparse
import os
import sys
import matplotlib.pyplot as plt
from sa_solver import solve_cvrp
from utils import parse_cvrp_data

def split_instances(data):
    """
    将data.txt按instance分割，返回每个实例的字符串列表
    """
    lines = data.splitlines()
    instances = []
    curr = []
    for line in lines:
        # 检测到新实例的开头时，将当前实例保存
        if line.strip().startswith('instance') and curr:
            instances.append('\n'.join(curr))
            curr = [line]
        else:
            curr.append(line)
    if curr:
        instances.append('\n'.join(curr))
    # 只保留包含NODE_COORD_SECTION的有效实例
    return [inst for inst in instances if 'NODE_COORD_SECTION' in inst]

def plot_routes(coords, routes, title, save_path=None):
    """
    可视化每辆车的路径，并保存图片（全英文，兼容性好）
    coords: 节点坐标列表
    routes: 每辆车的路径
    title: 图片标题
    save_path: 图片保存路径
    """
    plt.figure(figsize=(8, 6))
    x, y = zip(*coords)
    plt.scatter(x, y, c='blue', label='Customer/Depot')  # 所有点
    plt.scatter([coords[0][0]], [coords[0][1]], c='red', label='Depot', s=100)  # 仓库
    colors = plt.get_cmap('tab10', len(routes))  # 不同车辆不同颜色
    for idx, route in enumerate(routes):
        rx = [coords[i][0] for i in route]
        ry = [coords[i][1] for i in route]
        plt.plot(rx, ry, marker='o', label=f'Vehicle {idx+1}', color=colors(idx))
    plt.title(title)
    plt.legend()
    plt.xlabel('X')
    plt.ylabel('Y')
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')  # 保存图片
    plt.close()

def plot_convergence(log, title, save_path=None):
    """
    可视化收敛曲线（最优距离随迭代变化），并保存图片
    log: [(迭代次数, 温度, 当前最优距离), ...]
    title: 图片标题
    save_path: 图片保存路径
    """
    plt.figure(figsize=(7, 4))
    iters, temps, bests = zip(*log)
    plt.plot(iters, bests, label='Best Distance')  # 绘制最优距离曲线
    plt.title(title)
    plt.xlabel('Iteration')
    plt.ylabel('Best Distance')
    plt.grid(True)
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')  # 保存图片
    plt.close()

def main():
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="CVRP 批量求解与可视化")
    parser.add_argument('data_path', type=str, help='数据文件路径')
    parser.add_argument('--outdir', type=str, default='output', help='结果输出目录')
    parser.add_argument('--result_file', type=str, default='cvrp_results.txt', help='汇总结果文件名')
    args = parser.parse_args()

    # 检查数据文件是否存在
    if not os.path.exists(args.data_path):
        print(f"文件不存在: {args.data_path}")
        sys.exit(1)
    os.makedirs(args.outdir, exist_ok=True)  # 创建输出目录
    with open(args.data_path, 'r', encoding='utf-8') as f:
        data = f.read()
    instances = split_instances(data)  # 分割所有实例
    all_results = []  # 用于保存所有实例的文本结果
    for idx, inst in enumerate(instances):
        print(f"\n===== Instance {idx} =====")
        result = solve_cvrp(inst)  # 求解当前实例
        coords, _, _, _, _ = parse_cvrp_data(inst)
        # 保存路径可视化图片
        route_img = os.path.join(args.outdir, f'instance_{idx}_routes.png')
        plot_routes(coords, result['routes'], f'Instance {idx} CVRP Routes', save_path=route_img)
        # 保存收敛曲线图片
        conv_img = os.path.join(args.outdir, f'instance_{idx}_convergence.png')
        plot_convergence(result['log'], f'Instance {idx} Convergence', save_path=conv_img)
        # 汇总文本结果
        res_lines = [f'===== Instance {idx} =====']
        for i, (route, dist) in enumerate(zip(result['routes'], result['route_distances'])):
            res_lines.append(f"Vehicle {i+1} Route: {route} Distance: {dist:.2f}")
        res_lines.append(f"Total Distance: {result['total_distance']:.2f}")
        all_results.append('\n'.join(res_lines))
    # 写入所有实例的汇总结果到文件
    result_path = os.path.join(args.outdir, args.result_file)
    with open(result_path, 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(all_results))
    print(f"所有结果已保存到: {result_path}")

if __name__ == "__main__":
    main()
