#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
宏发股份(600885) 历史数据+资金流向分析
从新浪财经获取价格成交量，从东方财富获取主力资金流向
输出近40个交易日完整表格
"""

import requests
import pandas as pd
import json

# 表头
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Referer": "https://data.eastmoney.com/"
}

def get_sina_stock_history(stock_code="600885", count=40):
    """从新浪财经获取历史K线数据"""
    url = "http://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData"
    params = {
        "symbol": f"sh{stock_code}",
        "scale": "240",  # 日线
        "ma": "no",
        "datalen": count
    }
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.encoding = 'utf-8'
        if response.status_code == 200:
            data = json.loads(response.text.strip())
            return data
        else:
            print(f"新浪历史数据请求失败，状态码: {response.status_code}")
            return None
    except Exception as e:
        print(f"获取新浪数据出错: {e}")
        return None

def get_eastmoney_fund_flow(stock_code="600885", market="SH", days=40):
    """从东方财富获取主力资金流向历史数据"""
    url = "https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get"
    
    params = {
        "lmt": str(days),
        "klt": 1,  # 1日线
        "secid": f"{1 if market == 'SH' else 0}.{stock_code}",
        "fields1": "f1,f2,f3,f7",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
        "ut": "b2884a393a59ad6400dd54d62194bf03",
        "_": "1615277777777"
    }
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=15)
        if response.status_code == 200:
            data = response.json()
            if data.get('data') and data['data'].get('klines'):
                return data['data']
            else:
                print("未获取到资金流向数据")
                return None
        else:
            print(f"东方财富资金流向请求失败，状态码: {response.status_code}")
            return None
    except Exception as e:
        print(f"获取东方财富资金流向出错: {e}")
        return None

def process_combined_data(sina_raw, em_fund_data):
    """合并价格数据和资金流向数据"""
    
    # 处理新浪K线数据
    sina_df = pd.DataFrame(sina_raw)
    numeric_cols = ['open', 'high', 'low', 'close', 'volume']
    for col in numeric_cols:
        sina_df[col] = pd.to_numeric(sina_df[col])
    sina_df['pct_change'] = sina_df['close'].pct_change() * 100
    sina_df['volume_yi'] = sina_df['volume'] * 100 / 100000000  # 转成亿
    
    # 处理东方财富资金流向数据
    fund_data = []
    for line in em_fund_data['klines']:
        parts = line.split(',')
        if len(parts) >= 11:
            # 字段说明:
            # f51=日期, f52=主力净流入(元), f53=超大单净流入, f54=大单净流入, 
            # f55=中单净流入, f56=小单净流入, f57=主力净流入占比(%)
            # f58=超大单占比, f59=大单占比, f60=中单占比, f61=小单占比
            fund_data.append({
                'day': parts[0],
                'main_net': float(parts[1]) / 100000000,  # 转换为亿元 (单位: 元 → 亿)
                'super_net': float(parts[2]) / 100000000,
                'big_net': float(parts[3]) / 100000000,
                'mid_net': float(parts[4]) / 100000000,
                'small_net': float(parts[5]) / 100000000,
                'main_pct': float(parts[6]),
                'super_pct': float(parts[7]),
                'big_pct': float(parts[8]),
                'mid_pct': float(parts[9]),
                'small_pct': float(parts[10])
            })
    
    fund_df = pd.DataFrame(fund_data)
    
    # 合并数据 (按日期匹配)
    combined_df = pd.merge(sina_df, fund_df, on='day', how='left')
    combined_df = combined_df.sort_values('day', ascending=False).reset_index(drop=True)
    
    # 保留2位小数
    combined_df = combined_df.round(2)
    
    return combined_df

def print_summary(df, stock_code, stock_name):
    """打印汇总统计信息"""
    print(f"\n{'='*80}")
    print(f"【{stock_name}({stock_code})】近{len(df)}个交易日数据分析")
    print(f"{'='*80}")
    
    current_price = df.iloc[0]['close']
    first_price = df.iloc[-1]['open']
    period_change = (current_price - first_price) / first_price * 100
    
    # 资金统计
    total_main_net = df['main_net'].sum()
    days_main_in = len(df[df['main_net'] > 0])
    days_main_out = len(df[df['main_net'] < 0])
    
    print(f"当前价格: {current_price:.2f}")
    print(f"区间涨跌幅: {period_change:.2f}%")
    print(f"区间最高: {df['high'].max():.2f}")
    print(f"区间最低: {df['low'].min():.2f}")
    print(f"日均成交量(亿): {df['volume_yi'].mean():.2f}")
    print()
    print(f"主力资金累计净流入: {total_main_net:.2f} 亿元")
    print(f"主力资金流入天数: {days_main_in} 天")
    print(f"主力资金流出天数: {days_main_out} 天")
    print(f"平均每日主力净流入: {(total_main_net/len(df)):.2f} 亿元")
    print(f"{'='*80}\n")

def print_table(df):
    """格式化输出表格"""
    display_df = df[[
        'day', 'open', 'high', 'low', 'close', 'pct_change', 
        'volume_yi', 'main_net', 'main_pct', 'super_net', 'big_net', 'small_net'
    ]].copy()
    
    display_df.columns = [
        '日期', '开盘', '最高', '最低', '收盘', '涨跌幅%', 
        '成交量(亿)', '主力净流入(亿)', '主力占比%', '超大单(亿)', '大单(亿)', '小单(亿)'
    ]
    
    # 已经是倒序了，直接输出
    print(display_df.to_string(index=False))
    return display_df

def main():
    stock_code = "600885"
    stock_name = "宏发股份"
    days = 40
    
    print(f"正在获取{stock_name}({stock_code})近{days}个交易日数据...")
    print("1. 获取K线历史数据...")
    
    # 获取新浪历史数据
    sina_raw = get_sina_stock_history(stock_code, days)
    if not sina_raw:
        print("获取历史数据失败")
        return
    
    print(f"   成功获取 {len(sina_raw)} 条K线数据")
    print("2. 获取主力资金流向数据...")
    
    # 获取东方财富资金流向
    fund_data = get_eastmoney_fund_flow(stock_code, "SH", days)
    if not fund_data:
        print("获取资金流向失败")
        return
    
    print(f"   成功获取 {len(fund_data['klines'])} 条资金流向数据")
    
    # 合并处理数据
    print("3. 合并数据并分析...\n")
    combined_df = process_combined_data(sina_raw, fund_data)
    
    # 打印汇总信息
    print_summary(combined_df, stock_code, stock_name)
    
    # 打印详细表格
    print("=== 详细数据(最新在前) ===")
    display_df = print_table(combined_df)
    
    # 保存CSV
    output_file = f"/home/admin/.openclaw/workspace/{stock_code}_{stock_name}_近{days}日_价格资金分析.csv"
    combined_df.to_csv(output_file, index=False, encoding='utf-8-sig')
    print(f"\n\n完整数据已保存到: {output_file}")
    
    # 简单分析结论
    print("\n=== 简要结论 ===")
    total_main = combined_df['main_net'].sum()
    if total_main > 0:
        print(f"- 近{days}个交易日主力资金累计净流入 {total_main:.2f} 亿元，整体呈现资金流入")
    else:
        print(f"- 近{days}个交易日主力资金累计净流出 {abs(total_main):.2f} 亿元，整体呈现资金流出")
    
    latest_5 = combined_df.head(5)
    latest_5_total = latest_5['main_net'].sum()
    print(f"- 最近5个交易日主力资金累计: {'净流入 ' if latest_5_total>0 else '净流出 '}{abs(latest_5_total):.2f} 亿元")

if __name__ == "__main__":
    main()
