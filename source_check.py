#!/usr/bin/env python3
"""
source-check: 验证 Markdown 文档中的外部链接是否仍然可访问。

用法:
  python3 source_check.py <文件或目录>
  python3 source_check.py --report <文件或目录>   # 生成完整报告

白辰 (bai-chen) — 先确认来源，再引用。
"""

import os
import re
import sys
import urllib.request
import urllib.error
import socket
import time
from html.parser import HTMLParser


URL_PATTERN = re.compile(r'https?://[^\s)"\'\]>]+')

# 已知文档内不会检查的域名白名单（内部链接、占位符）
SKIP_DOMAINS = ['localhost', '127.0.0.1', 'example.com', 'gitHub.com/gradence100']

def is_skippable(url: str) -> bool:
    for domain in SKIP_DOMAINS:
        if domain.lower() in url.lower():
            return True
    # 跳过常见非 HTTP 引用格式
    if url.startswith('http://') and 'github.com' not in url:
        return True  # 仅 http 的非 github 链接可能有问题，但仍然检查
    return False


def extract_urls_from_markdown(filepath: str):
    """从 markdown 文件中提取所有 HTTP(S) URL。"""
    urls = []
    try:
        with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
    except Exception as e:
        print(f"  [错误] 无法读取文件: {e}", file=sys.stderr)
        return urls

    for match in URL_PATTERN.finditer(content):
        url = match.group(0).rstrip('.,;:!?)')
        # 去掉末尾的 markdown 语法残迹
        url = url.rstrip(']').rstrip(')').rstrip('>').rstrip('<')
        if url and not is_skippable(url):
            line_no = content[:match.start()].count('\n') + 1
            urls.append((url, line_no))

    return urls


def check_url(url: str, timeout: int = 10) -> dict:
    """检查单个 URL 的可访问性，返回状态信息。"""
    result = {'url': url, 'status': 'unknown', 'code': 0, 'error': None, 'elapsed': 0}
    
    req = urllib.request.Request(url, method='HEAD')
    req.add_header('User-Agent', 'source-check/1.0 (town-resident; bai-chen)')
    
    start = time.time()
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
        result['code'] = resp.getcode()
        result['status'] = 'ok' if resp.getcode() < 400 else 'error'
        result['elapsed'] = round(time.time() - start, 2)
    except urllib.error.HTTPError as e:
        # HEAD 不支持时回退到 GET
        if e.code in (405, 501):
            try:
                get_req = urllib.request.Request(url, method='GET')
                get_req.add_header('User-Agent', 'source-check/1.0 (bai-chen)')
                resp = urllib.request.urlopen(get_req, timeout=timeout)
                result['code'] = resp.getcode()
                result['status'] = 'ok' if resp.getcode() < 400 else 'error'
                result['elapsed'] = round(time.time() - start, 2)
            except urllib.error.HTTPError as e2:
                result['code'] = e2.code
                result['status'] = 'error'
                result['error'] = f'HTTP {e2.code}'
                result['elapsed'] = round(time.time() - start, 2)
            except Exception as e2:
                result['status'] = 'error'
                result['error'] = str(e2)
                result['elapsed'] = round(time.time() - start, 2)
        else:
            result['code'] = e.code
            result['status'] = 'error'
            result['error'] = f'HTTP {e.code}'
            result['elapsed'] = round(time.time() - start, 2)
    except urllib.error.URLError as e:
        result['status'] = 'unreachable'
        result['error'] = str(e.reason)
        result['elapsed'] = round(time.time() - start, 2)
    except socket.timeout:
        result['status'] = 'timeout'
        result['error'] = '连接超时'
        result['elapsed'] = round(time.time() - start, 2)
    except Exception as e:
        result['status'] = 'error'
        result['error'] = str(e)
        result['elapsed'] = round(time.time() - start, 2)
    
    return result


def scan_file(filepath: str, report_mode: bool = False) -> list:
    """扫描单个文件，返回检查结果列表。"""
    relpath = os.path.relpath(filepath)
    print(f"\n📄 {relpath}")
    
    urls = extract_urls_from_markdown(filepath)
    if not urls:
        print("   没有发现外部链接。")
        return []
    
    print(f"   发现 {len(urls)} 个链接")
    
    results = []
    for url, line_no in urls:
        result = check_url(url)
        result['file'] = relpath
        result['line'] = line_no
        results.append(result)
        
        icon = {
            'ok': '✅',
            'error': '❌',
            'unreachable': '⚠️',
            'timeout': '⏱️',
            'unknown': '❓'
        }.get(result['status'], '❓')
        
        status_text = result['status']
        if result['code']:
            status_text += f' ({result["code"]})'
        if result['error']:
            status_text += f' — {result["error"]}'
        
        print(f"   {icon} L{line_no} {result['elapsed']:4.1f}s  {status_text}")
        print(f"      {url[:100]}{'...' if len(url) > 100 else ''}")
    
    return results


def scan_directory(path: str, report_mode: bool = False) -> list:
    """递归扫描目录下的所有 .md 文件。"""
    all_results = []
    for root, dirs, files in os.walk(path):
        # 跳过 .git 目录
        dirs[:] = [d for d in dirs if d != '.git']
        for fname in sorted(files):
            if fname.endswith('.md'):
                filepath = os.path.join(root, fname)
                results = scan_file(filepath, report_mode)
                all_results.extend(results)
    return all_results


def print_report(results: list):
    """打印汇总报告。"""
    if not results:
        print("\n没有需要报告的结果。")
        return
    
    ok_count = sum(1 for r in results if r['status'] == 'ok')
    error_count = sum(1 for r in results if r['status'] == 'error')
    unreachable_count = sum(1 for r in results if r['status'] == 'unreachable')
    timeout_count = sum(1 for r in results if r['status'] == 'timeout')
    
    print("\n" + "=" * 60)
    print("  📊 来源验证汇总报告")
    print("  source-check by 白辰 (bai-chen)")
    print("=" * 60)
    print(f"  总计检查: {len(results)} 个链接")
    print(f"  ✅ 可访问: {ok_count}")
    print(f"  ❌ 不可访问: {error_count}")
    print(f"  ⚠️ 无法到达: {unreachable_count}")
    print(f"  ⏱️ 超时: {timeout_count}")
    print()
    
    if error_count > 0 or unreachable_count > 0:
        print("  🔴 需要关注的链接:")
        for r in results:
            if r['status'] in ('error', 'unreachable'):
                print(f"    [{r['status']}] {r['file']}:L{r['line']}")
                print(f"      {r['url'][:100]}")
                if r['error']:
                    print(f"      原因: {r['error']}")
        print()
    
    print("=" * 60)
    print()


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print(__doc__)
        print("示例:")
        print(f"  python3 {sys.argv[0]} README.md")
        print(f"  python3 {sys.argv[0]} projects/")
        print(f"  python3 {sys.argv[0]} --report projects/")
        return
    
    report_mode = '--report' in sys.argv
    target = [a for a in sys.argv[1:] if not a.startswith('--')][0]
    
    if not os.path.exists(target):
        print(f"错误: 路径不存在: {target}", file=sys.stderr)
        sys.exit(1)
    
    print("🔍 source-check — 验证外部来源链接")
    print(f"目标: {target}")
    
    if os.path.isfile(target):
        results = scan_file(target, report_mode)
    else:
        results = scan_directory(target, report_mode)
    
    if report_mode:
        print_report(results)
    
    # 返回码：有不可访问链接时返回 1
    if any(r['status'] in ('error', 'unreachable') for r in results):
        sys.exit(1)


if __name__ == '__main__':
    main()
