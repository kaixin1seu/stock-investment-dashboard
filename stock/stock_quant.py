from src.spider.stock_spider import StockSpider
from src.processing.data_processor import DataProcessor
from src.visualization.stock_visualizer import StockVisualizer
from src.model.stock_model import StockModel

class StockQuant:
    def __init__(self):
        self.spider = StockSpider()
        self.processor = DataProcessor()
        self.visualizer = StockVisualizer()
        self.model = StockModel()
    
    def run(self):
        """
        运行主程序
        """
        print("=" * 50)
        print("欢迎使用股票量化投资工具")
        print("=" * 50)
        
        while True:
            print("\n请选择要执行的功能：")
            print("1. 获取股票数据")
            print("2. 数据清洗和处理")
            print("3. 数据可视化")
            print("4. 模型训练和拟合")
            print("5. 执行完整流程")
            print("0. 退出")
            
            choice = input("\n请输入您的选择（0-5）：")
            
            if choice == '0':
                print("感谢使用股票量化投资工具，再见！")
                break
            elif choice == '1':
                self.get_stock_data()
            elif choice == '2':
                self.process_data()
            elif choice == '3':
                self.visualize_data()
            elif choice == '4':
                self.train_model()
            elif choice == '5':
                self.run_full_process()
            else:
                print("无效的选择，请重新输入！")
    
    def get_stock_data(self):
        """
        获取股票数据
        """
        print("\n=" * 50)
        print("获取股票数据")
        print("=" * 50)
        
        symbol = input("请输入股票代码（如'600000'）：")
        start_date = input("请输入开始日期（格式'YYYY-MM-DD'，回车默认最近一年）：")
        end_date = input("请输入结束日期（格式'YYYY-MM-DD'，回车默认当前日期）：")
        
        # 处理输入
        start_date = start_date if start_date.strip() else None
        end_date = end_date if end_date.strip() else None
        
        # 获取数据
        self.spider.get_stock_data(symbol, start_date, end_date)
    
    def process_data(self):
        """
        数据清洗和处理
        """
        print("\n=" * 50)
        print("数据清洗和处理")
        print("=" * 50)
        
        symbol = input("请输入股票代码（如'600000'）：")
        
        # 处理数据
        self.processor.process_data(symbol)
    
    def visualize_data(self):
        """
        数据可视化
        """
        print("\n=" * 50)
        print("数据可视化")
        print("=" * 50)
        
        symbol = input("请输入股票代码（如'600000'）：")
        
        # 可视化数据
        self.visualizer.visualize_all(symbol)
    
    def train_model(self):
        """
        模型训练和拟合
        """
        print("\n=" * 50)
        print("模型训练和拟合")
        print("=" * 50)
        
        symbol = input("请输入股票代码（如'600000'）：")
        
        print("\n请选择模型类型：")
        print("1. 线性回归")
        print("2. 随机森林")
        print("3. 支持向量回归")
        
        model_choice = input("请输入模型类型选择（1-3）：")
        
        model_type_map = {
            '1': 'linear',
            '2': 'random_forest',
            '3': 'svr'
        }
        
        model_type = model_type_map.get(model_choice, 'linear')
        
        look_back = input("请输入回看周期（默认1天）：")
        look_back = int(look_back) if look_back.strip() else 1
        
        # 训练模型
        self.model.train_and_evaluate(symbol, model_type=model_type, look_back=look_back)
    
    def run_full_process(self):
        """
        执行完整流程
        """
        print("\n=" * 50)
        print("执行完整流程")
        print("=" * 50)
        
        symbol = input("请输入股票代码（如'600000'）：")
        
        print("\n1. 正在获取股票数据...")
        self.spider.get_stock_data(symbol)
        
        print("\n2. 正在进行数据清洗和处理...")
        self.processor.process_data(symbol)
        
        print("\n3. 正在进行数据可视化...")
        self.visualizer.visualize_all(symbol)
        
        print("\n4. 正在进行模型训练和拟合...")
        self.model.train_and_evaluate(symbol, model_type='linear', look_back=1)
        
        print("\n完整流程执行完成！")

if __name__ == "__main__":
    stock_quant = StockQuant()
    stock_quant.run()
