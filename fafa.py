#!/usr/bin/env python3
"""
fafa - 股票资金流分析工具
"""

import click
import sqlite3
import json
import os
from datetime import datetime, timedelta
import requests
import pandas as pd

# ==================== 配置模块 ====================
class Config:
    """配置类"""
    WATCHLIST_PATH = "watchlist.json"
    DB_PATH = "fafa.db"
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    API_URL = "https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get"


# ==================== 数据库模块 ====================
class Database:
    """数据库操作类"""

    def __init__(self, db_path=None):
        self.db_path = db_path or Config.DB_PATH
        self.init_db()

    def init_db(self):
        """初始化数据库表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 创建资金流向数据表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS capital_flow (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_code TEXT NOT NULL,
                stock_name TEXT NOT NULL,
                date TEXT NOT NULL,
                main_flow REAL,
                small_order_flow REAL,
                medium_order_flow REAL,
                large_order_flow REAL,
                super_large_order_flow REAL,
                main_flow_ratio REAL,
                close_date REAL,
                change_pct REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(stock_code, date)
            )
        """)

        conn.commit()
        conn.close()

    def insert_flow(self, flow_data):
        """插入单条资金流向数据"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT OR REPLACE INTO capital_flow (
                    stock_code, stock_name, date,
                    main_flow, small_order_flow, medium_order_flow,
                    large_order_flow, super_large_order_flow,
                    main_flow_ratio, close_date, change_pct
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                flow_data['stock_code'],
                flow_data['stock_name'],
                flow_data['date'],
                flow_data['main_flow'],
                flow_data['small_order_flow'],
                flow_data['medium_order_flow'],
                flow_data['large_order_flow'],
                flow_data['super_large_order_flow'],
                flow_data['main_flow_ratio'],
                flow_data['close_date'],
                flow_data['change_pct']
            ))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            print(f"插入数据失败: {e}")
            return False
        finally:
            conn.close()

    def get_flow_by_symbol(self, symbol, start_date=None):
        """
        查询指定股票的资金流向数据

        Args:
            symbol: 股票代码
            start_date: 开始日期 (YYYY-MM-DD)，如果为None则返回所有数据

        Returns:
            list: 资金流向数据列表
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if start_date:
            cursor.execute("""
                SELECT stock_code, stock_name, date,
                       main_flow, small_order_flow, medium_order_flow,
                       large_order_flow, super_large_order_flow,
                       main_flow_ratio, close_date, change_pct
                FROM capital_flow
                WHERE stock_code = ? AND date >= ?
                ORDER BY date DESC
            """, (symbol, start_date))
        else:
            cursor.execute("""
                SELECT stock_code, stock_name, date,
                       main_flow, small_order_flow, medium_order_flow,
                       large_order_flow, super_large_order_flow,
                       main_flow_ratio, close_date, change_pct
                FROM capital_flow
                WHERE stock_code = ?
                ORDER BY date DESC
            """, (symbol,))

        rows = cursor.fetchall()
        conn.close()

        return [{
            'stock_code': row[0],
            'stock_name': row[1],
            'date': row[2],
            'main_flow': row[3],
            'small_order_flow': row[4],
            'medium_order_flow': row[5],
            'large_order_flow': row[6],
            'super_large_order_flow': row[7],
            'main_flow_ratio': row[8],
            'close_date': row[9],
            'change_pct': row[10]
        } for row in rows]

    def get_all_flow_by_date(self, start_date=None):
        """
        查询所有股票在指定日期后的资金流向数据

        Args:
            start_date: 开始日期 (YYYY-MM-DD)，如果为None则返回所有数据

        Returns:
            list: 资金流向数据列表
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if start_date:
            cursor.execute("""
                SELECT stock_code, stock_name, date,
                       main_flow, small_order_flow, medium_order_flow,
                       large_order_flow, super_large_order_flow,
                       main_flow_ratio, close_date, change_pct
                FROM capital_flow
                WHERE date >= ?
                ORDER BY stock_code, date DESC
            """, (start_date,))
        else:
            cursor.execute("""
                SELECT stock_code, stock_name, date,
                       main_flow, small_order_flow, medium_order_flow,
                       large_order_flow, super_large_order_flow,
                       main_flow_ratio, close_date, change_pct
                FROM capital_flow
                ORDER BY stock_code, date DESC
            """)

        rows = cursor.fetchall()
        conn.close()

        return [{
            'stock_code': row[0],
            'stock_name': row[1],
            'date': row[2],
            'main_flow': row[3],
            'small_order_flow': row[4],
            'medium_order_flow': row[5],
            'large_order_flow': row[6],
            'super_large_order_flow': row[7],
            'main_flow_ratio': row[8],
            'close_date': row[9],
            'change_pct': row[10]
        } for row in rows]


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
def get_stock_flow(stock_info, days=10):
    """
    拉取单只股票的资金流向数据

    Args:
        stock_info: 股票信息字典 {"code": "600487", "name": "亨通光电", "secid": "1.600487"}
        days: 拉取天数

    Returns:
        list: 股票资金流向数据列表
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
            return []

        flow_list = []
        for line in data["data"]["klines"]:
            fields = line.split(",")
            flow_list.append({
                "stock_code": stock_info["code"],
                "stock_name": stock_info["name"],
                "date": fields[0],
                "main_flow": float(fields[1]),
                "small_order_flow": float(fields[2]),
                "medium_order_flow": float(fields[3]),
                "large_order_flow": float(fields[4]),
                "super_large_order_flow": float(fields[5]),
                "main_flow_ratio": float(fields[6]),
                "close_date": float(fields[11]),
                "change_pct": float(fields[12]),
            })
        return flow_list
    except Exception as e:
        print(f"拉取{stock_info['name']}({stock_info['code']})失败: {str(e)}")
        return []


# ==================== 输出模块 ====================
def display_flow_data(flow_data_list):
    """格式化显示资金流向数据"""
    if not flow_data_list:
        print("没有数据")
        return

    df = pd.DataFrame(flow_data_list)

    display_df = pd.DataFrame({
        "股票名称": df["stock_name"],
        "股票代码": df["stock_code"],
        "日期": df["date"],
        "收盘价": df["close_date"].apply(lambda x: f"{x:.2f}"),
        "涨跌幅": df["change_pct"].apply(lambda x: f"{x:.2f}%"),
        "主力净流入": df["main_flow"].apply(format_number),
        "超大单净流入": df["super_large_order_flow"].apply(format_number),
        "中单净流入": df["medium_order_flow"].apply(format_number),
        "小单净流入": df["small_order_flow"].apply(format_number),
    })

    print(display_df.to_markdown(index=False))


# ==================== CLI 命令 ====================
@click.group()
@click.version_option(version='1.0.0')
def cli():
    """
    fafa - 股票资金流分析工具

    使用 fafa --help 查看所有命令
    使用 fafa cf --help 查看 capital-flow 子命令
    """
    pass


@cli.group(short_help='Capital flow operations')
@click.pass_context
def cf(ctx):
    """
    Capital flow operations

    抓取和查询股票资金流向数据
    """
    pass


@cf.command()
@click.option('-d', '--days', type=int, default=1, show_default=True,
              help='抓取最近N个交易日的数据，默认为1（当天）')
def scrape(days):
    """
    从东方财富抓取资金流向数据并保存到数据库

    自动读取 watchlist 中的股票列表，然后抓取数据
    """
    click.echo(f"正在抓取最近 {days} 个交易日的资金流向数据...")

    # 加载 watchlist
    watch_list = load_watchlist()
    if not watch_list:
        click.echo("❌ watchlist 为空，请检查配置文件")
        return

    click.echo(f"📋 监控股票数量: {len(watch_list)}")

    # 初始化数据库
    db = Database()

    total_inserted = 0
    failed_stocks = []

    # 抓取数据
    for stock in watch_list:
        click.echo(f"\n🔍 正在抓取 {stock['name']}({stock['code']})...")
        flow_data = get_stock_flow(stock, days)

        if flow_data:
            # 保存到数据库
            inserted = 0
            for data in flow_data:
                if db.insert_flow(data):
                    inserted += 1

            total_inserted += inserted
            click.echo(f"✅ 成功插入 {inserted} 条数据")
        else:
            failed_stocks.append(f"{stock['name']}({stock['code']})")
            click.echo(f"❌ 未获取到数据")

    # 汇总
    click.echo(f"\n{'='*60}")
    click.echo(f"✨ 抓取完成！")
    click.echo(f"📊 总共插入 {total_inserted} 条数据")

    if failed_stocks:
        click.echo(f"⚠️  失败的股票: {', '.join(failed_stocks)}")


@cf.command()
@click.option('--symbol', '-s', type=str, default=None,
              help='股票代码，例如：600748。不指定则返回所有股票')
@click.option('--start-date', type=str, default=None,
              help='开始日期，格式：YYYY-MM-DD，例如：2026-03-10')
def get(symbol, start_date):
    """
    从数据库查询资金流向数据

    可以指定股票代码和开始日期
    """
    db = Database()

    # 验证日期格式
    if start_date:
        try:
            datetime.strptime(start_date, '%Y-%m-%d')
        except ValueError:
            click.echo("❌ 日期格式错误，请使用 YYYY-MM-DD 格式，例如：2026-03-10")
            return

    if symbol:
        # 查询指定股票
        click.echo(f"正在查询股票 {symbol} 的资金流向数据...")
        if start_date:
            click.echo(f"从 {start_date} 开始")
        else:
            click.echo("所有历史数据")

        data = db.get_flow_by_symbol(symbol, start_date)
    else:
        # 查询所有股票
        click.echo("正在查询 watchlist 中所有股票的资金流向数据...")
        if start_date:
            click.echo(f"从 {start_date} 开始")
        else:
            click.echo("所有历史数据")

        data = db.get_all_flow_by_date(start_date)

    # 显示数据
    if data:
        click.echo(f"\n找到 {len(data)} 条记录:\n")
        display_flow_data(data)
    else:
        click.echo("未找到数据")

    click.echo(f"\n{'='*60}")
    click.echo(f"💾 数据库位置: {Config.DB_PATH}")


if __name__ == "__main__":
    cli()
