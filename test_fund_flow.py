#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试不同数据源获取资金流向
"""

import requests
import json

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://finance.eastmoney.com/"
}

# 测试1: 东方财富 资金流向API
def test_eastmoney():
    print("=== 测试 东方财富API ===")
    url = "https://query1.finance.10jqka.com.cn/quote/BKHistory/getBigDeal?stockCode=600885&page=1&count=40"
    
    try:
        r = requests.get(url, headers=headers, timeout=10)
        print(f"状态码: {r.status_code}")
        if r.status_code == 200:
            print(r.text[:500])
        return r.status_code == 200 and len(r.text) > 0
    except Exception as e:
        print(f"错误: {e}")
        return False

# 测试2: 新浪财经 资金流向
def test_sina():
    print("\n=== 测试 新浪财经API ===")
    url = "http://stock.finance.sina.com.cn/fundflow/shuika.php?symbol=sh600885&json=1"
    
    try:
        r = requests.get(url, headers=headers, timeout=10)
        print(f"状态码: {r.status_code}")
        if r.status_code == 200:
            print(r.text[:500])
        return r.status_code == 200 and len(r.text) > 0
    except Exception as e:
        print(f"错误: {e}")
        return False

# 测试3: 腾讯财经 资金流向
def test_qq():
    print("\n=== 测试 腾讯财经API ===")
    url = "https://stock.finance.qq.com/inoutflow/inoutflow.php?stock=sh600885&type=day&num=40"
    
    try:
        r = requests.get(url, headers=headers, timeout=10)
        print(f"状态码: {r.status_code}")
        if r.status_code == 200:
            print(r.text[:500])
        return r.status_code == 200 and len(r.text) > 0
    except Exception as e:
        print(f"错误: {e}")
        return False

# 测试4: 另一个东方财富接口
def test_eastmoney2():
    print("\n=== 测试 东方财富资金流向汇总API ===")
    url = "https://api.bk.eastmoney.com/v2/qt/bigdeal?fc=600885,SH&lmt=40"
    
    try:
        r = requests.get(url, headers=headers, timeout=10)
        print(f"状态码: {r.status_code}")
        if r.status_code == 200:
            print(r.text[:800])
        return r.status_code == 200 and len(r.text) > 0
    except Exception as e:
        print(f"错误: {e}")
        return False

# 测试5: 雪球API
def test_xueqiu():
    print("\n=== 测试 雪球API ===")
    url = "https://stock.xueqiu.com/v5/stock/finance/capital/flow.json?symbol=SH600885&type=day&count=40"
    
    headers_xueqiu = headers.copy()
    headers_xueqiu["Referer"] = "https://stock.xueqiu.com/"
    
    try:
        r = requests.get(url, headers=headers_xueqiu, timeout=10)
        print(f"状态码: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            print(json.dumps(data, indent=2, ensure_ascii=False)[:1000])
        return r.status_code == 200 and len(r.text) > 0
    except Exception as e:
        print(f"错误: {e}")
        return False

def main():
    print("开始测试不同数据源获取宏发股份(600885)资金流向...\n")
    
    tests = [
        test_eastmoney,
        test_eastmoney2, 
        test_sina,
        test_qq,
        test_xueqiu
    ]
    
    for test in tests:
        try:
            test()
        except:
            pass
        print("-" * 60)

if __name__ == "__main__":
    main()
