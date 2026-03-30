import akshare as ak
import pandas as pd
from datetime import datetime

def analyze_my_stocks(stock_list):
    print(f"统计时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 60)

    results = []

    # 1. 获取个股资金流向数据 (来自东方财富接口)
    # 该接口返回全市场数据，我们需要筛选出目标股票
    try:
        df_fund_flow = ak.stock_individual_fund_flow_rank(indicator="今日")
    except Exception as e:
        print(f"数据拉取失败: {e}")
        return

    for code, name in stock_list.items():
        # 在全市场排名中匹配个股 (代码需去后缀，如 600885)
        stock_data = df_fund_flow[df_fund_flow['代码'] == code]

        if not stock_data.empty:
            row = stock_data.iloc[0]

            # 提取核心指标
            price = row['最新价']
            pct_change = row['今日涨跌幅']
            main_inflow = row['今日主力净流入-净额'] / 10000  # 换算成万元
            main_ratio = row['今日主力净流入-净占比'] # 百分比

            # 简单逻辑判断
            status = "机构护盘" if main_inflow > 0 and pct_change < 0 else "随波逐流"
            if main_inflow < 0 and pct_change < 0: status = "主力派发"
            if main_inflow > 0 and pct_change > 0: status = "机构抢筹"

            results.append({
                "名称": name,
                "代码": code,
                "现价": price,
                "涨跌幅%": pct_change,
                "主力净流入(万)": round(main_inflow, 2),
                "主力占比%": main_ratio,
                "简评": status
            })

    # 打印简报表格
    final_df = pd.DataFrame(results)
    print(final_df.to_string(index=False))
    print("-" * 60)
    print("提示：主力占比越高，说明机构动作对股价影响越大。")

# 定义你的自选股清单 (Key为代码，Value为名称)
my_stocks = {
    "600885": "宏发股份",
    "601009": "南京银行"
}

if __name__ == "__main__":
    analyze_my_stocks(my_stocks)