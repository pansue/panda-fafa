#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从新浪财经获取宏发股份(600885)近40个交易日历史数据
分析量、价、主力资金流向
"""

import requests
import pandas as pd
import json
import time
from datetime import datetime, timedelta

# 新浪财经API获取历史数据
# 股票代码: 600885 宏发股份 (上海交易所)
def get_sina_stock_history(stock_code="600885", count=40):
    """
    从新浪财经获取股票历史K线数据
    """
    # 新浪财经API接口
    # 格式: http://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData
    # 参数: symbol=sh600885, scale=60 (日线), ma=no, datalen=count
    
    url = "http://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData"
    params = {
        "symbol": f"sh{stock_code}",
        "scale": "240",  # 240分钟 = 日线
        "ma": "no",
        "datalen": count
    }
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.encoding = 'utf-8'
        if response.status_code == 200:
            # 新浪返回的是类似JSON但有多余字符，需要处理
            data_text = response.text.strip()
            # 解析JSON
            data = json.loads(data_text)
            return data
        else:
            print(f"请求失败，状态码: {response.status_code}")
            return None
    except Exception as e:
        print(f"获取数据出错: {e}")
        return None

# 获取主力资金流向数据
def get_sina_fund_flow(stock_code="600885"):
    """
    获取新浪财经主力资金流向数据
    """
    # 资金流向接口
    url = f"http://finance.sina.com.cn/realtime/zhuliliujin/{stock_code}.html"
    
    # 另一个API接口试试
    api_url = f"http://quotes.sina.com.cn/company/api/open_fundflow.php?symbol=sh{stock_code}&days=40"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    try:
        response = requests.get(api_url, headers=headers, timeout=10)
        response.encoding = 'utf-8'
        if response.status_code == 200:
            try:
                data = json.loads(response.text)
                return data
            except:
                print("资金流向解析失败")
                return None
        else:
            print(f"资金流向请求失败，状态码: {response.status_code}")
            return None
    except Exception as e:
        print(f"获取资金流向出错: {e}")
        return None

def process_data(raw_data):
    """
    处理原始数据，转换为DataFrame
    """
    if not raw_data:
        return None
    
    df = pd.DataFrame(raw_data)
    
    # 转换数据类型
    numeric_cols = ['open', 'high', 'low', 'close', 'volume']
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col])
    
    # volume转换为手，再转换为亿
    df['volume_yi'] = df['volume'] / 10000 / 10000  # 转换成亿股(不对，成交量是手，1手=100股)
    df['volume_yi'] = df['volume'] * 100 / 100000000  # 成交量(亿)
    
    # 计算涨跌幅
    df['pct_change'] = df['close'].pct_change() * 100
    
    # 计算换手率需要流通股本，这里简化
    df = df.round(2)
    
    # 按日期排序（新浪返回的是倒序，需要反过来）
    df = df.sort_values('day')
    df = df.reset_index(drop=True)
    
    return df

def format_table(df):
    """
    格式化表格输出
    """
    # 选择需要显示的列
    display_df = df[['day', 'open', 'high', 'low', 'close', 'pct_change', 'volume', 'volume_yi']].copy()
    display_df.columns = ['日期', '开盘', '最高', '最低', '收盘', '涨跌幅%', '成交量(手)', '成交量(亿)']
    
    # 倒序显示，最新在前
    display_df = display_df.iloc[::-1].reset_index(drop=True)
    
    return display_df

def main():
    stock_code = "600885"
    stock_name = "宏发股份"
    days = 40
    
    print(f"正在获取{stock_name}({stock_code})近{days}个交易日的数据...\n")
    
    # 获取K线历史数据
    raw_data = get_sina_stock_history(stock_code, days)
    
    if not raw_data:
        print("获取历史数据失败")
        return
    
    print(f"成功获取 {len(raw_data)} 条数据\n")
    
    # 处理数据
    df = process_data(raw_data)
    
    # 格式化表格
    display_df = format_table(df)
    
    # 输出基本统计信息
    print(f"=== {stock_name} 近{len(display_df)}个交易日数据分析 ===\n")
    
    # 当前价格
    current_price = display_df.iloc[0]['收盘']
    first_price = display_df.iloc[-1]['开盘']
    period_change = (current_price - first_price) / first_price * 100
    
    print(f"当前价格: {current_price:.2f}")
    print(f"区间涨跌幅: {period_change:.2f}%")
    print(f"区间最高: {df['high'].max():.2f}")
    print(f"区间最低: {df['low'].min():.2f}")
    print(f"日均成交量(亿): {display_df['成交量(亿)'].mean():.2f}\n")
    
    # 输出表格
    print("=== 详细交易日数据(最新在前) ===")
    print(display_df.to_string(index=False))
    
    # 保存到CSV
    output_file = f"/home/admin/.openclaw/workspace/{stock_code}_{stock_name}_近{days}日数据.csv"
    df.to_csv(output_file, index=False, encoding='utf-8-sig')
    print(f"\n数据已保存到: {output_file}")
    
    # 尝试获取主力资金流向
    print("\n正在尝试获取主力资金流向数据...")
    fund_data = get_sina_fund_flow(stock_code)
    if fund_data:
        print("成功获取资金流向数据 (需要进一步解析)")
    else:
        print("未能获取主力资金流向数据，新浪API接口可能有变化")

if __name__ == "__main__":
    main()
