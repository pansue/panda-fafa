import requests
import pandas as pd
import json
import os


# ==================== 配置模块 ====================
class Config:
    """配置类"""
    WATCHLIST_PATH = "watchlist.json"
    DAYS = 10  # 拉取最近交易日数
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    API_URL = "https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get"


# ==================== 数据处理模块 ====================
def load_watchlist():
    """从JSON文件加载watchlist"""
    if not os.path.exists(Config.WATCHLIST_PATH):
        print(f"未找到watchlist配置文件: {Config.WATCHLIST_PATH}")
        return []

    with open(Config.WATCHLIST_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def format_number(value):
    """格式化金额，转换为万/亿单位"""
    if pd.isna(value) or value == 0:
        return "0"

    abs_value = abs(value)
    if abs_value >= 1e8:
        return f"{value/1e8:.2f}亿"
    elif abs_value >= 1e4:
        return f"{value/1e4:.2f}万"
    else:
        return f"{value:.2f}"


# ==================== 数据获取模块 ====================
def get_stock_flow(stock_info, days=Config.DAYS):
    """
    拉取单只股票的资金流向数据

    Args:
        stock_info: 股票信息字典 {"code": "600487", "name": "亨通光电", "secid": "1.600487"}
        days: 拉取天数

    Returns:
        DataFrame: 股票资金流向数据
    """
    params = {
        "lmt": days,
        "klt": "101",
        "fields1": "f1,f2,f3,f5,f6",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63",
        "ut": "b2884a393a59ad64002292a3e90d46a5",
        "secid": stock_info["secid"]
    }

    try:
        resp = requests.get(Config.API_URL, params=params, headers=Config.HEADERS, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        if not data.get("data") or not data["data"].get("klines"):
            return pd.DataFrame()

        flow_list = []
        for line in data["data"]["klines"]:
            fields = line.split(",")
            flow_list.append({
                "股票名称": stock_info["name"],
                "股票代码": stock_info["code"],
                "日期": fields[0],
                "主力净流入": float(fields[1]),
                "小单净流入": float(fields[2]),
                "中单净流入": float(fields[3]),
                "大单净流入": float(fields[4]),
                "超大单净流入": float(fields[5]),
                "主力净占比": float(fields[6]),
                "收盘价": float(fields[11]),
                "涨跌幅": float(fields[12]),
            })
        return pd.DataFrame(flow_list)
    except Exception as e:
        print(f"拉取{stock_info['name']}({stock_info['code']})失败: {str(e)}")
        return pd.DataFrame()


def fetch_all_stocks(watch_list):
    """
    批量获取所有股票的资金流向数据

    Args:
        watch_list: 股票列表

    Returns:
        DataFrame: 所有股票的合并数据
    """
    all_data = []
    for stock in watch_list:
        stock_df = get_stock_flow(stock)
        if not stock_df.empty:
            all_data.append(stock_df)

    if all_data:
        return pd.concat(all_data, ignore_index=True)
    return pd.DataFrame()


# ==================== 数据分析模块 ====================
def filter_large_main_flow(df, threshold=1e8):
    """
    筛选主力净流入大于指定金额的股票

    Args:
        df: 股票数据DataFrame
        threshold: 阈值（默认1亿元）

    Returns:
        DataFrame: 筛选后的数据
    """
    return df[df["主力净流入"] > threshold].copy()


def group_by_stock(df):
    """
    按股票分组统计

    Args:
        df: 股票数据DataFrame

    Returns:
        DataFrame: 按股票分组的统计结果
    """
    return df.groupby(["股票代码", "股票名称"]).agg({
        "主力净流入": "sum",
        "收盘价": "last"
    }).reset_index()


# ==================== 信号分析模块 ====================
def signal(stock_df, threshold=1e8):
    """
    分析股票资金流向信号

    如果主力净流入 > 指定阈值，返回股票信号信息

    Args:
        stock_df: 单只股票的资金流向DataFrame
        threshold: 阈值（默认1亿元）

    Returns:
        dict: 信号信息，如果不符合条件返回None
    """
    if stock_df.empty:
        return None

    # 计算最近10日主力净流入合计
    total_flow = stock_df["主力净流入"].sum()

    # 判断是否符合条件
    if total_flow > threshold:
        return {
            "股票名称": stock_df["股票名称"].iloc[0],
            "股票代码": stock_df["股票代码"].iloc[0],
            "主力净流入": total_flow,
            "主力净流入_格式化": format_number(total_flow),
            "最新收盘价": float(stock_df["收盘价"].iloc[-1])
        }

    return None


def analyze_signals(all_df, threshold=1e8):
    """
    分析所有股票的信号

    Args:
        all_df: 所有股票的数据DataFrame
        threshold: 阈值（默认1亿元）

    Returns:
        list: 信号列表
    """
    if all_df.empty:
        return []

    signals = []

    # 按股票分组
    grouped = all_df.groupby(["股票代码", "股票名称"])

    for (code, name), group in grouped:
        signal_info = signal(group, threshold)
        if signal_info:
            signals.append(signal_info)

    return signals


def display_signals_json(signals):
    """
    以JSON格式显示信号

    Args:
        signals: 信号列表
    """
    print(f"\n{'='*60}")
    print("信号分析结果（JSON格式）")
    print('='*60)

    if not signals:
        print("[]  # 没有符合条件的股票")
    else:
        # 输出格式化的JSON
        json_output = json.dumps(signals, ensure_ascii=False, indent=2)
        print(json_output)


# ==================== 输出模块 ====================
def display_table(df):
    """
    按照表格格式显示数据

    Args:
        df: 股票数据DataFrame
    """
    if df.empty:
        print("没有数据可显示")
        return

    display_df = pd.DataFrame({
        "股票名称": df["股票名称"],
        "股票代码": df["股票代码"],
        "日期": df["日期"],
        "收盘价": df["收盘价"].apply(lambda x: f"{x:.2f}"),
        "涨跌幅": df["涨跌幅"].apply(lambda x: f"{x:.2f}%"),
        "主力净流入": df["主力净流入"].apply(format_number),
        "超大单净流入": df["超大单净流入"].apply(format_number),
        "中单净流入": df["中单净流入"].apply(format_number),
        "小单净流入": df["小单净流入"].apply(format_number),
    })

    print(display_df.to_markdown(index=False))


def display_large_flow_stocks(df, threshold=1e8):
    """
    显示主力净流入大于指定金额的股票列表

    Args:
        df: 股票数据DataFrame
        threshold: 阈值（默认1亿元）
    """
    large_flow_df = filter_large_main_flow(df, threshold)

    if large_flow_df.empty:
        print(f"没有主力净流入大于 {threshold/1e8:.0f} 亿元的股票")
        return

    print(f"\n{'='*60}")
    print(f"主力净流入 > {threshold/1e8:.0f} 亿元的股票")
    print('='*60)

    # 按股票分组，统计最近交易日的流入情况
    grouped = group_by_stock(large_flow_df)

    for _, row in grouped.iterrows():
        code = row["股票代码"]
        name = row["股票名称"]
        total_flow = row["主力净流入"]
        close_price = row["收盘价"]

        print(f"\n【{name}({code})】")
        print(f"  最近10日主力净流入合计: {format_number(total_flow)}")
        print(f"  最新收盘价: {close_price:.2f}")

        # 显示符合条件的交易日
        stock_days = large_flow_df[
            (large_flow_df["股票代码"] == code) &
            (large_flow_df["主力净流入"] > threshold)
        ].sort_values("日期", ascending=False)

        for _, day in stock_days.head(5).iterrows():
            print(f"    {day['日期']}: {format_number(day['主力净流入'])} ({day['涨跌幅']:.2f}%)")


# ==================== 主程序 ====================
def main():
    """主函数"""
    # 1. 加载配置
    watch_list = load_watchlist()
    if not watch_list:
        print("watchlist为空，请检查配置文件")
        return

    print(f"正在查询 {len(watch_list)} 只股票的数据...")

    # 2. 获取数据
    all_df = fetch_all_stocks(watch_list)
    if all_df.empty:
        print("未获取到任何数据")
        return

    # 3. 显示完整数据
    print("\n" + "="*80)
    print("所有股票数据")
    print("="*80)
    display_table(all_df)

    # 4. 新功能：显示主力净流入 > 1亿元的股票
    display_large_flow_stocks(all_df, threshold=1e8)

    # 5. 信号分析：输出JSON格式
    signals = analyze_signals(all_df, threshold=1e8)
    display_signals_json(signals)


if __name__ == "__main__":
    main()
