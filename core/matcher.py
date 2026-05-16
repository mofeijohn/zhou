"""Excel/CSV 匹配核心逻辑 — 针对百万行级别数据优化"""

import os
import pandas as pd


def _excel_read_engines(ext):
    """根据扩展名返回推荐的 reader 引擎列表（优先快引擎，后兜底）"""
    engines = []
    if ext in ('.xlsx', '.xlsm', '.xlsb'):
        engines = ['calamine', 'openpyxl']
    elif ext == '.ods':
        engines = ['calamine', 'odf']
    elif ext == '.xls':
        engines = ['xlrd', 'openpyxl']
    else:
        engines = ['openpyxl']
    return engines


def read_file(file_path: str, sheet_name=None, chunk_size=None):
    """读取 Excel 或 CSV 文件

    Args:
        file_path: 文件路径
        sheet_name: Excel 的 sheet 名，CSV 忽略此参数
        chunk_size: CSV 分块读取行数（用于超大文件流式处理），None 表示全量读取

    Returns:
        (DataFrame, list of sheet names or None)
    """
    ext = os.path.splitext(file_path)[1].lower()

    if ext in ('.xlsx', '.xlsm', '.xlsb', '.xls', '.ods'):
        engines = _excel_read_engines(ext)
        last_err = None
        for engine in engines:
            try:
                with pd.ExcelFile(file_path, engine=engine) as xl:
                    sheets = xl.sheet_names
                    if sheet_name is not None:
                        df = pd.read_excel(xl, sheet_name=sheet_name)
                    elif len(sheets) == 1:
                        df = pd.read_excel(xl, sheet_name=sheets[0])
                    else:
                        df = None
                return df, sheets
            except Exception as e:
                last_err = e
                continue
        raise ValueError(f"无法读取 Excel 文件 ({file_path}): {last_err}")

    elif ext in ('.csv', '.tsv', '.txt'):
        for encoding in ('utf-8', 'gbk', 'gb2312', 'utf-8-sig', 'gb18030'):
            try:
                if chunk_size:
                    return pd.read_csv(
                        file_path, encoding=encoding,
                        chunksize=chunk_size, low_memory=False
                    ), None
                df = pd.read_csv(file_path, encoding=encoding, low_memory=False)
                return df, None
            except UnicodeDecodeError:
                continue
        raise ValueError(f"无法解析 CSV 文件编码: {file_path}")

    else:
        raise ValueError(f"不支持的文件格式: {ext}")


def match_table(df_base, condition_cols, df_target, col_mapping, extract_cols, keep=False):
    """对单个目标表执行左连接匹配（不会修改传入的 DataFrame）

    Args:
        df_base: 底表 DataFrame
        condition_cols: 底表条件列名列表
        df_target: 目标表 DataFrame
        col_mapping: dict, {底表条件列: 目标表对应列}
        extract_cols: 要从目标表提取的列列表
        keep: 目标表连接键去重策略。False 不去重保留所有匹配行（默认），
              'first' 保留首条，'last' 保留末条

    Returns:
        合并后的 DataFrame
    """
    left_on = list(condition_cols)
    right_on = [col_mapping[c] for c in left_on]

    needed_cols = list(set(right_on + list(extract_cols)))
    # pandas 对列表索引始终返回副本，无需显式 .copy()
    df_target_sub = df_target[needed_cols]

    # 对齐合并键类型：若左右键 dtype 不同，统一转为字符串
    _key_fixed = False
    for lk, rk in zip(left_on, right_on):
        if df_base[lk].dtype != df_target_sub[rk].dtype:
            if not _key_fixed:
                df_base = df_base.copy()
                _key_fixed = True
            df_base[lk] = df_base[lk].astype(str).str.strip()
            df_target_sub[rk] = df_target_sub[rk].astype(str).str.strip()

    # 对目标表连接键去重，防止一对多行爆炸
    if keep is not False:
        df_target_sub = df_target_sub.drop_duplicates(subset=right_on, keep=keep)

    result = pd.merge(
        df_base,
        df_target_sub,
        left_on=left_on,
        right_on=right_on,
        how='left',
        suffixes=('', '_target'),
        copy=False,
    )

    # 清理 merge 产生的右侧重复匹配列
    drops = []
    renames = {}
    for col in right_on:
        rc = f"{col}_target"
        if col in result.columns and rc in result.columns:
            # 列名冲突（同名）：按是否在 extract_cols 决定保留哪边
            if col not in extract_cols:
                drops.append(rc)
            else:
                drops.append(col)
                renames[rc] = col
        elif col in result.columns and col not in left_on and col not in extract_cols:
            # 右侧匹配列与左侧不同名且未被提取：去掉冗余列
            drops.append(col)
    if drops:
        result = result.drop(columns=drops)
    if renames:
        result = result.rename(columns=renames)

    return result
