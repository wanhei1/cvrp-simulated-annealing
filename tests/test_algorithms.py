"""
算法测试模块
"""

import unittest
import numpy as np
import sys
import os

# 添加src目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "src"))

from utils.data_parser import CVRPDataParser
from utils.distance_calculator import DistanceCalculator
from algorithms.genetic_algorithm import GeneticAlgorithm
from algorithms.simulated_annealing import SimulatedAnnealing
from algorithms.tabu_search import TabuSearch


class TestDataParser(unittest.TestCase):
    """测试数据解析器"""

    def setUp(self):
        """设置测试数据"""
        self.parser = CVRPDataParser()
        # 创建测试数据文件内容
        self.test_data = """+++++++++++++++++++++++++++++
instance 0
4 2
CAPACITY : 30
NODE_COORD_SECTION
1 0 0
2 1 1
3 2 0
4 1 -1
DEMAND_SECTION
1 0
2 10
3 15
4 12
+++++++++++++++++++++++++++++"""

    def test_parse_content(self):
        """测试解析内容"""
        # 创建临时文件
        import tempfile

        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".txt") as f:
            f.write(self.test_data)
            temp_file = f.name

        try:
            instances = self.parser.parse_file(temp_file)
            self.assertEqual(len(instances), 1)

            instance = instances[0]
            self.assertEqual(instance["num_nodes"], 4)
            self.assertEqual(instance["num_vehicles"], 2)
            self.assertEqual(instance["capacity"], 30)
            self.assertEqual(len(instance["coordinates"]), 4)
            self.assertEqual(len(instance["demands"]), 4)
        finally:
            os.unlink(temp_file)


class TestDistanceCalculator(unittest.TestCase):
    """测试距离计算器"""

    def setUp(self):
        """设置测试数据"""
        self.coordinates = {1: (0, 0), 2: (1, 1), 3: (2, 0), 4: (1, -1)}

    def test_euclidean_distance(self):
        """测试欧几里得距离"""
        calc = DistanceCalculator()
        dist = calc.euclidean_distance((0, 0), (1, 1))
        self.assertAlmostEqual(dist, 1.414, places=2)

    def test_distance_matrix(self):
        """测试距离矩阵创建"""
        distance_matrix, node_ids, id_to_index = (
            DistanceCalculator.create_distance_matrix(self.coordinates)
        )

        self.assertEqual(distance_matrix.shape, (4, 4))
        self.assertEqual(len(node_ids), 4)
        self.assertEqual(len(id_to_index), 4)

        # 检查对角线为0
        for i in range(4):
            self.assertEqual(distance_matrix[i][i], 0)

    def test_route_distance(self):
        """测试路径距离计算"""
        distance_matrix = np.array(
            [[0, 1, 2, 1], [1, 0, 1, 2], [2, 1, 0, 1], [1, 2, 1, 0]]
        )

        route = [0, 1, 2]
        distance = DistanceCalculator.calculate_route_distance(route, distance_matrix)
        expected = 1 + 1 + 2  # 0->1 + 1->2 + 2->0 (return to depot)
        self.assertEqual(distance, expected)


class TestGeneticAlgorithm(unittest.TestCase):
    """测试遗传算法"""

    def setUp(self):
        """设置测试数据"""
        self.distance_matrix = np.array(
            [
                [0.0, 1.41, 2.0, 1.41],
                [1.41, 0.0, 1.41, 2.0],
                [2.0, 1.41, 0.0, 1.41],
                [1.41, 2.0, 1.41, 0.0],
            ]
        )
        self.demands = {1: 0, 2: 10, 3: 15, 4: 12}
        self.capacity = 20
        self.num_vehicles = 2
        self.node_ids = [1, 2, 3, 4]

    def test_initialization(self):
        """测试算法初始化"""
        ga = GeneticAlgorithm(
            distance_matrix=self.distance_matrix,
            demands=self.demands,
            capacity=self.capacity,
            num_vehicles=self.num_vehicles,
            node_ids=self.node_ids,
            population_size=10,
            generations=5,
        )

        self.assertEqual(ga.population_size, 10)
        self.assertEqual(ga.generations, 5)
        self.assertEqual(len(ga.customers), 3)  # 排除仓库

    def test_initial_population(self):
        """测试初始种群生成"""
        ga = GeneticAlgorithm(
            distance_matrix=self.distance_matrix,
            demands=self.demands,
            capacity=self.capacity,
            num_vehicles=self.num_vehicles,
            node_ids=self.node_ids,
            population_size=5,
            generations=1,
        )

        population = ga.create_initial_population()
        self.assertEqual(len(population), 5)

        # 检查每个解的可行性
        for solution in population:
            self.assertIsInstance(solution, list)
            # 检查所有客户都被访问
            all_customers = []
            for route in solution:
                all_customers.extend(route)
            self.assertEqual(set(all_customers), set(ga.customers))

    def test_fitness_calculation(self):
        """测试适应度计算"""
        ga = GeneticAlgorithm(
            distance_matrix=self.distance_matrix,
            demands=self.demands,
            capacity=self.capacity,
            num_vehicles=self.num_vehicles,
            node_ids=self.node_ids,
        )

        solution = [[1, 2], [3]]  # 示例解
        fitness = ga.calculate_fitness(solution)
        self.assertGreater(fitness, 0)


class TestSimulatedAnnealing(unittest.TestCase):
    """测试模拟退火算法"""

    def setUp(self):
        """设置测试数据"""
        self.distance_matrix = np.array(
            [
                [0.0, 1.41, 2.0, 1.41],
                [1.41, 0.0, 1.41, 2.0],
                [2.0, 1.41, 0.0, 1.41],
                [1.41, 2.0, 1.41, 0.0],
            ]
        )
        self.demands = {1: 0, 2: 10, 3: 15, 4: 12}
        self.capacity = 30
        self.num_vehicles = 2
        self.node_ids = [1, 2, 3, 4]

    def test_initial_solution(self):
        """测试初始解生成"""
        sa = SimulatedAnnealing(
            distance_matrix=self.distance_matrix,
            demands=self.demands,
            capacity=self.capacity,
            num_vehicles=self.num_vehicles,
            node_ids=self.node_ids,
            max_iterations=10,
        )

        solution = sa.generate_initial_solution()
        self.assertIsInstance(solution, list)

        # 检查所有客户都被访问
        all_customers = []
        for route in solution:
            all_customers.extend(route)
        self.assertEqual(set(all_customers), set(sa.customers))

    def test_accept_solution(self):
        """测试接受准则"""
        sa = SimulatedAnnealing(
            distance_matrix=self.distance_matrix,
            demands=self.demands,
            capacity=self.capacity,
            num_vehicles=self.num_vehicles,
            node_ids=self.node_ids,
        )

        # 更好的解应该总是被接受
        self.assertTrue(sa.accept_solution(100, 90, 10))

        # 更差的解在高温下有可能被接受
        # 在低温下不太可能被接受
        self.assertFalse(sa.accept_solution(90, 100, 0.01))


class TestTabuSearch(unittest.TestCase):
    """测试禁忌搜索算法"""

    def setUp(self):
        """设置测试数据"""
        self.distance_matrix = np.array(
            [
                [0.0, 1.41, 2.0, 1.41],
                [1.41, 0.0, 1.41, 2.0],
                [2.0, 1.41, 0.0, 1.41],
                [1.41, 2.0, 1.41, 0.0],
            ]
        )
        self.demands = {1: 0, 2: 10, 3: 15, 4: 12}
        self.capacity = 30
        self.num_vehicles = 2
        self.node_ids = [1, 2, 3, 4]

    def test_tabu_list(self):
        """测试禁忌表功能"""
        ts = TabuSearch(
            distance_matrix=self.distance_matrix,
            demands=self.demands,
            capacity=self.capacity,
            num_vehicles=self.num_vehicles,
            node_ids=self.node_ids,
            tabu_tenure=3,
            max_iterations=10,
        )

        # 测试添加到禁忌表
        move = "test_move"
        ts.add_to_tabu_list(move)
        self.assertTrue(ts.is_tabu(move))

        # 测试禁忌表长度限制
        for i in range(5):
            ts.add_to_tabu_list(f"move_{i}")

        self.assertEqual(len(ts.tabu_list), 3)  # 应该只保留最后3个


def run_integration_test():
    """运行集成测试"""
    print("运行集成测试...")

    # 创建测试数据
    test_coordinates = {
        1: (0, 0),  # 仓库
        2: (1, 1),
        3: (2, 0),
        4: (1, -1),
        5: (0, 2),
    }

    test_demands = {1: 0, 2: 8, 3: 12, 4: 10, 5: 6}

    # 计算距离矩阵
    distance_matrix, node_ids, id_to_index = DistanceCalculator.create_distance_matrix(
        test_coordinates
    )

    print(f"节点数: {len(node_ids)}")
    print(f"距离矩阵大小: {distance_matrix.shape}")

    # 测试遗传算法
    print("\n测试遗传算法...")
    ga = GeneticAlgorithm(
        distance_matrix=distance_matrix,
        demands=test_demands,
        capacity=20,
        num_vehicles=2,
        node_ids=node_ids,
        population_size=10,
        generations=20,
    )

    solution, distance, convergence = ga.solve()
    print(f"遗传算法结果: 距离={distance:.2f}, 路径数={len(solution)}")

    # 测试模拟退火算法
    print("\n测试模拟退火算法...")
    sa = SimulatedAnnealing(
        distance_matrix=distance_matrix,
        demands=test_demands,
        capacity=20,
        num_vehicles=2,
        node_ids=node_ids,
        initial_temp=50,
        final_temp=0.1,
        max_iterations=50,
    )

    solution, distance, convergence = sa.solve()
    print(f"模拟退火算法结果: 距离={distance:.2f}, 路径数={len(solution)}")

    print("\n集成测试完成！")


if __name__ == "__main__":
    # 运行单元测试
    print("运行单元测试...")
    unittest.main(argv=[""], exit=False, verbosity=2)

    print("\n" + "=" * 50)

    # 运行集成测试
    run_integration_test()
