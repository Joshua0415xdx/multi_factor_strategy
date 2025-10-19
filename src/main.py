from __future__ import annotations
import argparse
import os
from pathlib import Path
from utils.logging import get_logger
from runner import run


def parse_args():
    p = argparse.ArgumentParser(description="CSI300 多因子策略一键运行")
    p.add_argument("--start", type=str, default="2018-01-01")
    p.add_argument("--end", type=str, default="2023-12-31")
    p.add_argument("--train_start", type=str, default="2018-01-01")
    p.add_argument("--train_end", type=str, default="2021-12-31")
    p.add_argument("--test_start", type=str, default="2022-01-01")
    p.add_argument("--test_end", type=str, default="2023-12-31")
    p.add_argument("--universe", type=str, default="csi300")
    p.add_argument("--refresh", action="store_true", help="忽略缓存重新抓取数据")
    p.add_argument("--no_plot", action="store_true", help="不生成图表")
    return p.parse_args()


def main():
    logger = get_logger("runner")
    args = parse_args()

    out_dir = Path("outputs")
    out_dir.mkdir(parents=True, exist_ok=True)

    logger.info("参数: %s", vars(args))
    logger.info("开始运行多因子复现实验 ...")
    run(
        start=args.start,
        end=args.end,
        train_end=args.train_end,
        refresh=args.refresh,
        no_plot=args.no_plot,
    )
    logger.info("完成。")


if __name__ == "__main__":
    main()
