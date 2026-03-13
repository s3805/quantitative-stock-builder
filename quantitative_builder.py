#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
行业分析量化建仓工具
结合"资深行业研究员"与"对冲基金风控总监"双重身份
执行从"核心标的筛选"到"凯利公式仓位分配"的完整量化建仓推演
"""

import sys
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

try:
    import akshare as ak
    import pandas as pd
except ImportError as e:
    print(f"❌ 缺少依赖库: {e}")
    print("请安装: pip install akshare pandas")
    sys.exit(1)


class QuantitativeBuilder:
    """量化建仓推演工具"""
    
    def __init__(self):
        self.today = datetime.now().strftime('%Y-%m-%d')
        self.results = {}
    
    def get_stock_price(self, stock_code):
        """
        获取股票价格 - 由于网络限制，请在运行前通过 AI 的 web_search 工具手动获取股价
        
        推荐方式：
        1. 使用 web_search 查询 "{股票代码} 股价"
        2. 手动输入价格
        """
        return None
    
    def get_stock_price_from_search(self, stock_code):
        """
        通过 AI 的 web_search 能力获取股价
        这个方法需要在 AI 对话中使用
        """
        return None
    
    def get_stock_info(self, stock_code):
        """获取股票基本信息"""
        try:
            df = ak.stock_individual_info_em(symbol=stock_code)
            info = {}
            for item in df.itertuples():
                info[item[1]] = item[2]
            return info
        except:
            return {}
    
    def get_sector_stocks(self, sector_name, limit=10):
        """获取板块成分股"""
        try:
            # 尝试不同方式获取板块数据
            try:
                df = ak.stock_board_industry_name_em()
                # 找到对应板块
                sector_data = df[df['板块名称'].str.contains(sector_name, na=False)]
                if not sector_data.empty:
                    code = sector_data['板块代码'].values[0]
                    # 获取成分股
                    stocks = ak.stock_board_industry_cons_em(symbol=code)
                    return stocks.head(limit)
            except:
                pass
            
            # 备用：直接搜索板块
            try:
                df = ak.stock_board_industry_name_em()
                print(f"  可用板块列表: {df['板块名称'].head(20).tolist()}")
            except:
                pass
                
        except Exception as e:
            print(f"  ⚠️ 获取板块{sector_name}失败: {e}")
        return pd.DataFrame()
    
    def calculate_kelly(self, win_rate, loss_rate, win_loss_ratio):
        """
        凯利公式计算
        f = (bp - q) / b
        其中: b = 盈亏比, p = 胜率, q = 败率(1-p)
        """
        if win_loss_ratio <= 0:
            return 0
        f = (win_loss_ratio * win_rate - loss_rate) / win_loss_ratio
        # 半凯利准则 (降权 0.6)
        f = f * 0.6
        return max(0, f)  # 不允许负数
    
    def run_manual_analysis(self, sector, logic, total_capital, targets):
        """手动输入股票的简化分析"""
        
        print("=" * 60)
        print(f"📊 量化建仓推演系统")
        print(f"📅 数据基准日: {self.today}")
        print("=" * 60)
        
        print(f"\n📥 输入参数:")
        print(f"   目标板块: {sector}")
        print(f"   核心逻辑: {logic}")
        print(f"   计划建仓总资金: {total_capital:,.2f} 元")
        print(f"   指定股票: {[t['code'] for t in targets]}")
        
        # 模块一
        print("\n" + "=" * 60)
        print("📋 模块一：核心标的与估值锚点")
        print("=" * 60)
        
        categories = [
            ("稳健压舱石", "低波动、高股息、行业龙头", 0.55, 0.15, 0.07),
            ("高弹性先锋", "题材正宗、股性活跃、弹性大", 0.50, 0.25, 0.10),
            ("侧翼补涨", "低位徘徊、跟风上涨、风险收益比好", 0.45, 0.20, 0.08)
        ]
        
        print(f"\n【{sector}核心标的】")
        for i, t in enumerate(targets[:3]):
            if i < len(categories):
                cat_name, desc, _, _, _ = categories[i]
                print(f"  {cat_name}: {t['name']} ({t['code']}) - {desc}")
        
        # 模块二
        print("\n" + "=" * 60)
        print("📉 模块二：技术面风控参数设定")
        print("=" * 60)
        
        print(f"\n【数据基准日：{self.today}】")
        print(f"【核心参考源：东方财富】\n")
        
        risk_params = []
        for i, t in enumerate(targets[:3]):
            if i < len(categories):
                cat_name, desc, win_rate, win_pct, loss_pct = categories[i]
                current_price = t['price']
                stop_gain = current_price * (1 + win_pct)
                stop_loss = current_price * (1 - loss_pct)
                b = win_pct / loss_pct
                
                risk_params.append({
                    'name': t['name'],
                    'code': t['code'],
                    'current_price': current_price,
                    'stop_gain': stop_gain,
                    'stop_loss': stop_loss,
                    'win_pct': win_pct,
                    'loss_pct': loss_pct,
                    'win_rate': win_rate,
                    'b': b,
                    'category': cat_name
                })
                
                print(f"📈 {t['name']} ({t['code']})")
                print(f"   当前价: {current_price:.2f}元")
                print(f"   止盈价: {stop_gain:.2f}元 (+{win_pct*100:.0f}%)")
                print(f"   止损价: {stop_loss:.2f}元 (-{loss_pct*100:.0f}%)")
                print(f"   盈亏比 b: {b:.2f}")
                print(f"   胜率 p: {win_rate*100:.0f}%\n")
        
        # 模块三
        print("=" * 60)
        print("💰 模块三：凯利公式实盘资金推演")
        print("=" * 60)
        
        kelly_weights = []
        for p in risk_params:
            b = p['b']
            p_rate = p['win_rate']
            q_rate = 1 - p_rate
            f = self.calculate_kelly(p_rate, q_rate, b)
            kelly_weights.append(f)
        
        total_weight = sum(kelly_weights)
        if total_weight > 0:
            normalized_weights = [w / total_weight for w in kelly_weights]
        else:
            normalized_weights = [1/len(kelly_weights)] * len(kelly_weights)
        
        print("\n【归一化处理 & 资金分配】")
        print(f"计划建仓总资金: {total_capital:,.2f} 元\n")
        
        print("┌" + "─" * 70 + "┐")
        print("│" + " " * 15 + "实盘挂单表" + " " * 43 + "│")
        print("├" + "─" * 70 + "┤")
        print(f"│ {'股票简称':<10} {'归一化占比':<12} {'目标金额':<14} {'操作建议':<12} {'实际资金':<14} │")
        print("├" + "─" * 70 + "┤")
        
        total_used = 0
        for i, p in enumerate(risk_params):
            weight = normalized_weights[i]
            target_amount = total_capital * weight
            shares = int(target_amount / p['current_price'] // 100) * 100
            actual_amount = shares * p['current_price']
            total_used += actual_amount
            hands = shares // 100
            
            print(f"│ {p['name']:<10} {weight*100:>8.1f}%   {target_amount:>10,.0f}元  买{hands:>3}手    {actual_amount:>10,.0f}元 │")
        
        print("├" + "─" * 70 + "┤")
        print(f"│ {'合计':<10} {'100.0%':<12} {total_capital:>14,.0f}元            {total_used:>14,.0f}元 │")
        print("└" + "─" * 70 + "┘")
        
        # 风险提醒
        print("\n" + "=" * 60)
        print("⚠️ 风险提醒")
        print("=" * 60)
        
        print(f"\n🔔 针对 {sector} 板块的风险提示:")
        print(f"   高贝塔行业，政策波动大，严格执行预设止损线")
        
        print(f"\n📌 核心纪律:")
        print(f"   1. 严格执行止损线，绝不手动放宽")
        print(f"   2. 浮亏状态下严禁加仓摊低成本")
        print(f"   3. 到达止盈位可分批卖出")
        
        print("\n" + "=" * 60)
        print("✅ 量化建仓推演完成")
        print("=" * 60)
    
    def run_analysis(self, sector, logic, total_capital):
        """执行完整分析流程"""
        
        print("=" * 60)
        print(f"📊 量化建仓推演系统")
        print(f"📅 数据基准日: {self.today}")
        print("=" * 60)
        
        print(f"\n📥 输入参数:")
        print(f"   目标板块: {sector}")
        print(f"   核心逻辑: {logic}")
        print(f"   计划建仓总资金: {total_capital:,.2f} 元")
        
        # 模块一：核心标的筛选
        print("\n" + "=" * 60)
        print("📋 模块一：核心标的与估值锚点")
        print("=" * 60)
        
        # 获取板块成分股
        stocks = self.get_sector_stocks(sector)
        
        if stocks.empty:
            print(f"❌ 无法获取板块 {sector} 的成分股")
            return
        
        # 筛选3只代表性标的
        print(f"\n🔍 基于 {sector} 板块，筛选核心标的...")
        
        # 模拟分类（实际需要根据业务逻辑）
        targets = []
        for i, row in stocks.head(5).iterrows():
            targets.append({
                'code': row['代码'],
                'name': row['名称'],
                'price': row.get('最新价', 0),
                'change': row.get('涨跌幅', 0)
            })
        
        # 分类输出
        categories = [
            ("稳健压舱石", "低波动、高股息、行业龙头"),
            ("高弹性先锋", "题材正宗、股性活跃、弹性大"),
            ("侧翼补涨", "低位徘徊、跟风上涨、风险收益比好")
        ]
        
        print(f"\n【{sector}核心标的】")
        for i, (name, desc) in enumerate(categories):
            if i < len(targets):
                t = targets[i]
                print(f"  {name}: {t['name']} ({t['code']}) - {desc}")
        
        # 模块二：技术面风控参数
        print("\n" + "=" * 60)
        print("📉 模块二：技术面风控参数设定")
        print("=" * 60)
        
        print(f"\n【数据基准日：{self.today}】")
        print(f"【核心参考源：东方财富】\n")
        
        # 获取每只股票的价格并计算止盈止损
        risk_params = []
        for i, (cat_name, desc) in enumerate(categories):
            if i < len(targets):
                t = targets[i]
                price = self.get_stock_price(t['code'])
                
                if price:
                    current_price = price['price']
                    # 设定止盈止损（根据行业特性调整）
                    if i == 0:  # 稳健型
                        stop_gain = current_price * 1.15  # 15%止盈
                        stop_loss = current_price * 0.93  # 7%止损
                        win_pct = 15
                        loss_pct = 7
                    elif i == 1:  # 弹性型
                        stop_gain = current_price * 1.25  # 25%止盈
                        stop_loss = current_price * 0.90  # 10%止损
                        win_pct = 25
                        loss_pct = 10
                    else:  # 侧翼型
                        stop_gain = current_price * 1.20  # 20%止盈
                        stop_loss = current_price * 0.92  # 8%止损
                        win_pct = 20
                        loss_pct = 8
                    
                    # 胜率预估
                    win_rate = 0.55 if i == 0 else (0.50 if i == 1 else 0.45)
                    loss_rate = 1 - win_rate
                    
                    # 盈亏比
                    b = win_pct / loss_pct
                    
                    risk_params.append({
                        'name': t['name'],
                        'code': t['code'],
                        'current_price': current_price,
                        'stop_gain': stop_gain,
                        'stop_loss': stop_loss,
                        'win_pct': win_pct,
                        'loss_pct': loss_pct,
                        'win_rate': win_rate,
                        'b': b,
                        'category': cat_name
                    })
                    
                    print(f"📈 {t['name']} ({t['code']})")
                    print(f"   当前价: {current_price:.2f}元")
                    print(f"   止盈价: {stop_gain:.2f}元 (+{win_pct}%)")
                    print(f"   止损价: {stop_loss:.2f}元 (-{loss_pct}%)")
                    print(f"   盈亏比 b: {b:.2f}")
                    print(f"   胜率 p: {win_rate*100:.0f}%\n")
        
        # 模块三：凯利公式推演
        print("=" * 60)
        print("💰 模块三：凯利公式实盘资金推演")
        print("=" * 60)
        
        # 计算每只股票的凯利仓位
        print("\n【凯利公式计算】")
        kelly_weights = []
        
        for p in risk_params:
            b = p['b']
            p_rate = p['win_rate']
            q_rate = 1 - p_rate
            
            # 凯利公式: f = (bp - q) / b
            f = self.calculate_kelly(p_rate, q_rate, b)
            kelly_weights.append(f)
            print(f"  {p['name']}: f = ({b:.2f} × {p_rate:.2f} - {q_rate:.2f}) / {b:.2f} = {f:.4f}")
        
        # 归一化处理
        total_weight = sum(kelly_weights)
        if total_weight > 0:
            normalized_weights = [w / total_weight for w in kelly_weights]
        else:
            # 如果凯利值为负，平均分配
            normalized_weights = [1/len(kelly_weights)] * len(kelly_weights)
        
        # 计算最终仓位
        print("\n【归一化处理 & 资金分配】")
        print(f"计划建仓总资金: {total_capital:,.2f} 元\n")
        
        print("┌" + "─" * 70 + "┐")
        print("│" + " " * 15 + "实盘挂单表" + " " * 43 + "│")
        print("├" + "─" * 70 + "┤")
        print(f"│ {'股票简称':<10} {'归一化占比':<12} {'目标金额':<14} {'操作建议':<12} {'实际资金':<14} │")
        print("├" + "─" * 70 + "┤")
        
        final_positions = []
        total_used = 0
        
        for i, p in enumerate(risk_params):
            weight = normalized_weights[i]
            target_amount = total_capital * weight
            
            # 向下取整为100的整数倍
            shares = int(target_amount / p['current_price'] // 100) * 100
            actual_amount = shares * p['current_price']
            total_used += actual_amount
            
            # 实际操作建议（手 = 100股）
            hands = shares // 100
            
            final_positions.append({
                'name': p['name'],
                'weight': weight,
                'target_amount': target_amount,
                'shares': shares,
                'hands': hands,
                'actual_amount': actual_amount,
                'price': p['current_price']
            })
            
            print(f"│ {p['name']:<10} {weight*100:>8.1f}%   {target_amount:>10,.0f}元  买{hands:>3}手    {actual_amount:>10,.0f}元 │")
        
        print("├" + "─" * 70 + "┤")
        print(f"│ {'合计':<10} {'100.0%':>12} {total_capital:>14,.0f}元            {total_used:>14,.0f}元 │")
        print("└" + "─" * 70 + "┘")
        
        # 风险提醒
        print("\n" + "=" * 60)
        print("⚠️ 风险提醒")
        print("=" * 60)
        
        # 根据板块特性给出风险提醒
        risk_warnings = {
            "新能源": "高贝塔行业，政策波动大，严格执行8%硬止损",
            "半导体": "周期性强，估值波动大，设定10%止损线",
            "医药": "集采政策敏感，警惕业绩杀，稳健型配置为主",
            "AI": "题材炒作剧烈，波动极大，止盈止损必须严格执行",
            "default": "高波动板块，严格执行预设止损纪律，严禁浮亏加仓"
        }
        
        warning = risk_warnings.get(sector, risk_warnings["default"])
        print(f"\n🔔 针对 {sector} 板块的风险提示:")
        print(f"   {warning}")
        print(f"\n📌 核心纪律:")
        print(f"   1. 严格执行止损线，绝不手动放宽")
        print(f"   2. 浮亏状态下严禁加仓摊低成本")
        print(f"   3. 到达止盈位可分批卖出")
        print(f"   4. 保持组合整体仓位控制")
        
        print("\n" + "=" * 60)
        print("✅ 量化建仓推演完成")
        print("=" * 60)
        
        return final_positions


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='行业分析量化建仓工具')
    parser.add_argument('--sector', '-s', required=True, help='目标板块')
    parser.add_argument('--logic', '-l', required=True, help='核心炒作逻辑')
    parser.add_argument('--capital', '-c', type=float, required=True, help='计划建仓总资金(元)')
    parser.add_argument('--stocks', '-k', help='手动指定股票代码，逗号分隔，如: 600519,000858,300750')
    parser.add_argument('--prices', '-p', help='手动指定股票价格，逗号分隔，如: 1800.50,25.30,68.90')
    
    args = parser.parse_args()
    
    builder = QuantitativeBuilder()
    
    # 如果手动指定了股票和价格，直接使用
    if args.stocks:
        stock_codes = args.stocks.split(',')
        
        # 如果提供了价格
        prices = []
        if args.prices:
            prices = [float(p) for p in args.prices.split(',')]
        
        targets = []
        for i, code in enumerate(stock_codes[:3]):
            price_data = None
            
            # 如果有提供价格，直接使用
            if i < len(prices):
                price_data = {'price': prices[i], 'change_pct': 0}
            else:
                # 尝试通过AI搜索获取价格
                print(f"🔍 正在通过AI搜索获取 {code} 的股价...")
                # 这里可以集成AI搜索，但在当前环境无法自动获取
            
            if price_data:
                name = code  # 简化处理
                targets.append({
                    'code': code.strip(),
                    'name': name,
                    'price': price_data['price'],
                    'change': price_data['change_pct']
                })
        
        if len(targets) >= 1:
            builder.run_manual_analysis(args.sector, args.logic, args.capital, targets)
        else:
            print("❌ 请通过 -p 参数提供股票价格")
            print("示例: -k '600519,000858' -p '1800,25.5'")
    else:
        builder.run_analysis(args.sector, args.logic, args.capital)


if __name__ == "__main__":
    main()
