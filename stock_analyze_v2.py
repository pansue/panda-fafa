# -*- coding: utf-8 -*-
"""
股票行情监控 - 使用腾讯财经接口（免费无需Token）
"""
import requests
import pandas as pd
from datetime import datetime


def get_stock_tencent(stock_code):
    """从腾讯财经获取股票数据"""
    if stock_code.startswith('6'):
        symbol = f"sh{stock_code}"
    else:
        symbol = f"sz{stock_code}"
    
    url = f"https://qt.gtimg.cn/q={symbol}"
    
    try:
        resp = requests.get(url, timeout=10)
        content = resp.text
        
        # 解析: v_sh600885="1~宏发股份~600885~..."
        if '~' in content:
            # 去掉前面多余部分
            parts = content.split('~')
            # 从索引3开始是正常数据
            data = parts[3:]
            
            return {
                'name': data[0],            # 股票名称
                'price': float(data[0]) if data[0] else 0,   # 当前价格
                'change': float(data[1]) if data[1] else 0,  # 涨跌额
                'change_pct': float(data[2]) if data[2] else 0, # 涨跌幅%
                'volume': int(data[3]) if data[3] else 0,    # 成交量(手)
                'amount': float(data[4])/100000000 if data[4] else 0, # 成交额(亿元)
            }
    except Exception as e:
        print(f"获取 {stock_code} 数据失败: {e}")
    return None


def analyze_my_stocks(stock_list):
    print(f"📊 股票行情监控系统 使用腾讯财经免费接口")
    print(f"统计时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 60)
    
    results = []
    
    for code, name in stock_list.items():
        quote = get_stock_tencent(code)
        
        if quote and quote['price'] > 0:
            change_pct = quote['change_pct']
            price = quote['price']
            
            # 判断状态
            if change_pct > 5:
                status = "🚀 强势涨停"
            elif change_pct > 2:
                status = "📈 机构抢筹"
            elif change_pct > 0:
                status = "↗️ 稳步上涨"
            elif change_pct > -2:
                status = "↘️ 小幅下跌"
            elif change_pct > -5:
                status = "📉 主力派发"
            else:
                status = "💔 跌跌不休"
            
            results.append({
                "名称": name,
                "代码": code,
                "现价": price,
                "涨跌幅%": change_pct,
                "简评": status
            })
            print(f"✅ {name}({code}): {price}元 ({change_pct:+.2f}%)")
        else:
            print(f"❌ {name}({code}): 获取数据失败")
    
    if results:
        print("\n" + "=" * 60)
        final_df = pd.DataFrame(results)
        print(final_df.to_string(index=False))
        print("-" * 60)
        print("💡 提示：主力资金数据需付费接口")
    else:
        print("\n⚠️ 未能获取任何数据")


# 自选股清单
my_stocks = {
    "600885": "宏发股份",
    "601009": "南京银行"
}

if __name__ == "__main__":
    analyze_my_stocks(my_stocks)