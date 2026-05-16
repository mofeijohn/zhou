"""匹配核心逻辑单元测试"""

import sys
import os
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
from core.matcher import match_table, read_file


def test_basic_match():
    """测试基本左连接"""
    df_base = pd.DataFrame({
        'A': [1, 2, 3, 4],
        'B': ['x', 'y', 'z', 'w'],
        'name': ['a', 'b', 'c', 'd']
    })
    df_target = pd.DataFrame({
        'A': [1, 2, 5],
        'B': ['x', 'y', 'z'],
        'value': [100, 200, 300]
    })

    result = match_table(
        df_base,
        condition_cols=['A', 'B'],
        df_target=df_target,
        col_mapping={'A': 'A', 'B': 'B'},
        extract_cols=['value']
    )

    assert len(result) == 4
    assert result.loc[0, 'value'] == 100
    assert result.loc[1, 'value'] == 200
    assert pd.isna(result.loc[2, 'value'])
    assert pd.isna(result.loc[3, 'value'])
    print("✓ test_basic_match passed")


def test_column_mapping():
    """测试列名映射（底表和目标表列名不同）"""
    df_base = pd.DataFrame({
        '基站名称': ['站A', '站B', '站C'],
        '频段': [700, 2600, 3500]
    })
    df_target = pd.DataFrame({
        'CELL_NAME': ['站A', '站B', '站D'],
        'BAND': [700, 2600, 3500],
        'PCI': [10, 20, 30]
    })

    result = match_table(
        df_base,
        condition_cols=['基站名称', '频段'],
        df_target=df_target,
        col_mapping={'基站名称': 'CELL_NAME', '频段': 'BAND'},
        extract_cols=['PCI']
    )

    assert len(result) == 3
    assert result.loc[0, 'PCI'] == 10
    assert result.loc[1, 'PCI'] == 20
    assert pd.isna(result.loc[2, 'PCI'])
    # 确认没有产生重复的 CELL_NAME/BAND 列
    assert 'CELL_NAME' not in result.columns or 'CELL_NAME' in ['基站名称']  # 如果不在提取列中应该被删除
    print("✓ test_column_mapping passed")


def test_csv_encoding():
    """测试 CSV 自动编码检测"""
    with tempfile.NamedTemporaryFile(suffix='.csv', delete=False, mode='w', encoding='gbk') as f:
        f.write("名称,数值\n")
        f.write("测试,100\n")
        path = f.name

    try:
        df, sheets = read_file(path)
        assert df is not None
        assert list(df.columns) == ['名称', '数值']
        assert df.loc[0, '名称'] == '测试'
        print("✓ test_csv_encoding passed")
    finally:
        os.unlink(path)


def test_dedup_first():
    """默认 keep='first' 去重：目标表重复键只保留第一条"""
    df_base = pd.DataFrame({
        '基站': ['站A', '站B'],
        '频段': [700, 2600]
    })
    df_target = pd.DataFrame({
        'CELL': ['站A', '站A', '站A', '站B'],
        'BAND': [700, 700, 700, 2600],
        'PCI': [10, 20, 30, 40]
    })

    result = match_table(
        df_base,
        condition_cols=['基站', '频段'],
        df_target=df_target,
        col_mapping={'基站': 'CELL', '频段': 'BAND'},
        extract_cols=['PCI'],
        keep='first'
    )

    assert len(result) == 2, f"去重后应只有底表的2行，实际{len(result)}行"
    assert result.loc[0, 'PCI'] == 10   # 第一条
    assert result.loc[1, 'PCI'] == 40
    print("✓ test_dedup_first passed")


def test_dedup_last():
    """keep='last' 去重：目标表重复键保留最后一条"""
    df_base = pd.DataFrame({
        '基站': ['站A'],
        '频段': [700]
    })
    df_target = pd.DataFrame({
        'CELL': ['站A', '站A', '站A'],
        'BAND': [700, 700, 700],
        'PCI': [10, 20, 30]
    })

    result = match_table(
        df_base,
        condition_cols=['基站', '频段'],
        df_target=df_target,
        col_mapping={'基站': 'CELL', '频段': 'BAND'},
        extract_cols=['PCI'],
        keep='last'
    )

    assert len(result) == 1
    assert result.loc[0, 'PCI'] == 30   # 最后一条
    print("✓ test_dedup_last passed")


def test_keep_false_no_dedup():
    """keep=False 不去重，保留所有匹配行（原行为）"""
    df_base = pd.DataFrame({
        '基站': ['站A'],
        '频段': [700]
    })
    df_target = pd.DataFrame({
        'CELL': ['站A', '站A', '站A'],
        'BAND': [700, 700, 700],
        'PCI': [10, 20, 30]
    })

    result = match_table(
        df_base,
        condition_cols=['基站', '频段'],
        df_target=df_target,
        col_mapping={'基站': 'CELL', '频段': 'BAND'},
        extract_cols=['PCI'],
        keep=False
    )

    assert len(result) == 3, f"keep=False 应保留所有3行，实际{len(result)}行"
    assert list(result['PCI']) == [10, 20, 30]
    print("✓ test_keep_false_no_dedup passed")


def test_backward_compat():
    """不传 keep 参数时默认去重（keep='first'），但与唯一键场景行为一致"""
    df_base = pd.DataFrame({
        'A': [1, 2],
        'B': ['x', 'y'],
        'name': ['a', 'b']
    })
    df_target = pd.DataFrame({
        'A': [1, 2, 5],
        'B': ['x', 'y', 'z'],
        'value': [100, 200, 300]
    })

    # 目标表键唯一，默认去重不影响结果
    result = match_table(
        df_base,
        condition_cols=['A', 'B'],
        df_target=df_target,
        col_mapping={'A': 'A', 'B': 'B'},
        extract_cols=['value']
    )

    assert len(result) == 2
    assert result.loc[0, 'value'] == 100
    assert result.loc[1, 'value'] == 200
    print("✓ test_backward_compat passed")


if __name__ == '__main__':
    test_basic_match()
    test_column_mapping()
    test_csv_encoding()
    test_dedup_first()
    test_dedup_last()
    test_keep_false_no_dedup()
    test_backward_compat()
    print("\n所有测试通过!")
