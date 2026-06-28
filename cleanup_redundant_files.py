#!/usr/bin/env python3
"""
生成原因：清理冗余计划文件，优化项目结构
关键信息：备份冗余文件到.backups目录，保留关键文档
"""

import os
import shutil
from pathlib import Path
from datetime import datetime

def main():
    # 设置项目根目录
    root_dir = Path("d:/dev/stock")
    
    # 创建备份目录
    backup_dir = root_dir / ".backups" / f"redundant_plans_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"备份目录创建: {backup_dir}")
    
    # 需要备份和删除的文件列表
    files_to_backup = [
        # 根目录下的计划文件
        "INTEGRATION_PLAN.md",
        "ARCHITECTURE_DESIGN.md",
        "REFACTORING_PROGRESS.md",
        "EXECUTION_SUMMARY.md",
        "LOCAL_VS_CLOUD_ANALYSIS.md",
        
        # .trae目录下的所有计划文档
        "stock/.trae/documents/股票量化投资系统优化计划.md",
        "stock/.trae/documents/股票量化投资系统全面优化计划.md",
        "stock/.trae/documents/股票量化投资系统全面优化计划 (1).md",
        "stock/.trae/documents/股票量化投资系统全面优化计划 (2).md",
        "stock/.trae/documents/股票量化投资系统全面优化计划 (3).md",
        "stock/.trae/documents/股票量化投资系统全面优化计划 (4).md",
        "stock/.trae/documents/股票量化投资系统全面优化实施计划.md",
        "stock/.trae/documents/股票量化投资系统用户体验提升计划.md",
        "stock/.trae/documents/股票量化投资系统架构现代化与完全软件化转型计划.md",
        "stock/.trae/documents/股票量化投资系统GUI优化与功能扩展计划.md",
        "stock/.trae/documents/股票量化投资系统代码修复与优化计划.md",
        "stock/.trae/documents/股票量化投资系统改进计划.md",
        "stock/.trae/documents/股票预测系统全面优化计划.md",
        "stock/.trae/documents/股票预测系统全面优化计划 (1).md",
        "stock/.trae/documents/股票预测系统全面分析与优化计划.md",
        "stock/.trae/documents/股票预测系统优化与修复计划.md",
        "stock/.trae/documents/股票预测系统全面优化实施计划.md",
        "stock/.trae/documents/Python版本问题修复与系统优化实施计划.md",
    ]
    
    # 统计信息
    moved_count = 0
    skipped_count = 0
    errors = []
    
    for file_path in files_to_backup:
        src_path = root_dir / file_path
        dst_path = backup_dir / file_path.replace("/", "_").replace(" ", "_")
        
        if src_path.exists():
            try:
                # 如果是目录，需要特殊处理
                if src_path.is_dir():
                    shutil.copytree(src_path, dst_path, dirs_exist_ok=True)
                    shutil.rmtree(src_path)
                    print(f"✓ 移动目录: {file_path} -> {dst_path.name}")
                else:
                    shutil.copy2(src_path, dst_path)
                    src_path.unlink()
                    print(f"✓ 移动文件: {file_path} -> {dst_path.name}")
                
                moved_count += 1
            except Exception as e:
                errors.append(f"移动 {file_path} 失败: {str(e)}")
                print(f"✗ 移动失败: {file_path} - {str(e)}")
        else:
            print(f"- 跳过 (不存在): {file_path}")
            skipped_count += 1
    
    # 删除空的.trae/documents目录
    trae_docs_dir = root_dir / "stock" / ".trae" / "documents"
    if trae_docs_dir.exists() and not any(trae_docs_dir.iterdir()):
        trae_docs_dir.rmdir()
        print(f"✓ 删除空目录: {trae_docs_dir}")
    
    # 打印总结
    print("\n" + "="*60)
    print("清理完成总结")
    print("="*60)
    print(f"成功移动: {moved_count} 个文件/目录")
    print(f"跳过 (不存在): {skipped_count} 个")
    print(f"备份位置: {backup_dir}")
    
    if errors:
        print(f"\n错误 ({len(errors)} 个):")
        for error in errors:
            print(f"  - {error}")
    
    # 创建清理日志
    log_file = backup_dir / "cleanup_log.txt"
    with open(log_file, 'w', encoding='utf-8') as f:
        f.write(f"清理日志 - {datetime.now()}\n")
        f.write(f"备份目录: {backup_dir}\n")
        f.write(f"移动文件数: {moved_count}\n")
        f.write(f"跳过文件数: {skipped_count}\n")
        if errors:
            f.write(f"\n错误:\n")
            for error in errors:
                f.write(f"  - {error}\n")
    
    print(f"\n✓ 清理日志已保存: {log_file}")

if __name__ == "__main__":
    main()
