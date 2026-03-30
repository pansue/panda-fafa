#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试东方财富最新的主力资金流向接口
"""

import requests
import json
import pandas as pd

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://data.eastmoney.com/"
}

def get_eastmoney_fund_flow(stock_code="600885", market="SH", days=40):
    """
    从东方财富获取主力资金流向历史数据
    """
    print("正在从东方财富获取主力资金流向数据...")
    
    # 东方财富 资金流向API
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
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(json.dumps(data, indent=2, ensure_ascii=False)[:1000])
            return data
        else:
            print(f"请求失败: {response.text[:200]}")
            return None
    except Exception as e:
        print(f"获取数据出错: {e}")
        return None

def get_sina_fund_flow_daily(stock_code="600885"):
    """
    尝试新浪财经获取每日资金流向
    """
    print("\n尝试新浪财经接口...")
    
    url = "https://finance.sina.com.cn/ztjs/"
    headers_sina = headers.copy()
    headers_sina["Referer"] = "https://finance.sina.com.cn/stock/quotes/zjlx/sh600885"
    
    try:
        session = requests.Session()
        # 先访问主页获取cookie
        session.get("https://finance.sina.com.cn", headers=headers_sina, timeout=10)
        
        api_url = f"https://quotes.sina.com.cn/api/openapi.php/MoneyFlow.getStockMoneyFlowOneDay?symbol=sh{stock_code}&callback=sina_"
        
        response = session.get(api_url, headers=headers_sina, timeout=10)
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            print(response.text[:1000])
        return response.status_code == 200
    except Exception as e:
        print(f"错误: {e}")
        return False


if __name__ == "__main__":
    # 测试东方财富
    data = get_eastmoney_fund_flow("600885", "SH", 40)