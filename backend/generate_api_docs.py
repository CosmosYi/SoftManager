#!/usr/bin/env python3
"""
生成 API 静态文档
"""

import json
from pathlib import Path

from app.core.app_factory import create_app


def generate_openapi_json():
    """生成 OpenAPI JSON 文件"""
    app = create_app(repository_mode="memory", enable_scheduler=False)
    openapi_schema = app.openapi()

    docs_dir = Path(__file__).parent.parent / "docs"
    docs_dir.mkdir(exist_ok=True)

    output_file = docs_dir / "openapi.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(openapi_schema, f, ensure_ascii=False, indent=2)

    print(f"✅ OpenAPI JSON 已生成: {output_file}")
    return output_file


def generate_html_docs():
    """生成 HTML 文档"""
    docs_dir = Path(__file__).parent.parent / "docs"
    html_file = docs_dir / "api_docs.html"

    html_content = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>自习座位预约系统 API 文档</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css">
    <style>
        body {
            margin: 0;
            padding: 0;
        }
        .topbar {
            display: none;
        }
    </style>
</head>
<body>
    <div id="swagger-ui"></div>
    <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-standalone-preset.js"></script>
    <script>
        window.onload = function() {
            SwaggerUIBundle({
                url: "./openapi.json",
                dom_id: '#swagger-ui',
                deepLinking: true,
                presets: [
                    SwaggerUIBundle.presets.apis,
                    SwaggerUIStandalonePreset
                ],
                plugins: [
                    SwaggerUIBundle.plugins.DownloadUrl
                ],
                layout: "StandaloneLayout",
                defaultModelsExpandDepth: 1,
                defaultModelExpandDepth: 1,
                docExpansion: "list",
                filter: true,
                showRequestHeaders: true,
                tryItOutEnabled: true
            });
        };
    </script>
</body>
</html>
"""

    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"✅ HTML 文档已生成: {html_file}")
    return html_file


def generate_markdown_docs():
    """生成 Markdown 文档"""
    app = create_app(repository_mode="memory", enable_scheduler=False)
    openapi_schema = app.openapi()

    docs_dir = Path(__file__).parent.parent / "docs"
    md_file = docs_dir / "API_REFERENCE.md"

    md_content = f"""# {openapi_schema['info']['title']}

版本：{openapi_schema['info']['version']}

{openapi_schema['info']['description']}

## 接口列表

"""

    # 按 tag 分组
    paths_by_tag = {}
    for path, methods in openapi_schema['paths'].items():
        for method, details in methods.items():
            if method in ['get', 'post', 'put', 'delete', 'patch']:
                tags = details.get('tags', ['其他'])
                tag = tags[0] if tags else '其他'
                if tag not in paths_by_tag:
                    paths_by_tag[tag] = []
                paths_by_tag[tag].append({
                    'path': path,
                    'method': method.upper(),
                    'summary': details.get('summary', ''),
                    'description': details.get('description', ''),
                })

    # 生成文档
    for tag, endpoints in sorted(paths_by_tag.items()):
        md_content += f"\n### {tag}\n\n"
        for endpoint in endpoints:
            md_content += f"#### `{endpoint['method']}` {endpoint['path']}\n\n"
            md_content += f"**{endpoint['summary']}**\n\n"
            if endpoint['description']:
                md_content += f"{endpoint['description']}\n\n"
            md_content += "---\n\n"

    # 添加数据模型
    md_content += "\n## 数据模型\n\n"
    if 'components' in openapi_schema and 'schemas' in openapi_schema['components']:
        for schema_name, schema_def in openapi_schema['components']['schemas'].items():
            md_content += f"### {schema_name}\n\n"
            if 'description' in schema_def:
                md_content += f"{schema_def['description']}\n\n"
            if 'properties' in schema_def:
                md_content += "| 字段 | 类型 | 说明 |\n"
                md_content += "|------|------|------|\n"
                for prop_name, prop_def in schema_def['properties'].items():
                    prop_type = prop_def.get('type', 'object')
                    prop_desc = prop_def.get('description', '')
                    md_content += f"| {prop_name} | {prop_type} | {prop_desc} |\n"
            md_content += "\n"

    with open(md_file, "w", encoding="utf-8") as f:
        f.write(md_content)

    print(f"✅ Markdown 文档已生成: {md_file}")
    return md_file


if __name__ == "__main__":
    print("=== 开始生成 API 文档 ===\n")

    # 生成 OpenAPI JSON
    json_file = generate_openapi_json()

    # 生成 HTML 文档
    html_file = generate_html_docs()

    # 生成 Markdown 文档
    md_file = generate_markdown_docs()

    print("\n=== API 文档生成完成 ===")
    print(f"\n📄 文档位置：")
    print(f"  - OpenAPI JSON: {json_file}")
    print(f"  - HTML 文档: {html_file}")
    print(f"  - Markdown 文档: {md_file}")
    print(f"\n💡 提示：")
    print(f"  - 在线查看：启动后端服务，访问 http://localhost:8001/docs")
    print(f"  - 离线查看：在浏览器中打开 {html_file}")
