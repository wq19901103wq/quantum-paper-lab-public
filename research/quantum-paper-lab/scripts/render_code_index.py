"""从自有 Python 脚本静态生成代码目录，无需安装五个方向的科学计算依赖。

生成总索引与各子仓库 CODE_INDEX.md，方便从说明直接找到源码。
只读取 scripts/*.py，不导入模块，不遍历上游、结果、环境或测试目录。
"""
import ast

from catalog_io import NAMES, ROOT


def interfaces(nodes, prefix=''):
    """按源码顺序递归列出类、函数、方法和嵌套函数，返回 (限定名, AST节点)。"""
    for node in nodes:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            name = prefix + node.name
            yield name, node
            yield from interfaces(node.body, name + '.')


def module_document(path, link):
    """解析一个脚本并返回包含源码链接、签名与注释的 Markdown 段落。

    link 是相对生成文档的源码路径。签名来自 AST；注释直接取自 docstring。
    缺少注释的接口仍列出签名，生成目录不承担代码质量检查。
    """
    source = path.read_bytes()
    tree = ast.parse(source, filename=str(path))
    doc = ast.get_docstring(tree)
    lines = [f'## [{path.name}]({link})', '', doc or '', '']
    for name, node in interfaces(tree.body):
        doc = ast.get_docstring(node)
        if isinstance(node, ast.ClassDef):
            signature = f'class {name}({", ".join(ast.unparse(b) for b in node.bases)})'
        else:
            signature = f'{name}({ast.unparse(node.args)})'
            if node.returns:
                signature += ' -> ' + ast.unparse(node.returns)
        lines += [f'### `{signature}`', '', doc or '', '']
    return lines


def documents(root=ROOT):
    """返回总索引与五个方向代码目录的 {Path: 内容}，不写入文件。

    从当前 checkout 的 scripts 目录读取；各子仓库的源码链接可独立使用。
    """
    output = {}
    index = ['# 代码目录', '',
             '由 `scripts/render_code_index.py` 从实际签名和注释生成；修改源码后重新生成。', '',
             '[文档导航](README.md) · [公共接口与架构](ARCHITECTURE.md)', '',
             '![从研究方向、模块签名和实验脚本查到运行结果](assets/guide-code-index.svg)', '',
             '| 范围 | 脚本数 | 入口 |', '| --- | ---: | --- |']
    groups = [(None, '总仓库'), *NAMES.items()]
    total = 0
    root_lines = []
    for direction, label in groups:
        base = root / 'directions' / direction if direction else root
        paths = sorted((base / 'scripts').glob('*.py'))
        total += len(paths)
        if direction:
            index.append(f'| {label} | {len(paths)} | [代码目录](../directions/{direction}/CODE_INDEX.md) |')
            lines = [f'# {label}：代码目录', '',
                     f'![{label}的计算模块如何从输入得到指标](figures/code-index.svg)', '',
                     '由总仓库 `scripts/render_code_index.py` 生成；不包含第三方源码和测试。', '',
                     '[方向说明](README.md) · [论文清单](PAPERS.md) · [运行记录](RESULTS.md)', '']
        else:
            index.append(f'| {label} | {len(paths)} | 本页下方 |')
            lines = root_lines
        for path in paths:
            link = f'scripts/{path.name}' if direction else f'../scripts/{path.name}'
            lines.extend(module_document(path, link))
        if direction:
            output[base / 'CODE_INDEX.md'] = '\n'.join(lines).rstrip() + '\n'
    index += ['', f'共 {total} 个自有脚本。以下说明来自源码注释；生成目录不运行算法。', '']
    output[root / 'docs/CODE_INDEX.md'] = '\n'.join(index + root_lines).rstrip() + '\n'
    return output


def main():
    """写入总仓库和各方向的代码目录。"""
    for path, content in documents().items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    print('Code indexes generated.')


if __name__ == '__main__':
    main()
