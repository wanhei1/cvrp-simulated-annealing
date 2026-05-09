import math
import random
import re
from typing import List, Dict, Tuple
import os
import matplotlib.pyplot as plt

# ############################################################################
# 1. 数据结构与解析 (ShuJuJieGou Yu JieXi)
# ############################################################################


class WentiShili:
    """
    该类用于存储一个CVRP问题的实例数据 (问题实例)。
    它包含了问题的名称、节点数、车辆数、容量限制、
    所有节点坐标 (包括仓库)、以及每个客户的需求量。
    为了方便计算，它还预先计算了所有节点间的距离矩阵。
    """

    def __init__(
        self,
        mingcheng: str,
        jiedian_shu: int,
        cheliang_shu: int,
        rongliang: int,
        zuobiaos: Dict[int, Tuple[int, int]],
        xuqiu_liangs: Dict[int, int],
    ):
        # --- 实例基本信息 ---
        self.mingcheng = mingcheng
        self.jiedian_shu = jiedian_shu
        self.cheliang_shu = cheliang_shu
        self.rongliang = rongliang

        # --- 节点详细信息 ---
        self.suoyou_zuobiaos = zuobiaos  # 保存所有节点的坐标，包括仓库
        self.cangku_zuobiao = zuobiaos[0]
        self.kehu_zuobiaos = {i: zuobiaos[i] for i in range(1, jiedian_shu)}
        self.xuqiu_liangs = xuqiu_liangs

        # --- 预计算的距离矩阵 ---
        self.juli_juzhen = self._jisuan_juli_juzhen(zuobiaos)

    def _jisuan_juli_juzhen(
        self, zuobiaos: Dict[int, Tuple[int, int]]
    ) -> List[List[int]]:
        """
        根据坐标计算所有节点对之间的欧氏距离，并四舍五入到最近的整数 (计算距离矩阵)。
        """
        juzhen = [[0] * self.jiedian_shu for _ in range(self.jiedian_shu)]
        for i in range(self.jiedian_shu):
            for j in range(i, self.jiedian_shu):
                juli = round(
                    math.sqrt(
                        (zuobiaos[i][0] - zuobiaos[j][0]) ** 2
                        + (zuobiaos[i][1] - zuobiaos[j][1]) ** 2
                    )
                )
                juzhen[i][j] = juli
                juzhen[j][i] = juli
        return juzhen


def jiexi_wenti_wenjian(wenjian_lujing: str) -> List[WentiShili]:
    """
    解析标准格式的CVRP数据文件 (解析问题文件)。
    """
    shilis = []
    with open(wenjian_lujing, "r", encoding="utf-8") as f:
        neirong = f.read()

    shili_wenbens = re.split(r"\s*instance\s*\d+\s*", neirong)
    shili_wenbens = [wenben.strip() for wenben in shili_wenbens if wenben.strip()]

    for i, wenben in enumerate(shili_wenbens):
        try:
            hangs = wenben.split("\n")
            # 过滤掉空行和分隔符行
            hangs = [
                hang.strip()
                for hang in hangs
                if hang.strip() and not hang.strip().startswith("+")
            ]

            if len(hangs) < 2:
                continue  # 跳过不完整的实例

            mingcheng = f"instance_{i}"
            jiedian_shu, cheliang_shu = map(int, hangs[0].split())

            # 更安全地解析容量信息
            capacity_match = re.search(r"\d+", hangs[1])
            if capacity_match:
                rongliang = int(capacity_match.group())
            else:
                raise ValueError(f"无法解析容量信息: {hangs[1]}")

            zuobiao_kaishi_suoyin = hangs.index("NODE_COORD_SECTION") + 1
            xuqiu_kaishi_suoyin = hangs.index("DEMAND_SECTION") + 1

            zuobiaos = {}
            for hang in hangs[zuobiao_kaishi_suoyin : xuqiu_kaishi_suoyin - 1]:
                lingjian = hang.split()
                if len(lingjian) >= 3:
                    jiedian_id, x, y = (
                        int(lingjian[0]),
                        int(lingjian[1]),
                        int(lingjian[2]),
                    )
                    zuobiaos[jiedian_id - 1] = (x, y)

            xuqiu_liangs = {}
            for hang in hangs[xuqiu_kaishi_suoyin:]:
                lingjian = hang.split()
                if len(lingjian) >= 2:
                    jiedian_id, xuqiu = int(lingjian[0]), int(lingjian[1])
                    xuqiu_liangs[jiedian_id - 1] = xuqiu

            shili = WentiShili(
                mingcheng, jiedian_shu, cheliang_shu, rongliang, zuobiaos, xuqiu_liangs
            )
            shilis.append(shili)

        except Exception as e:
            print(f"解析实例 {i} 时出错: {e}")
            continue

    return shilis


# ############################################################################
# 2. 模拟退火求解器 (MoniTuihuoQiuJieQi)
# ############################################################################


class MoniTuihuoQiuJieQi:
    """
    使用模拟退火算法求解CVRP问题的求解器 (模拟退火求解器)。
    """

    def __init__(
        self,
        wenti_shili: WentiShili,
        chu_shi_wen_du: float,
        zui_zhong_wen_du: float,
        jiang_wen_xi_shu: float,
        mei_wen_du_diedai_ci_shu: int,
    ):
        self.wenti_shili = wenti_shili
        self.chu_shi_wen_du = chu_shi_wen_du
        self.zui_zhong_wen_du = zui_zhong_wen_du
        self.jiang_wen_xi_shu = jiang_wen_xi_shu
        self.mei_wen_du_diedai_ci_shu = mei_wen_du_diedai_ci_shu
        self.kehus = list(range(1, self.wenti_shili.jiedian_shu))
        self.zui_you_jie = []
        self.zui_you_cheng_ben = float("inf")
        self.chengben_lishi = []  # (*** 新增 ***) 用于记录成本收敛过程

    def jisuan_zong_juli(self, jie: List[int]) -> int:
        """计算给定解的总行驶距离。"""
        zong_juli = 0
        dangqian_lujing = []
        dangqian_zaihe = 0

        for kehu in jie:
            if (
                dangqian_zaihe + self.wenti_shili.xuqiu_liangs[kehu]
                > self.wenti_shili.rongliang
            ):
                lujing_juli = self.wenti_shili.juli_juzhen[0][dangqian_lujing[0]]
                for i in range(len(dangqian_lujing) - 1):
                    lujing_juli += self.wenti_shili.juli_juzhen[dangqian_lujing[i]][
                        dangqian_lujing[i + 1]
                    ]
                lujing_juli += self.wenti_shili.juli_juzhen[dangqian_lujing[-1]][0]
                zong_juli += lujing_juli

                dangqian_lujing = [kehu]
                dangqian_zaihe = self.wenti_shili.xuqiu_liangs[kehu]
            else:
                dangqian_lujing.append(kehu)
                dangqian_zaihe += self.wenti_shili.xuqiu_liangs[kehu]

        if dangqian_lujing:
            lujing_juli = self.wenti_shili.juli_juzhen[0][dangqian_lujing[0]]
            for i in range(len(dangqian_lujing) - 1):
                lujing_juli += self.wenti_shili.juli_juzhen[dangqian_lujing[i]][
                    dangqian_lujing[i + 1]
                ]
            lujing_juli += self.wenti_shili.juli_juzhen[dangqian_lujing[-1]][0]
            zong_juli += lujing_juli

        return zong_juli

    def shengcheng_chu_shi_jie(self) -> List[int]:
        """生成一个随机的初始解。"""
        chu_shi_jie = self.kehus[:]
        random.shuffle(chu_shi_jie)
        return chu_shi_jie

    def shengcheng_linyu_jie(self, jie: List[int]) -> List[int]:
        """从当前解生成一个邻域解。"""
        linyu_jie = jie[:]
        kehu_shu = len(self.kehus)
        if kehu_shu < 2:
            return linyu_jie

        caozuo = random.randint(1, 3)
        i, j = random.sample(range(kehu_shu), 2)

        if caozuo == 1:
            linyu_jie[i], linyu_jie[j] = linyu_jie[j], linyu_jie[i]
        elif caozuo == 2:
            dai_yidong_kehu = linyu_jie.pop(i)
            linyu_jie.insert(j, dai_yidong_kehu)
        else:
            if i > j:
                i, j = j, i
            zi_lujing = linyu_jie[i : j + 1]
            zi_lujing.reverse()
            linyu_jie[i : j + 1] = zi_lujing

        return linyu_jie

    def qiujie(self) -> Tuple[List[int], int, List[float]]:
        """执行模拟退火算法的主循环。"""
        dangqian_jie = self.shengcheng_chu_shi_jie()
        dangqian_cheng_ben = self.jisuan_zong_juli(dangqian_jie)

        self.zui_you_jie = dangqian_jie[:]
        self.zui_you_cheng_ben = dangqian_cheng_ben
        self.chengben_lishi.append(self.zui_you_cheng_ben)  # 记录初始成本

        wen_du = self.chu_shi_wen_du

        while wen_du > self.zui_zhong_wen_du:
            for _ in range(self.mei_wen_du_diedai_ci_shu):
                linyu_jie = self.shengcheng_linyu_jie(dangqian_jie)
                linyu_cheng_ben = self.jisuan_zong_juli(linyu_jie)

                cha_e = linyu_cheng_ben - dangqian_cheng_ben

                if cha_e < 0 or (
                    wen_du > 0 and random.random() < math.exp(-cha_e / wen_du)
                ):
                    dangqian_jie = linyu_jie[:]
                    dangqian_cheng_ben = linyu_cheng_ben

                if dangqian_cheng_ben < self.zui_you_cheng_ben:
                    self.zui_you_jie = dangqian_jie[:]
                    self.zui_you_cheng_ben = dangqian_cheng_ben
                    self.chengben_lishi.append(
                        self.zui_you_cheng_ben
                    )  # (*** 修改 ***) 记录更优成本

            wen_du *= self.jiang_wen_xi_shu

        return self.zui_you_jie, self.zui_you_cheng_ben, self.chengben_lishi

    def geshihua_lujing(self, jie: List[int]) -> List[List[int]]:
        """将最优解序列格式化为多条具体的车辆路径。"""
        lujings = []
        dangqian_lujing = []
        dangqian_zaihe = 0

        for kehu in jie:
            if (
                dangqian_zaihe + self.wenti_shili.xuqiu_liangs[kehu]
                > self.wenti_shili.rongliang
            ):
                # 注意：路径中的节点是0-based索引
                lujing_jiedian = [0] + dangqian_lujing + [0]
                lujings.append(lujing_jiedian)
                dangqian_lujing = [kehu]
                dangqian_zaihe = self.wenti_shili.xuqiu_liangs[kehu]
            else:
                dangqian_lujing.append(kehu)
                dangqian_zaihe += self.wenti_shili.xuqiu_liangs[kehu]

        if dangqian_lujing:
            lujing_jiedian = [0] + dangqian_lujing + [0]
            lujings.append(lujing_jiedian)

        return lujings

    # (*** 新增绘图函数 1 ***)
    def huizhi_bing_baocun_shoulian_tu(self, chengben_lishi, wenjian_jia, wenjian_ming):
        """绘制并保存收敛曲线图。"""
        plt.figure()
        plt.plot(chengben_lishi)
        plt.title("Shoulian")  # 收敛过程
        plt.xlabel("Diedai Cishu")  # 迭代次数 (优化记录)
        plt.ylabel("distance")  # 总成本 (距离)
        plt.grid(True)
        baocun_lujing = os.path.join(wenjian_jia, wenjian_ming)
        plt.savefig(baocun_lujing)
        plt.close()  # 关闭图像，防止在内存中累积

    # (*** 新增绘图函数 2 ***)
    def huizhi_bing_baocun_lujing_tu(self, zui_zhong_lujing, wenjian_jia, wenjian_ming):
        """绘制并保存最终的车辆路径图。"""
        plt.figure(figsize=(10, 10))

        # 绘制客户点
        for jiedian_id, (x, y) in self.wenti_shili.kehu_zuobiaos.items():
            plt.scatter(x, y, c="blue", s=50)
            plt.text(x, y, str(jiedian_id + 1))  # 显示原始文件中的1-based ID

        # 绘制仓库
        cangku_x, cangku_y = self.wenti_shili.cangku_zuobiao
        plt.scatter(cangku_x, cangku_y, c="red", s=150, marker="s", label="Cangku (1)")
        plt.text(cangku_x, cangku_y, "1")

        # 为每条路径绘制不同颜色的路线
        yanse_lie_biao = [
            "green",
            "purple",
            "orange",
            "brown",
            "pink",
            "gray",
            "cyan",
            "magenta",
        ]
        for i, lujing in enumerate(zui_zhong_lujing):
            yanse = yanse_lie_biao[i % len(yanse_lie_biao)]
            for j in range(len(lujing) - 1):
                dian1_id = lujing[j]
                dian2_id = lujing[j + 1]
                x1, y1 = self.wenti_shili.suoyou_zuobiaos[dian1_id]
                x2, y2 = self.wenti_shili.suoyou_zuobiaos[dian2_id]
                plt.arrow(
                    x1,
                    y1,
                    x2 - x1,
                    y2 - y1,
                    color=yanse,
                    head_width=2,
                    length_includes_head=True,
                )

        plt.title("CVRP")  # 车辆路径规划
        plt.xlabel("X")  # X 坐标
        plt.ylabel("Y")  # Y 坐标
        plt.legend()
        plt.grid(True)
        baocun_lujing = os.path.join(wenjian_jia, wenjian_ming)
        plt.savefig(baocun_lujing)
        plt.close()


# ############################################################################
# 3. 主程序入口 (ZhuChengXuRuKou)
# ############################################################################

if __name__ == "__main__":
    CHU_SHI_WEN_DU = 10000.0
    ZUI_ZHONG_WEN_DU = 1e-3
    JIANG_WEN_XI_SHU = 0.98
    MEI_WEN_DU_DIEDAI_CI_SHU = 200
    dai_qiujie_wenjian = "CVRP-test-5.txt"

    # (*** 新增 ***) 创建用于保存图片的文件夹
    shuchu_wenjian_jia = "result"
    if not os.path.exists(shuchu_wenjian_jia):
        os.makedirs(shuchu_wenjian_jia)

    print(f"--- 开始解析文件: {dai_qiujie_wenjian} ---")
    try:
        suoyou_shili = jiexi_wenti_wenjian(dai_qiujie_wenjian)
        print(f"成功解析 {len(suoyou_shili)} 个问题实例。\n")
    except FileNotFoundError:
        print(f"错误: 文件 '{dai_qiujie_wenjian}' 未找到。请确保文件在正确的路径下。")
        exit()
    except Exception as e:
        print(f"解析文件时发生错误: {e}")
        exit()

    for shili in suoyou_shili:
        print("=============================================")
        print(f"正在求解: {shili.mingcheng}")

        qiujieqi = MoniTuihuoQiuJieQi(
            shili,
            CHU_SHI_WEN_DU,
            ZUI_ZHONG_WEN_DU,
            JIANG_WEN_XI_SHU,
            MEI_WEN_DU_DIEDAI_CI_SHU,
        )

        # (*** 修改 ***) 接收求解过程中的成本历史
        zui_you_jie_xu_lie, zhaodao_de_zuiyou_chengben, shoulian_lishi = (
            qiujieqi.qiujie()
        )

        zui_zhong_lujing_jiedian = qiujieqi.geshihua_lujing(zui_you_jie_xu_lie)

        print(f"求解完成！最优总距离: {zhaodao_de_zuiyou_chengben}")

        # 输出详细的最终路径信息
        print(f"使用车辆数: {len(zui_zhong_lujing_jiedian)}")
        print("最终路径详情:")
        for i, lujing in enumerate(zui_zhong_lujing_jiedian):
            # 转换为1-based索引显示（与原始文件保持一致）
            lujing_display = [node + 1 for node in lujing]

            # 计算这条路径的载重
            lujing_zaihe = sum(shili.xuqiu_liangs[node] for node in lujing if node != 0)

            # 计算这条路径的距离
            lujing_juli = 0
            for j in range(len(lujing) - 1):
                lujing_juli += shili.juli_juzhen[lujing[j]][lujing[j + 1]]

            print(f"  车辆 {i + 1}: {lujing_display}")
            print(f"    载重: {lujing_zaihe}/{shili.rongliang}")
            print(f"    距离: {lujing_juli}")
        print()

        # (*** 新增 ***) 调用绘图和保存函数
        shoulian_tu_ming = f"{shili.mingcheng}_收敛图.png"
        qiujieqi.huizhi_bing_baocun_shoulian_tu(
            shoulian_lishi, shuchu_wenjian_jia, shoulian_tu_ming
        )
        print(f"收敛图已保存至: {os.path.join(shuchu_wenjian_jia, shoulian_tu_ming)}")

        lujing_tu_ming = f"{shili.mingcheng}_路径图.png"
        qiujieqi.huizhi_bing_baocun_lujing_tu(
            zui_zhong_lujing_jiedian, shuchu_wenjian_jia, lujing_tu_ming
        )
        print(f"路径图已保存至: {os.path.join(shuchu_wenjian_jia, lujing_tu_ming)}")

        print("=============================================\n")
